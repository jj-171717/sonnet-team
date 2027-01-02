"""Session-local refinement controller. Only explicit check runs a command."""
import argparse
import secrets
import hashlib
import json
import sqlite3
import subprocess
import sys
import time
sys.dont_write_bytecode = True
import suite
import proof
import rendercheck
from pathlib import Path

DEPTH = dict(trivial=1,easy=2,medium=3,hard=5,extreme=8)


def begin(level,cap,author):
    if cap<=0 or not author.strip():
        raise ValueError('Need a positive allowance and author')
    return dict(run_id=secrets.token_hex(16),status='continue',limit=DEPTH[level],remaining=cap,author=author,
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


def failed_stage(entry):
    return next((t['name'] for t in entry.get('tests',[]) if t['status']=='failed'),None)


def next_check(state):
    history = state['history']
    if not history:
        return 'Research once and pin the acceptance checks.'
    failed = failed_stage(history[-1])
    if history[-1].get('decision')=='repair':
        return 'Independent review requires repair. Address its findings on a new revision and retest.'
    if not failed:
        return 'Review the highest impact unmet requirement with independent evidence.'
    if len(history)>1 and failed_stage(history[-2])==failed:
        return f'Change approach. Compare both {failed} failures before editing again.'
    return f'Reproduce the failed check {failed} and repair its cause.'


def hook(state):
    if state['status']!='continue' or state['nudged']==len(state['history']):
        return {}
    state['nudged'] = len(state['history'])
    return dict(decision='block',reason=next_check(state)+
                ' Check remaining budget before work. Preserve ownership, rerun the pinned suite, '
                'obtain fresh independent review and record once. If blocked, cancel and report.')


def git(*args):
    return subprocess.check_output(['git',*args],text=True).strip()


def connect():
    root = Path(git('rev-parse','--git-common-dir')).resolve()
    db = sqlite3.connect(root/'sonnet-loop.db')
    db.execute('CREATE TABLE IF NOT EXISTS loops(id PRIMARY KEY,data)')
    return db


def run_test(command,timeout=300):
    try:
        return subprocess.run(command,stdout=sys.stderr,timeout=timeout).returncode,None
    except subprocess.TimeoutExpired:
        return None,'timeout'
    except OSError:
        return None,'launch failed'


def commands(args,state):
    if 'suite' in state:
        if args.command or git('rev-parse','--show-prefix'):
            raise ValueError('Run the pinned suite from the project root without overrides')
        return suite.resolve(state['suite'])
    if not args.command:
        raise ValueError('Supply a trusted test command')
    fingerprint = hashlib.sha256(json.dumps(args.command).encode()).hexdigest()
    if state.setdefault('command_hash',fingerprint)!=fingerprint:
        raise ValueError('Test command changed. Restore the original command.')
    return [('single',args.command)]


def prepare_check(args,state):
    if 'pending' in state:
        raise ValueError('Check in progress. Inspect status before recovery.')
    validate(state,args.score,args.reviewer,args.spent)
    if git('status','--porcelain'):
        raise ValueError('Need a clean locally committed candidate')
    revision = git('rev-parse','HEAD')
    if 'suite' in state and any(item['revision']==revision for item in state['history']):
        raise ValueError('A pinned repair needs a new revision. Inspect the prior failure.')
    steps=commands(args,state)
    if 'suite' in state:
        if not args.review:
            raise ValueError('Pinned checks require check --review FILE before the session ID')
        if args.reviewer.strip().casefold()==state['suite']['designer']:
            raise ValueError('Require a fresh critic separate from the challenge designer')
        current=dict(revision=revision,reviewer=args.reviewer)
        snapshot=dict(state,history=[current])
        args.verdict=proof.review(args.review,snapshot,args.session,checking=True)
        args.digest=hashlib.sha256(Path(args.review).read_bytes()).hexdigest()
        if state.get('web_run') or state.get('visual_run'):
            import webcheck
            webcheck.attach(args,state)
    return revision,steps


def check(args,state,prepared=None,active=lambda:True):
    revision,steps=prepared or prepare_check(args,state)
    def unchanged():
        clean = revision==git('rev-parse','HEAD') and not git('status','--porcelain')
        return active() and clean and suite.intact(state.get('suite'))
    outcome,tests = suite.execute(steps,run_test,unchanged)
    metrics=getattr(args,'metrics',None) or {}
    missed=rendercheck.misses(metrics,state.get('targets',{}))
    if missed and outcome['status']=='passed':
        outcome=dict(name='performance',status='failed',exit_code=1,unchanged=True,
                     error='Missed timing target on '+', '.join(missed),duration_ms=0)
        tests.append(outcome)
    green = outcome['status']=='passed'
    verdict=getattr(args,'verdict','unreviewed')
    passed=green and verdict=='approve' and args.score==100
    advance(state,args.score,passed,args.reviewer,revision,args.spent)
    if verdict=='unreviewed' and green and args.score==100 and state['status']=='continue':
        state['status']='tested'
    if getattr(args,'issues',None):
        state['history'][-1]['issues']=args.issues
    if getattr(args,'features',None):
        state['history'][-1]['features']=args.features
    if metrics:
        state['history'][-1]['performance']=metrics
    state['history'][-1].update(decision=verdict,play_hash=getattr(args,'play_hash',None),tests_passed=green,review_hash=getattr(args,'digest',None))
    state['history'][-1].update(exit_code=outcome['exit_code'],unchanged=outcome['unchanged'],
                                error=outcome['error'],tests=tests)


def baseline():
    result=subprocess.run(['git','rev-parse','--verify','-q','HEAD'],text=True,capture_output=True)
    if result.returncode==1:
        return None  # The first commit may come after a greenfield task starts.
    result.check_returncode()
    return result.stdout.strip()


def start(args):
    state = begin(args.level,args.cap,args.author)
    state['targets']=rendercheck.limits(args)
    state['route'] = getattr(args,'route','other')
    for name in ('web_run','visual_run'):
        run=getattr(args,name,None)
        if run is not None:
            if not args.suite or not run.strip():
                raise ValueError('Browser runs require a run ID and pinned tests')
            state[name]=run.strip()
    if state.get('web_run'):
        state['limit']=min(state['limit'],3)
    if getattr(args,'suite',None) is not None:
        if git('rev-parse','--show-prefix'):
            raise ValueError('Start from the Git project root')
        state['suite'] = suite.load(args.suite)[0]
        state['baseline']=baseline()
        if state['suite']['designer'] in {args.author.strip().casefold(),args.session.strip().casefold()}:
            raise ValueError('Challenge must come from outside the author session')
        import preflight
        if preflight.deployed() and (state.get('web_run') or state.get('visual_run')):
            import host
            host.arm(args,state)
    return state


def pending_action(args,state):
    if args.action=='status':
        return state
    if args.action in ('recover','cancel'):
        return interrupt(args,state)
    raise ValueError('Pending check must finish or be recovered first')


def operate(args,state):
    if state and 'pending' in state:
        return pending_action(args,state)
    if args.action=='recover':
        raise ValueError('No interrupted check')
    if args.action=='start':
        if state and state['status']=='continue':
            raise ValueError('Resume active task or explicitly cancel it')
        return start(args)
    if not state:
        raise ValueError('No active record')
    if args.action=='cancel':
        state['status']='cancelled'
    return state


def read(db,key):
    row = db.execute('SELECT data FROM loops WHERE id=?',(key,)).fetchone()
    state = json.loads(row[0]) if row else None
    if state and 'pending' not in state and state['status']=='continue' and time.time()>state['expires']:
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


def interrupt(args,state):
    pending=state['pending']
    if args.action=='recover' and args.attempt!=pending['id']:
        raise ValueError('Attempt ID changed')
    state.pop('pending')
    advance(state,0,False,pending['reviewer'],pending['revision'],pending['spent'])
    state['history'][-1].update(error='interrupted',tests=[],exit_code=None,unchanged=False)
    if args.action=='cancel':
        state['status']='cancelled'
    return state


def reserve_check(db,key,args):
    db.execute('BEGIN IMMEDIATE')
    state = read(db,key)
    if not state:
        raise ValueError('Start a loop first')
    prepared=prepare_check(args,state)
    state['pending']=dict(id=secrets.token_hex(16),revision=prepared[0],reviewer=args.reviewer,
                          spent=args.spent,started=time.time())
    original=json.dumps(state)
    db.execute('UPDATE loops SET data=? WHERE id=?',(original,key))
    db.commit()
    state.pop('pending')
    return state,original,prepared


def verify_pass(db,key,args):
    state,original,prepared=reserve_check(db,key,args)
    def active():
        return bool(db.execute('SELECT 1 FROM loops WHERE id=? AND data=?',(key,original)).fetchone())
    check(args,state,prepared,active)
    saved = db.execute('UPDATE loops SET data=? WHERE id=? AND data=?',
                       (json.dumps(state),key,original))
    if not saved.rowcount:
        raise ValueError('State changed during check. Read status before retrying.')
    save_regression(db,state)
    return state


def verify(state):
    if not state or git('rev-parse','--show-prefix'):
        raise ValueError('Use an existing session from its project root')
    latest = state['history'][-1] if state['history'] else {}
    current = git('rev-parse','HEAD')
    clean = not git('status','--porcelain')
    pinned = 'suite' in state and suite.intact(state['suite'])
    independent=any(t['name']=='challenge' and t['status']=='passed' for t in latest.get('tests',[]))
    measured=not state.get('web_run') or set(latest.get('performance',{}))==set(rendercheck.VIEWS)
    valid = (measured and independent and state['status']=='accepted' and pinned and clean and latest.get('passed')
             and latest.get('decision')=='approve' and latest.get('review_hash')
             and latest.get('revision')==current and latest.get('score')==100)
    return dict(verified=bool(valid),status=state['status'],tested_revision=latest.get('revision'),
                current_revision=current,clean=clean,pinned=pinned)


def release(db,key,args):
    db.execute('BEGIN IMMEDIATE')
    state=read(db,key)
    result=proof.bind(db,state,args,verify(state))
    state.setdefault('released_at',time.time())
    if args.learn is not None:
        import lessons
        result['learned']=lessons.capture(db,state,args)
    elif args.depends:
        raise ValueError('Specify --learn SOURCE before its dependencies')
    db.execute('UPDATE loops SET data=? WHERE id=?',(json.dumps(state),key))
    return result


def process(args,session):
    if not session or session.startswith('${'):
        raise ValueError('Missing session ID')
    key = hashlib.sha256(session.encode()).hexdigest()
    with connect() as db:
        if args.action=='check':
            return verify_pass(db,key,args)
        if args.action=='verify':
            return verify(read(db,key))
        if args.action=='release':
            return release(db,key,args)
        return transition(db,key,args)


def transition(db,key,args):
    db.execute('BEGIN IMMEDIATE')
    state = read(db,key)
    if args.action=='stop':
        result = hook(state) if state and 'pending' not in state else {}
    else:
        result = state = operate(args,state)
    if state: db.execute('INSERT OR REPLACE INTO loops VALUES(?,?)',(key,json.dumps(state)))
    return result


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='action',required=True)
    subs.add_parser('stop')
    for name in ('start','check','status','cancel','verify','release','recover'):
        sub = subs.add_parser(name)
        sub.add_argument('session')
        if name in ('recover','release'):
            sub.add_argument('attempt' if name=='recover' else 'review')
        if name=='release':
            sub.add_argument('--learn',metavar='SOURCE')
            sub.add_argument('--depends',action='append',default=[])
        if name=='start':
            start_fields(sub)
        if name=='check':
            check_fields(sub)
    return parser.parse_args()


