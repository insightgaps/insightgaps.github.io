"""Safety tests for the local redesign resume supervisor (no model calls)."""
from pathlib import Path
import importlib.util
import tempfile
import unittest
import os

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / 'docs/redesign/tools/resume_watchdog.py'

class ResumeTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(PATH.exists(), 'resume supervisor not implemented')
        spec = importlib.util.spec_from_file_location('resume_watchdog', PATH)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)
        scratch = Path.home() / 'AppData/Local/hermes/cache/scratch'
        scratch.mkdir(parents=True, exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(prefix='ig-resume-test-', dir=scratch)
        self.addCleanup(self.tmp.cleanup)
        self.runtime = Path(self.tmp.name)

    def test_initial_run_is_eligible(self):
        self.assertEqual(self.m.eligibility({}, 10000), 'ready')

    def test_complete_never_launches_again(self):
        self.assertEqual(self.m.eligibility({'status':'complete'}, 10000), 'complete')

    def test_owner_pause_is_not_retried(self):
        self.assertEqual(self.m.eligibility({'status':'paused'}, 10000), 'paused')

    def test_provider_failure_has_full_cooldown(self):
        state={'last_attempt':10000,'status':'retry'}
        self.assertEqual(self.m.eligibility(state, 11799), 'cooldown')
        self.assertEqual(self.m.eligibility(state, 11800), 'ready')

    def test_interactive_hold_prevents_new_worker(self):
        self.assertEqual(self.m.eligibility({'hold_until':10001}, 10000), 'interactive-hold')

    def test_exclusive_lock_blocks_second_writer(self):
        with self.m.exclusive(self.runtime/'run.lock') as first:
            self.assertTrue(first)
            with self.m.exclusive(self.runtime/'run.lock') as second:
                self.assertFalse(second)
        with self.m.exclusive(self.runtime/'run.lock') as after:
            self.assertTrue(after)

    def test_state_write_roundtrips(self):
        state={'status':'retry','attempts':2}
        self.m.save_state(self.runtime,state)
        self.assertEqual(self.m.load_state(self.runtime),state)

    def test_command_keeps_approvals_and_uses_query_file(self):
        cmd=self.m.agent_command(Path('C:/work/brief.md'), Path('C:/work'))
        self.assertIn('--query-file',cmd)
        self.assertIn('--run-budget',cmd)
        self.assertNotIn('--yolo',cmd)
        self.assertNotIn('--ignore-rules',cmd)
        self.assertNotIn('--api-key',cmd)
        self.assertNotIn('--resume',cmd)

    def test_worker_environment_is_fresh_not_parent_session(self):
        old=os.environ.get('HERMES_SESSION_ID')
        os.environ['HERMES_SESSION_ID']='parent-session'
        try:
            env=self.m.worker_environment()
            self.assertNotIn('HERMES_SESSION_ID',env)
            self.assertEqual(env['PYTHONIOENCODING'],'utf-8')
        finally:
            if old is None: os.environ.pop('HERMES_SESSION_ID',None)
            else: os.environ['HERMES_SESSION_ID']=old

    def test_existing_live_worker_is_not_duplicated_after_supervisor_restart(self):
        import psutil
        p = psutil.Process()
        self.m.save_state(self.runtime, {'worker_pid':p.pid,'worker_created':p.create_time()})
        self.assertEqual(self.m.run_once(self.runtime, ROOT, command=['must-not-run'])['decision'], 'active-worker')

    def test_real_subprocess_runs_once_and_checkpoint_is_recorded(self):
        import sys
        marker = self.runtime / 'marker.txt'
        cmd = [sys.executable, '-c', 'from pathlib import Path; Path(__import__("sys").argv[1]).write_text("ran")', str(marker)]
        result = self.m.run_once(self.runtime, ROOT, command=cmd, now=10000)
        self.assertEqual(result['decision'], 'ran')
        self.assertEqual(marker.read_text(), 'ran')
        state = self.m.load_state(self.runtime)
        self.assertEqual(state['attempts'], 1)
        self.assertEqual(state['status'], 'ready')
        self.assertEqual(state['last_exit_code'], 0)
        self.assertTrue(Path(state['last_log']).is_file())
        self.assertEqual(self.m.run_once(self.runtime, ROOT, command=cmd, now=10001)['decision'], 'cooldown')

    def test_nonzero_worker_is_checkpointed_for_retry(self):
        import sys
        result = self.m.run_once(self.runtime, ROOT, command=[sys.executable,'-c','raise SystemExit(7)'], now=10000)
        self.assertEqual(result['exit_code'], 7)
        self.assertEqual(self.m.load_state(self.runtime)['status'], 'retry')

    def test_locked_worker_does_not_start_another(self):
        with self.m.exclusive(self.runtime/'run.lock'):
            self.assertEqual(self.m.run_once(self.runtime, ROOT, command=['must-not-run'], now=10000)['decision'], 'active-worker')

    def test_pause_and_invalid_state_are_fail_closed(self):
        self.m.save_state(self.runtime, {'status':'paused'})
        self.assertEqual(self.m.run_once(self.runtime, ROOT, command=['must-not-run'])['decision'], 'paused')
        (self.runtime/'state.json').write_text('{bad',encoding='utf-8')
        with self.assertRaises(ValueError):
            self.m.run_once(self.runtime, ROOT, command=['must-not-run'])

if __name__=='__main__': unittest.main(verbosity=2)
