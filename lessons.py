"""Private, reversible regression reminders derived from pinned repair history."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import time

import loop
import roster
import proof
import suite

TTL=7*86400


def scope(source):
    path=Path(source)
    if path.is_absolute() or '..' in path.parts or not path.parts or loop.git('rev-parse','--show-prefix'):
        raise ValueError('Use a relative source path from the Git root')
    return path.as_posix()


def fingerprint(source):
    path=suite.project_file(source)
    if path.is_symlink() or path.resolve()!=Path.cwd()/source or loop.git('status','--porcelain'):
        raise ValueError('Use a tracked regular file in a clean checkout')
    blob=loop.git('rev-parse','--verify','HEAD:'+source)
    if loop.git('hash-object','--',source)!=blob:
        raise ValueError('Source differs from Git')
    return blob


def evidence(db,session,source):
    state=loop.read(db,hashlib.sha256(session.encode()).hexdigest())
    if not loop.verify(state)['verified']:
        raise ValueError('Verify the pinned repair at HEAD first')
    prior=[entry for entry in state['history'][:-1] if not entry['passed']]
    if not prior:
        raise ValueError('No failed check to learn from')
    failure=prior[-1]
    if failure['error'] or not failure['unchanged'] or failure['exit_code']!=1:
        raise ValueError('Require a stable failing assertion')
    changed=loop.git('diff','--name-only',failure['revision'],'HEAD','--',':(literal)'+source)
    if not changed:
        raise ValueError('The selected source did not change in the repair')
    return state['suite'],failure


def save(db,args,key):
    pin,failure=evidence(db,args.session,key)
    stage=loop.failed_stage(failure)
    if stage not in pin['stages']:
        raise ValueError('Missing failed stage')
    deps={scope(d):fingerprint(scope(d)) for d in args.depends}
    item=dict(stage=stage,dependencies=deps,source=fingerprint(key),pin=pin,version=roster.VERSION,
              failed=failure['revision'],repaired=loop.git('rev-parse','HEAD'),stamp=time.time())
    db.execute('INSERT OR REPLACE INTO lessons VALUES(?,?)',(key,json.dumps(item)))
    return dict(saved=True,stage=stage)


def show(db,key):
    row=db.execute('SELECT data FROM lessons WHERE source=?',(key,)).fetchone()
    if not row:
        raise ValueError('No reminder for this source')
    item=json.loads(row[0])
    age=time.time()-item['stamp']
    if not 0<=age<TTL or item['version']!=roster.VERSION:
        raise ValueError('Expired reminder')
    loop.git('merge-base','--is-ancestor',item['repaired'],'HEAD')
    key=key.removeprefix('success:')
    if any(fingerprint(path)!=stamp for path,stamp in item['dependencies'].items()):
        raise ValueError('Dependency changed')
    if fingerprint(key)!=item['source'] or not suite.intact(item['pin']):
        raise ValueError('Source or tests changed')
    if item['stage']=='success':
        return dict(technique=item['technique'],revision=item['repaired'],advice='Retest on the new task before reuse.')
    return dict(stage=item['stage'],failed=item['failed'],repaired=item['repaired'],
                advice='Recheck this previous failure before changing the source. Keep all required checks.')


def success(db,args,key):
    state=loop.read(db,hashlib.sha256(args.session.encode()).hexdigest())
    if not loop.verify(state)['verified']:
        raise ValueError('Require a verified clean revision')
    revision=loop.git('rev-parse','HEAD')
    binding=proof.binding_id(state,args.session,revision)
    if not db.execute('SELECT 1 FROM reviews WHERE binding=?',(binding,)).fetchone():
        raise ValueError('Bind independent approval first')
    deps={scope(d):fingerprint(scope(d)) for d in args.depends}
    item=dict(stage='success',technique=args.technique,source=fingerprint(key),pin=state['suite'],
              dependencies=deps,repaired=revision,version=roster.VERSION,stamp=time.time())
    db.execute('INSERT OR REPLACE INTO lessons VALUES(?,?)',('success:'+key,json.dumps(item)))
    return dict(saved=True,technique=args.technique)


def operate(args):
    key=scope(args.source)
    with loop.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS lessons(source TEXT PRIMARY KEY,data TEXT)')
        if args.action=='success':
            return success(db,args,key)
        if getattr(args,'positive',False):
            key='success:'+key
        if args.action=='forget':
            return dict(removed=db.execute('DELETE FROM lessons WHERE source=?',(key,)).rowcount)
        if args.action=='save':
            return save(db,args,key)
        return show(db,key)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='action',required=True)
    for action in ('save','show','forget','success'):
        command=commands.add_parser(action)
        if action=='success':
            command.add_argument('technique',choices=['lead-core','early-play','visual-check','lean-audit','batch-fix'])
        if action in ('show','forget'):
            command.add_argument('--positive',action='store_true')
        if action in ('save','success'):
            command.add_argument('session')
            command.add_argument('--depends',action='append',default=[])
        command.add_argument('source')
    try:
        print(json.dumps(operate(parser.parse_args())))
    except (OSError,ValueError,sqlite3.Error,subprocess.SubprocessError) as error:
        parser.error(str(error))


if __name__=='__main__':
    main()
