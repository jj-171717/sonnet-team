"""Session-local refinement controller. Only explicit check runs a command."""
import argparse
import hashlib
import json
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

DEPTH = dict(trivial=1,easy=2,medium=3,hard=5,extreme=8)


def begin(level,cap,author):
    if cap<=0 or not author.strip():
        raise ValueError('Need a positive allowance and author')
    return dict(status='continue',limit=DEPTH[level],remaining=cap,author=author,
                best_score=-1,best_verified=None,stale=0,history=[],nudged=-1,
                expires=time.time()+3600)


def validate(state,score,reviewer,spent):
    if state['status']!='continue':
        raise ValueError('Loop already stopped')
    if not 0<=score<=100 or spent<=0:
        raise ValueError('Invalid score or token estimate')
    if not reviewer.strip() or reviewer.strip().casefold()==state['author'].strip().casefold():
        raise ValueError('Supply a separate reviewer ID')


def decision(state,score,passed):
    if time.time()>=state['expires']:
        return 'expired'
    if state['remaining']<0:
        return 'budget'
    if passed and score==100:
        return 'accepted'
    if state['remaining']<=0:
        return 'budget'
    if state['stale']>=2:
        return 'stalled'
    if len(state['history'])>=state['limit']:
        return 'limit'
    return 'continue'


def advance(state,score,passed,reviewer,revision,spent):
    validate(state,score,reviewer,spent)
    entry = dict(score=score,passed=passed,reviewer=reviewer,revision=revision,spent=spent)
    state['history'].append(entry)
    state['remaining'] -= spent
    improved = passed and (not state['best_verified'] or score>state['best_verified']['score'])
    if len(state['history'])>1:
        state['stale'] = 0 if improved else state['stale']+1
    state['best_score'] = max(state['best_score'],score)
    if improved:
        state['best_verified'] = entry
    state['status'] = decision(state,score,passed)


def hook(state):
    if state['status']!='continue' or state['nudged']==len(state['history']):
        return {}
    state['nudged'] = len(state['history'])
    return dict(decision='block',reason='Sonnet Team has an unfinished pass. Inspect loop status. '
                'Address the first unmet check, retest and record once. If blocked, cancel and report.')


def git(*args):
    return subprocess.check_output(['git',*args],text=True).strip()


def connect():
    root = Path(git('rev-parse','--git-common-dir')).resolve()
    db = sqlite3.connect(root/'sonnet-loop.db')
    db.execute('CREATE TABLE IF NOT EXISTS loops(id PRIMARY KEY,data)')
    return db


def run_test(command):
    try:
        return subprocess.run(command,stdout=sys.stderr,timeout=300).returncode,None
    except subprocess.TimeoutExpired:
        return None,'timeout'
    except OSError:
        return None,'launch failed'


def check(args,state):
    validate(state,args.score,args.reviewer,args.spent)
    if not args.command or git('status','--porcelain'):
        raise ValueError('Need a trusted command and clean locally committed candidate')
    fingerprint = hashlib.sha256(json.dumps(args.command).encode()).hexdigest()
    if state.setdefault('command_hash',fingerprint)!=fingerprint:
        raise ValueError('Test command changed. Restore the original command.')
    revision = git('rev-parse','HEAD')
    code,error = run_test(args.command)
    unchanged = revision==git('rev-parse','HEAD') and not git('status','--porcelain')
    advance(state,args.score,code==0 and unchanged,args.reviewer,revision,args.spent)
    state['history'][-1].update(exit_code=code,unchanged=unchanged,error=error)


def operate(args,state):
    if args.action=='start':
        if state and state['status']=='continue':
            raise ValueError('Resume active task or explicitly cancel it')
        return dict(begin(args.level,args.cap,args.author),route=getattr(args,'route','other'))
    if not state:
        raise ValueError('No active record')
    if args.action=='cancel':
        state['status']='cancelled'
    return state


def read(db,key):
    row = db.execute('SELECT data FROM loops WHERE id=?',(key,)).fetchone()
    state = json.loads(row[0]) if row else None
    if state and state['status']=='continue' and time.time()>state['expires']:
        state['status']='expired'
    return state


def save_regression(db,state):
    if state.get('route')!='compact' or state['status'] not in ('limit','budget','stalled'):
        return
    last = state['history'][-1]
    if last['error'] or not last['unchanged'] or last['exit_code']<0:
        return
    if last['passed'] and last['score']==100:
        return
    db.execute('CREATE TABLE IF NOT EXISTS compact_reset(id PRIMARY KEY,stamp)')
    db.execute('INSERT OR REPLACE INTO compact_reset VALUES(1,?)',(time.time(),))


def verify_pass(db,key,args):
    state = read(db,key)
    if not state:
        raise ValueError('Start a loop first')
    original = json.dumps(state)
    check(args,state)
    saved = db.execute('UPDATE loops SET data=? WHERE id=? AND data=?',
                       (json.dumps(state),key,original))
    if not saved.rowcount:
        raise ValueError('State changed during check. Read status before retrying.')
    save_regression(db,state)
    return state


def process(args,session):
    if not session or session.startswith('${'):
        raise ValueError('Missing session ID')
    key = hashlib.sha256(session.encode()).hexdigest()
    with connect() as db:
        if args.action=='check':
            return verify_pass(db,key,args)
        db.execute('BEGIN IMMEDIATE')
        state = read(db,key)
        if args.action=='stop':
            result = hook(state) if state else {}
        else:
            result = state = operate(args,state)
        if state: db.execute('INSERT OR REPLACE INTO loops VALUES(?,?)',(key,json.dumps(state)))
        return result


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='action',required=True)
    subs.add_parser('stop')
    for name in ('start','check','status','cancel'):
        sub = subs.add_parser(name)
        sub.add_argument('session')
        if name=='start':
            sub.add_argument('level',choices=DEPTH)
            sub.add_argument('cap',type=int)
            sub.add_argument('author')
            sub.add_argument('--route',choices=['compact','full','other'],default='other')
        if name=='check':
            check_fields(sub)
    return parser.parse_args()


def check_fields(sub):
    sub.add_argument('score',type=int)
    sub.add_argument('reviewer')
    sub.add_argument('spent',type=int)
    sub.add_argument('command',nargs=argparse.REMAINDER)


def main():
    args = arguments()
    try:
        session = json.load(sys.stdin).get('session_id') if args.action=='stop' else args.session
        print(json.dumps(process(args,session)))
    except (ValueError,sqlite3.Error,OSError,subprocess.SubprocessError) as error:
        if args.action!='stop':
            raise SystemExit(str(error))
        print('{}')


if __name__=='__main__':
    main()
