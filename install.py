"""Install a project-local Claude Code team without changing global defaults."""
import argparse
import os
import tempfile
from pathlib import Path

import json
import hashlib
import roster


BASE = Path(__file__).resolve().parent
SKILL = (BASE/'workflow.md').read_text(encoding='utf8')


def files():
    result = {'agents/'+key:body for key,body in roster.definitions().items()}
    result['skills/sonnet-team/SKILL.md'] = SKILL
    for script in roster.RUNTIME:
        result['skills/sonnet-team/'+script] = (BASE/script).read_text(encoding='utf8')
    return result


def changes(root):
    versions = [json.loads((BASE/name).read_text()) for name in ("legacy.json","v2.json","v3.json","v31.json","v32.json","v321.json","v33.json","v34.json","v341.json","v35.json","v36.json","v37.json","v38.json","v39.json","v400.json","v400-final.json","v401.json","v402.json","v403.json","v41rc1.json","v42rc1.json","v42rc2.json","v42rc3.json","v43rc1.json","v44rc1.json","v45rc1.json","v46rc1.json","v47rc1.json","v48rc1.json","v49rc1.json","v497rc1.json")]
    for rel, body in files().items():
        path = root / rel
        if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink():
            raise SystemExit(f"Unsafe destination: {path}")
        if path.exists():
            old = path.read_text(encoding='utf8')
            if old == body:
                continue
            if hashlib.sha256(old.encode()).hexdigest() not in {data.get(rel) for data in versions}:
                raise SystemExit(f"Conflict, no changes made: {path}")
        yield path,body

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
                copy.write(path.read_bytes())
        atomic_write(path,body)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--claude-dir", type=Path, default=Path(".claude"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    install(args.claude_dir, args.dry_run)
