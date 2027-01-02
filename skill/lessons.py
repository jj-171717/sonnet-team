"""Private reminders from independently approved, pinned results."""
import argparse
import hashlib
import json
from pathlib import Path
import re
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
    if ':' in source or path.is_absolute() or '..' in path.parts or not path.parts or loop.git('rev-parse','--show-prefix'):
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


def changed(source,revision):
    if revision is None:
        return
    loop.git('merge-base','--is-ancestor',revision,'HEAD')
    if not loop.git('diff','--name-only',revision,'HEAD','--',':(literal)'+source):
        raise ValueError('The selected source did not change')


def failure_stage(entry):
    stage=loop.failed_stage(entry)
    if entry['unchanged']:
        if entry['tests_passed'] and entry['decision']=='repair':
            return 'review'
        if entry['exit_code']==1:
            if stage=='challenge' and entry['error']=='challenge mismatch':
                return stage
            if stage=='performance' and entry.get('performance') and entry['error']:
                return 'timing'
            if not entry['error'] and stage:
                return stage if stage in ('focus','regression') else 'extra'
    raise ValueError('No confirmed failure on the previous candidate')


def outcome(state,key,technique):
    if technique:
        return dict(stage='success',technique=technique)
    if len(state['history'])==1:
        return dict(stage='success',outcome='first-pass')
    prior=state['history'][-2]
    stage=failure_stage(prior)
    changed(key,prior['revision'])
    return dict(stage=stage,failed=prior['revision'])


def store(db,state,key,depends,technique=None):
    if 'baseline' not in state or not 0<=time.time()-state['released_at']<TTL:
        raise ValueError('Require a recent release with a known baseline')
    item=outcome(state,key,technique)
    changed(key,state['baseline'])
    deps={scope(d):fingerprint(scope(d)) for d in depends}
    item.update(dependencies=deps,source=fingerprint(key),pin=state['suite'],version=roster.VERSION,
                repaired=loop.git('rev-parse','HEAD'),stamp=state['released_at'])
    if item['stage']=='success':
        key='success:'+key
    db.execute('CREATE TABLE IF NOT EXISTS lessons(source TEXT PRIMARY KEY,data TEXT)')
    db.execute('INSERT OR REPLACE INTO lessons VALUES(?,?)',(key,json.dumps(item)))
    return item.get('outcome',item['stage'])


def capture(db,state,args):
    key=scope(args.learn)
    if 'learned' in state:
        return 'already processed'
    state['learned']=store(db,state,key,args.depends)
    return state['learned']


def save(db,args,key):
    state=loop.read(db,hashlib.sha256(args.session.encode()).hexdigest())
    if not loop.verify(state)['verified'] or not state.get('released_at'):
        raise ValueError('Release the independently approved revision first')
    binding=proof.binding_id(state,args.session,loop.git('rev-parse','HEAD'))
    if not db.execute('SELECT 1 FROM reviews WHERE binding=?',(binding,)).fetchone():
        raise ValueError('Bind independent approval first')
    if args.action=='save' and len(state['history'])<2:
        raise ValueError('No failed check to learn from')
    technique=getattr(args,'technique',None)
    stage=store(db,state,key,args.depends,technique)
    return dict(saved=True,technique=technique) if technique else dict(saved=True,stage=stage)


def show(db,key):
    row=db.execute('SELECT data FROM lessons WHERE source=?',(key,)).fetchone()
    if not row:
        raise ValueError('No reminder for this source')
    item=json.loads(row[0])
    age=time.time()-item['stamp']
    if not 0<=age<TTL or item['version']!=roster.VERSION:
        raise ValueError('Expired reminder')
    if not isinstance(item['dependencies'],dict) or not item['pin']:
        raise ValueError('Missing source or suite evidence')
    for field in ('repaired','failed'):
        if field in item and not re.fullmatch(r'[0-9a-f]{40}(?:[0-9a-f]{24})?',item[field]):
            raise ValueError('Invalid lesson revision')
    loop.git('merge-base','--is-ancestor',item['repaired'],'HEAD')
    key=key.removeprefix('success:')
    if any(fingerprint(path)!=stamp for path,stamp in item['dependencies'].items()):
        raise ValueError('Dependency changed')
    if fingerprint(key)!=item['source'] or not suite.intact(item['pin']):
        raise ValueError('Source or tests changed')
    if item.get('outcome')=='first-pass':
        return dict(outcome='first-pass',revision=item['repaired'],advice='Retest the previously accepted behavior.')
    if item['stage']=='success':
        return dict(technique=item['technique'],revision=item['repaired'],advice='Retest on the new task before reuse.')
    return dict(stage=item['stage'],failed=item['failed'],repaired=item['repaired'],
                advice='Recheck this previous failure before changing the source. Keep all required checks.')


ADVICE={
    'first-pass':'Check the previously accepted behavior on this task.',
    'challenge':'Probe the previous edge case as well as a fresh independent challenge.',
    'timing':'Measure both viewports early and retest the final build.',
    'review':'Recheck the previous repair before requesting fresh review.',
    'focus':'Reproduce the previous focused failure first.',
    'regression':'Check the earlier regression before editing.',
    'extra':'Recheck the previous additional test before editing.',
}


def suggest(result,sources):
    path=Path(loop.git('rev-parse','--git-common-dir'))/'sonnet-loop.db'
    if not path.is_file():
        return
    try:
        with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=0.1) as db:
            for prefix in ('','success:'):
                for source in sources:
                    hint=reminder(db,prefix,source)
                    if hint:
                        result['lesson']=hint
                        return
    except (OSError,sqlite3.Error):
        return  # A busy or unavailable private database must not block planning.


def reminder(db,prefix,source):
    try:
        item=show(db,prefix+scope(source))
        outcome=item.get('outcome') or item.get('stage')
        if not outcome:
            return None  # Manually attributed techniques stay out of automatic plans.
        label=outcome if outcome in ADVICE else 'extra'
        hint=dict(source=source,outcome=label,advice=ADVICE[label],
                  revision=item.get('repaired') or item['revision'])
        if 'failed' in item:
            hint['failed']=item['failed']
        return hint
    except (OSError,ValueError,TypeError,KeyError,AttributeError,RecursionError,subprocess.SubprocessError):
        return None


def operate(args):
    key=scope(args.source)
    with loop.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS lessons(source TEXT PRIMARY KEY,data TEXT)')
        if getattr(args,'positive',False):
            key='success:'+key
        if args.action=='forget':
            return dict(removed=db.execute('DELETE FROM lessons WHERE source=?',(key,)).rowcount)
        if args.action in ('save','success'):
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
