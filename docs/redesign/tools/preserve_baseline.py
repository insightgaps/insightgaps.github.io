"""Preserve pre-redesign working files and record exact hashes, no deletions."""
from pathlib import Path
import datetime
import hashlib
import json
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'docs' / 'redesign' / 'baseline'
OUT.mkdir(parents=True, exist_ok=True)
RECEIPT = OUT / 'receipt.json'
if RECEIPT.exists():
    print(RECEIPT.read_text(encoding='utf-8'))
    raise SystemExit(0)

def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])

tracked = set(filter(None, git('ls-files', '-z').decode().split('\0')))
local = set(filter(None, git('ls-files', '--others', '--exclude-standard', '-z').decode().split('\0')))
files = sorted(p for p in tracked | local if not p.startswith('docs/redesign/') and (ROOT / p).is_file())
now = datetime.datetime.now().astimezone()
backup = ROOT.parent / ('_redesign_backup_' + now.strftime('%Y%m%d_%H%M%S'))
backup.mkdir(exist_ok=False)
archive = backup / 'working-tree.zip'
manifest = {}
with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for rel in files:
        data = (ROOT / rel).read_bytes()
        manifest[rel] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'tracked': rel in tracked}
        z.writestr(rel, data)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for rel, row in manifest.items():
        assert hashlib.sha256(z.read(rel)).hexdigest() == row['sha256'], rel
patch = git('diff', '--binary')
(backup / 'local-changes.patch').write_bytes(patch)
(OUT / 'files.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
protected = {p: r for p,r in manifest.items() if p.startswith(('analysis/property-preservation/', 'data/', 'claims/', 'methods/')) or p in ['CNAME', '.nojekyll', 'wrangler.toml', 'docs/publication/PRODUCTION_DEPLOYMENT_LOCK.md']}
(OUT / 'protected.json').write_text(json.dumps(protected, indent=2) + '\n', encoding='utf-8')
receipt = {'created': now.isoformat(), 'root': str(ROOT), 'head': git('rev-parse','HEAD').decode().strip(), 'branch': git('branch','--show-current').decode().strip(), 'status': git('status','--short').decode(), 'files':len(manifest), 'protected_files':len(protected), 'archive':str(archive), 'archive_bytes':archive.stat().st_size, 'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(), 'archive_verified_entries':len(manifest)}
RECEIPT.write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
print(json.dumps(receipt, indent=2))
