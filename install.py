"""Install a project-local Claude Code team without changing global defaults."""
import argparse
import os
import tempfile
from pathlib import Path

import json
import hashlib
import sys
import subprocess


sys.dont_write_bytecode=True
BASE = Path(__file__).resolve().parent
SOURCE = BASE/'skill'
sys.path.insert(0,str(SOURCE))
import roster
import preflight

SKILL = (SOURCE/'workflow.md').read_text(encoding='utf8')


def source_revision():
    def git(*args):
        return subprocess.check_output(['git',*args],cwd=BASE,stderr=subprocess.DEVNULL,text=True).strip()
    try:
        if Path(git('rev-parse','--show-toplevel')).resolve()!=BASE.resolve():
            return None
        git('ls-files','--error-unmatch','install.py','skill/workflow.md','skill/roster.py')
        if not git('status','--porcelain','--','install.py','skill','docs'):
            return git('rev-parse','HEAD')
    except (OSError,subprocess.CalledProcessError):
        pass
    return None


def files():
    result = {'agents/'+key:body for key,body in roster.definitions().items()}
    result['skills/sonnet-team/SKILL.md'] = SKILL
    for script in roster.RUNTIME:
        result['skills/sonnet-team/'+script] = ((BASE/'docs' if script.endswith('.md') else SOURCE)/script).read_text(encoding='utf8')
    hashes={path:hashlib.sha256(body.encode()).hexdigest() for path,body in result.items()}
    manifest=dict(version=roster.VERSION,commit=source_revision(),files=hashes)
    result['skills/sonnet-team/install.json']=json.dumps(manifest,sort_keys=True,indent=2)+'\n'
    return result


def changes(root):
    known = json.loads((SOURCE/'upgrade.json').read_text(encoding='utf8'))
    for rel, body in files().items():
        path = root / rel
        if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink():
            raise SystemExit(f"Unsafe destination: {path}")
        if path.exists():
            old = path.read_text(encoding='utf8')
            if old == body:
                continue
            if hashlib.sha256(old.encode()).hexdigest() not in known.get(rel, ()):
                raise SystemExit(f"Conflict, no changes made: {path}")
        yield path,body
    settings=root/'settings.json'
    try:
        update=preflight.settings_update(settings)
    except (OSError,ValueError) as error:
        raise SystemExit(f"Cannot merge {settings}. No changes made. {error}") from error
    if update:
        yield settings,update


def backup_path(path):
    name = path.name+'.pre-v'+roster.VERSION.replace('.','-')
    candidate = path.with_name(name)
    serial = 1
    while candidate.exists() or candidate.is_symlink():
        serial += 1
        candidate = path.with_name(f'{name}.{serial}')
    return candidate


def atomic_write(path,body):
    handle=tempfile.NamedTemporaryFile(dir=path.parent,delete=False)
    staged=Path(handle.name)
    try:
        with handle:
            handle.write(body.encode('utf8'))
            handle.flush()
            os.fsync(handle.fileno())
        if path.exists():
            staged.chmod(path.stat().st_mode & 0o777)
        os.replace(staged,path)
    finally:
        staged.unlink(missing_ok=True)


def install(root, dry):
    pending = list(changes(root))
    for path, body in pending:
        print(path)
        if dry:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            backup = backup_path(path)
            with backup.open('xb') as copy:
                if hasattr(os,'fchmod'):
                    os.fchmod(copy.fileno(),0o600)
                copy.write(path.read_bytes())
        atomic_write(path,body)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--claude-dir", type=Path, default=Path(".claude"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    install(args.claude_dir, args.dry_run)
