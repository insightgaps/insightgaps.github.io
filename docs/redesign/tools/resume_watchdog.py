"""Local-only redesign recovery. Shared state and OS lock, no secrets/config writes."""
from __future__ import annotations

import contextlib
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
RUNTIME = ROOT / 'docs/redesign/runtime'
COOLDOWN = 1800


def eligibility(state: dict, now: float) -> str:
    if state.get('status') in ('complete', 'paused', 'blocked'):
        return state['status']
    if state.get('hold_until', 0) > now:
        return 'interactive-hold'
    if 'last_attempt' in state and now - state['last_attempt'] < COOLDOWN:
        return 'cooldown'
    return 'ready'


@contextlib.contextmanager
def exclusive(path: Path):
    """Nonblocking, process-lifetime lock. The OS releases it on a crash."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+b') as fh:
        if fh.tell() == 0:
            fh.write(b'\0')
            fh.flush()
        fh.seek(0)
        locked = False
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            locked = True
        except (OSError, BlockingIOError):
            pass
        try:
            yield locked
        finally:
            if locked:
                fh.seek(0)
                if os.name == 'nt':
                    import msvcrt
                    msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


def load_state(runtime: Path = RUNTIME) -> dict:
    path = runtime / 'state.json'
    if not path.exists():
        return {}
    value = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(value, dict):
        raise ValueError('Recovery state is not an object; refusing to proceed.')
    return value


def save_state(runtime: Path, state: dict) -> None:
    runtime.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='state-', suffix='.json', dir=runtime)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as fh:
            json.dump(state, fh, indent=2)
            fh.write('\n')
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, runtime / 'state.json')
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def worker_environment() -> dict:
    env = dict(os.environ)
    for key in ('HERMES_SESSION_ID', 'HERMES_RESUME_SESSION_ID', 'HERMES_KANBAN_TASK', 'HERMES_KANBAN_BOARD'):
        env.pop(key, None)
    env['PYTHONIOENCODING'] = 'utf-8'
    scratch = Path(env.get('HERMES_HOME', str(Path.home() / 'AppData/Local/hermes'))) / 'cache/scratch'
    scratch.mkdir(parents=True, exist_ok=True)
    for key in ('TMPDIR', 'TMP', 'TEMP'):
        env[key] = str(scratch)
    return env


def agent_command(brief: Path, root: Path) -> list[str]:
    return [sys.executable, '-m', 'hermes_cli.main', 'chat', '--query-file', str(brief),
            '--oneshot', '--in', str(root), '--run-budget', '1200', '--max-turns', '100',
            '--source', 'insightgaps-redesign', '--pass-session-id', '--quiet']


def worker_alive(state: dict) -> bool:
    import psutil
    pid = state.get('worker_pid')
    if not pid:
        return False
    try:
        process = psutil.Process(pid)
        return abs(process.create_time() - state.get('worker_created', -1)) < 0.01 and process.is_running()
    except psutil.NoSuchProcess:
        return False
    except psutil.AccessDenied:
        return True  # fail closed: cannot prove that the writer stopped


def run_once(runtime: Path = RUNTIME, root: Path = ROOT, command=None, now=None) -> dict:
    """A bounded foreground worker under an exclusive supervisor lock."""
    import subprocess
    import time
    import psutil
    clock = (lambda: time.time()) if now is None else (lambda: float(now))
    runtime.mkdir(parents=True, exist_ok=True)
    with exclusive(runtime / 'run.lock') as locked:
        if not locked:
            return {'decision': 'active-worker'}
        state = load_state(runtime)
        if worker_alive(state):
            return {'decision': 'active-worker', 'pid': state['worker_pid']}
        decision = eligibility(state, clock())
        if decision != 'ready':
            return {'decision': decision}
        brief = root / 'docs/redesign/RESUME_BRIEF.md'
        if command is None and not brief.is_file():
            raise FileNotFoundError('Missing recovery brief; refusing an unbriefed worker.')
        state.update(status='running', last_attempt=clock(), attempts=state.get('attempts', 0) + 1)
        log = runtime / ('attempt-%04d.log' % state['attempts'])
        state['last_log'] = str(log)
        save_state(runtime, state)
        exit_code = -1
        failure = None
        with log.open('w', encoding='utf-8') as output:
            try:
                proc = subprocess.Popen(command or agent_command(brief, root), cwd=root,
                                        env=worker_environment(), stdin=subprocess.DEVNULL,
                                        stdout=output, stderr=subprocess.STDOUT)
                state.update(worker_pid=proc.pid, worker_created=psutil.Process(proc.pid).create_time())
                save_state(runtime, state)
                try:
                    exit_code = proc.wait(timeout=1500)
                except subprocess.TimeoutExpired:
                    # Stop only this supervisor's own bounded process tree.
                    children = psutil.Process(proc.pid).children(recursive=True)
                    for child in reversed(children):
                        try:
                            child.terminate()
                        except psutil.NoSuchProcess:
                            pass
                    proc.terminate()
                    _, alive = psutil.wait_procs(children, timeout=10)
                    for child in alive:
                        try:
                            child.kill()
                        except psutil.NoSuchProcess:
                            pass
                    try:
                        proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()
                    exit_code = 124
                    failure = 'Worker exceeded 25-minute supervisor ceiling; own process tree stopped.'
            except OSError as exc:
                failure = f'{type(exc).__name__}: {exc}'
        final = load_state(runtime)
        # Allow the worker/human to pause, block or finish explicitly; never undo it.
        if final.get('status') not in ('paused', 'blocked', 'complete'):
            final['status'] = 'ready' if exit_code == 0 else 'retry'
        final.update(last_finished=clock(), last_attempt=clock(), last_exit_code=exit_code,
                     last_error=failure, worker_pid=None, worker_created=None)
        save_state(runtime, final)
        return {'decision': 'ran', 'exit_code': exit_code, 'status': final['status'],
                'attempt': final['attempts'], 'log': str(log)}


def main(argv=None):
    import argparse
    import time
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['run', 'status', 'hold', 'release', 'pause', 'resume'])
    parser.add_argument('--minutes', type=int, default=45)
    args = parser.parse_args(argv)
    if args.action == 'run':
        result = run_once()
        if result['decision'] == 'ran':
            print(json.dumps(result))
        return 0
    if args.action == 'status':
        state = load_state()
        print(json.dumps({'state': state, 'eligibility': eligibility(state, time.time()),
                          'worker_alive': worker_alive(state)}, indent=2))
        return 0
    with exclusive(RUNTIME / 'run.lock') as locked:
        if not locked:
            print('Worker is active; do not start interactive edits. Let it checkpoint first.')
            return 2
        state = load_state()
        if worker_alive(state):
            print('A live worker remains; refusing a second writer.')
            return 2
        if args.action == 'hold':
            state['hold_until'] = time.time() + max(1, args.minutes) * 60
        elif args.action == 'release':
            state['hold_until'] = 0
        elif args.action == 'pause':
            state['status'] = 'paused'
        elif args.action == 'resume':
            state['status'] = 'ready'
        save_state(RUNTIME, state)
        print(json.dumps({'action': args.action, 'state': state}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

