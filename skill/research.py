"""Store one short scout handoff per task in the project's private Git directory."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import time
from urllib.parse import urlsplit

import guard
import roster

TTL = 86400


def label(value):
    if not isinstance(value,str) or not value.strip() or len(value)>600:
        raise ValueError('Use nonempty, sanitized text up to 600 characters')
    return value.strip()


def reference(value):
    source = label(value)
    if source.startswith('https://'):
        url = urlsplit(source)
        if not url.hostname or url.username is not None or any(c.isspace() for c in source):
            raise ValueError('Use a public HTTPS source without credentials')
        return 'external'
    path = Path(source)
    if path.is_absolute() or not path.resolve().is_relative_to(Path.cwd()) or not path.is_file():
        raise ValueError('Use a project file or public HTTPS reference')
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def database(root):
    return root/(roster.TEAM+'-research.db')


def key(run,kind):
    return guard.digest(json.dumps([roster.VERSION,label(run),kind]))


def entry_path(value):
    name = label(value)
    path = Path(name)
    if path.is_absolute() or ':' in name or chr(92) in name or path.suffix.lower() not in ('.html','.htm'):
        raise ValueError('Use a project-relative HTML entry')
    if any(part.startswith('.') for part in path.parts) or not name.isprintable():
        raise ValueError('Choose a visible game path inside the project')
    if any(item.is_symlink() for item in (path,*path.parents)):
        raise ValueError('Game entry cannot use symlinks')
    if any(item.exists() and not item.is_dir() for item in path.parents):
        raise ValueError('Game parent must be a directory')
    return path


def fresh_entry(kind,value):
    if kind!='web-game':
        raise ValueError('Only a new standalone web-game can use --new-entry')
    path = entry_path(value)
    if path.exists():
        raise ValueError('Entry already exists. Inspect the build and record a normal handoff.')
    if path.parent.exists():
        for item in path.parent.iterdir():
            if item.name in {'.git','.claude','.sonnet-team','.gitignore','.gitattributes'}:
                continue
            if item.is_symlink() or not item.is_file() or item.suffix.lower()!='.md':
                raise ValueError('Game directory contains existing work. Use the normal baseline.')
    return str(path)


def save(root,args):
    refs = {label(item):reference(item) for item in args.source}
    entry = fresh_entry(args.kind,args.new_entry) if args.new_entry is not None else None
    if len(refs)>6 or not (refs or entry):
        raise ValueError('Supply one to six sources')
    note = dict(sources=refs,new_entry=entry,finding=label(args.finding),approach=label(args.approach),
                check=label(args.check),time=time.time(),agent=roster.profile('scout')['agent'])
    with sqlite3.connect(database(root)) as db:
        db.execute('CREATE TABLE IF NOT EXISTS notes(id PRIMARY KEY,data)')
        db.execute('INSERT OR REPLACE INTO notes VALUES(?,?)',(key(args.run,args.kind),json.dumps(note)))


def valid(note,current):
    if not 0<=time.time()-note['time']<TTL:
        return False
    if current and 'external' not in note['sources'].values():
        return False
    if not note.get('new_entry') and not note['sources']:
        return False
    return all(reference(k)==v for k,v in note['sources'].items())


def lookup(root,run,kind,current):
    if not database(root).is_file():
        return None
    with sqlite3.connect(database(root)) as db:
        row = db.execute('SELECT data FROM notes WHERE id=?',(key(run,kind),)).fetchone()
    if row:
        note = json.loads(row[0])
        try:
            if valid(note,current):
                return note
        except (OSError,ValueError):
            return None
    return None


def status(args):
    if not args.run_id or args.refresh:
        return None
    root = Path(guard.git('rev-parse','--git-common-dir'))
    if guard.git('rev-parse','--show-prefix'):
        raise ValueError('Plan from the project root')
    return lookup(root,args.run_id,args.kind,args.current)


def verify_red(args,note):
    if not args.red_proof or args.verified or args.failures:
        return
    path = Path(args.red_proof)
    if str(path) not in note['sources'] or path.is_symlink() or path.suffix!='.json':
        raise ValueError('Require a scout-cited local JSON reproduction')
    proof = json.loads(path.read_text(encoding='utf8'))
    if not isinstance(proof,dict) or proof.get('run')!=args.run_id:
        raise ValueError('Reproduction must match this run')
    if proof.get('revision')!=guard.git('rev-parse','HEAD') or proof.get('outcome')!='test-failure':
        raise ValueError('Need a test failure on the starting revision')
    for key in ('check','expected','observed'):
        label(proof.get(key))
    if proof['expected'].strip()==proof['observed'].strip():
        raise ValueError('Expected and observed must differ')


def shared_job(args):
    if args.mode!='eco' or args.risk=='high':
        return None
    return {'complex':'debug','game':'gameplay','audit':'scope'}.get(args.kind)


def request(args,remaining):
    result = dict(division='research',waves=[],decision='research',reserved=0,route='other',
                  route_evidence=None,lead_effort='medium',next='Use --run with a unique task ID')
    if not args.run_id:
        return result
    if args.researched and not args.refresh:
        return dict(result,next='Check the claimed scout. Record its result or refresh stale evidence.')
    if remaining is not None and remaining<2000:
        return dict(result,decision='budget-stop',next='Insufficient research allowance')
    return dict(result,waves=[['scout']],reserved=2000,decision='dispatch',includes=shared_job(args),
                next='Record the scout handoff with research.py, then plan the same run again')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('kind')
    parser.add_argument('--source',action='append',default=[])
    parser.add_argument('--new-entry',help='Missing HTML entry for a new standalone web game')
    for name in ('finding','approach','check'):
        parser.add_argument('--'+name,required=True)
    args = parser.parse_args()
    try:
        if guard.git('rev-parse','--show-prefix'):
            raise ValueError('Record findings from the project root')
        save(Path(guard.git('rev-parse','--git-common-dir')),args)
    except (ValueError,OSError,sqlite3.Error,subprocess.CalledProcessError) as error:
        parser.error(str(error))


if __name__=='__main__':
    main()