def start_fields(sub):
    sub.add_argument('--feature',action='append',dest='features')
    browser=sub.add_mutually_exclusive_group()
    browser.add_argument('--web-run')
    browser.add_argument('--visual-run')
    sub.add_argument('--min-fps',type=float)
    sub.add_argument('--max-p95-ms',type=float)
    sub.add_argument('level',choices=DEPTH)
    sub.add_argument('cap',type=int)
    sub.add_argument('author')
    sub.add_argument('--suite',help='Trusted project-relative test manifest')
    sub.add_argument('--route',choices=['compact','full','other'],default='other')


def check_fields(sub):
    sub.add_argument('--play-report')
    sub.add_argument('--review',help='Independent host result for this candidate')
    sub.add_argument('score',type=int)
    sub.add_argument('reviewer')
    sub.add_argument('spent',type=int)
    sub.add_argument('command',nargs=argparse.REMAINDER)


def main():
    args = arguments()
    try:
        session = json.load(sys.stdin).get('session_id') if args.action=='stop' else args.session
        state = process(args,session)
        print(json.dumps(state))
        if args.action=='verify' and not state['verified']:
            raise SystemExit(1)
        if args.action=='check' and 'suite' in state and state['status']!='accepted':
            raise SystemExit(1)
    except (ValueError,sqlite3.Error,OSError,subprocess.SubprocessError) as error:
        if args.action!='stop':
            print(str(error),file=sys.stderr)
            raise SystemExit(2)
        print('{}')


if __name__=='__main__':
    main()
