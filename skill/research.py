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


QUESTIONS = {
    'lookup':'Which source directly answers the question, and what is uncertain?',
    'trivial':'Which local constraint matters and what quick check confirms it?',
    'docs':'Which implementation or example establishes the documented behavior?',
    'bug':'What is the earliest reproducible failure and what would disprove its cause?',
    'feature':'Which existing behavior can be reused and what acceptance test distinguishes success?',
    'complex':'Which dependency is most likely to break and how can we isolate it?',
    'game':'Which player action is most at risk and how can we replay it in Unity?',
    'web-game':'What must the player see before the first input, and how can we test it on a phone?',
    'audit':'Which requirement has the weakest evidence and what check would expose a gap?',
}


def sources(items):
    refs={}
    for item in items:
        name=label(item)
        if not name.startswith('https://'):
            name=str(Path(name))
        if name not in refs:
            if len(refs)>=6:
                raise ValueError('Supply at most six distinct sources')
            refs[name]=reference(name)
    return refs


def previous(db,identity):
    row=db.execute('SELECT data FROM notes WHERE id=?',(identity,)).fetchone()
    return json.loads(row[0]) if row else None


def refresh_key(note):
    return 'research-'+guard.digest(json.dumps(note,sort_keys=True))[:24]


def save(root,args):
    refs=sources(args.source)
    entry=fresh_entry(args.kind,args.new_entry) if args.new_entry is not None else None
    identity=key(args.run,args.kind)
    with sqlite3.connect(database(root)) as db:
        db.execute('CREATE TABLE IF NOT EXISTS notes(id PRIMARY KEY,data)')
        db.execute('BEGIN IMMEDIATE')
        old=previous(db,identity)
        if old and not args.replace:
            raise ValueError('Existing handoff. Replan and use --replace with its current claim key.')
        if args.replace:
            if not old or refresh_key(old)!=args.replace:
                raise ValueError('Research note changed. Replan before replacing it.')
            if old.get('new_entry'):
                if entry and entry!=old['new_entry']:
                    raise ValueError('Cannot change game target')
                entry=old['new_entry']
        if not refs and (not entry or entry_path(entry).exists()):
            raise ValueError('Supply current sources for existing work')
        note=dict(sources=refs,new_entry=entry,finding=label(args.finding),approach=label(args.approach),
                  check=label(args.check),time=time.time(),agent=roster.profile('scout')['agent'])
        db.execute('INSERT OR REPLACE INTO notes VALUES(?,?)',(identity,json.dumps(note)))


def changed(name,stamp):
    try:
        return reference(name)!=stamp
    except (OSError,ValueError,RuntimeError):
        return True


def inspect_note(note,current,forced=False):
    refs=note['sources']
    if forced or not 0<=time.time()-note['time']<TTL:
        return ('contradiction' if forced else 'expired'),list(refs),[]
    stale=[name for name,stamp in refs.items() if changed(name,stamp)]
    stable=[name for name in refs if name not in stale and refs[name]!='external']
    if stale or not (refs or note.get('new_entry')):
        return 'source-changed',stale,stable
    if current and 'external' not in refs.values():
        return 'external-required',[],stable
    return None,[],stable


def load_note(root,run,kind):
    if not database(root).is_file():
        return None
    with sqlite3.connect(database(root)) as db:
        return previous(db,key(run,kind))


def lookup(root,run,kind,current):
    note=load_note(root,run,kind)
    return note if note and not inspect_note(note,current)[0] else None


def status(args):
    if not args.run_id:
        return None
    root=Path(guard.git('rev-parse','--git-common-dir'))
    if guard.git('rev-parse','--show-prefix'):
        raise ValueError('Plan from the project root')
    note=load_note(root,args.run_id,args.kind)
    if not note:
        if args.refresh and guard.digest('research') in getattr(args,'research_claims',()):
            args.recheck=dict(claim_key='research-recovery',reason='missing-note',recheck=[],unchanged=[])
        return None
    claim=refresh_key(note)
    waiting=guard.digest(claim) in getattr(args,'research_claims',())
    reason,stale,stable=inspect_note(note,args.current,args.refresh)
    if not reason and not waiting:
        return note
    args.recheck=dict(claim_key=claim,reason=reason or 'pending',recheck=stale,unchanged=stable)
    return None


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
    gap=getattr(args,'recheck',None)
    result.update(gap or dict(claim_key='research',reason='new-task'))
    result['question']=QUESTIONS[args.kind]
    if args.current:
        result['question']+=' Verify a current authoritative external source.'
    if guard.digest(result['claim_key']) in getattr(args,'research_claims',()) or (args.researched and not gap):
        return dict(result,next='Wait for the existing scout and record its evidence before replanning.')
    if remaining is not None and remaining<2000:
        return dict(result,decision='budget-stop',next='Insufficient research allowance')
    if gap and gap['reason']!='missing-note':
        result['question']='Recheck only the flagged evidence and its impact. '+result['question']
    return dict(result,waves=[['scout']],reserved=2000,decision='dispatch',includes=shared_job(args),
                next=('Recheck flagged evidence, reconcile the conclusion and use research.py --replace CLAIM_KEY.'
                      if gap and gap['reason']!='missing-note' else 'Record the scout handoff with research.py, then plan the same run again'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('kind')
    parser.add_argument('--replace',help='Refresh claim key for the specific previous note')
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
