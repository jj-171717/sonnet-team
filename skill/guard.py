"""Local session metrics, scoped evidence and planned cost reservations."""
import argparse
import sys
import allowance
import meter
import roster
import hashlib
import json
import sqlite3
import statistics
import time
from decimal import Decimal, InvalidOperation
from pathlib import Path
import subprocess

def git(*args):
    return subprocess.check_output(["git", *args], text=True,stderr=subprocess.PIPE).strip()


def setup(db):
    allowance.setup(db)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS usage(session PRIMARY KEY,kind,cost,inputs,outputs,reads,writes,failed);
    CREATE TABLE IF NOT EXISTS holds(run,job,kind,baseline,amount,PRIMARY KEY(run,job));
    CREATE TABLE IF NOT EXISTS claims(run,job,cap,PRIMARY KEY(run,job));
    CREATE TABLE IF NOT EXISTS memory(key PRIMARY KEY,proof,expires);
    """)
    return db


def number(value, integer=False):
    if type(value) not in ((int,) if integer else (int,float)):
        raise ValueError('Missing or invalid metric')
    if not Decimal(str(value)).is_finite() or value < 0:
        raise ValueError('Expected finite nonnegative metric')
    return value


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def record(db,kind,row):
    if row.get('type')!='result' or not row.get('session_id') or type(row.get('is_error'))!=bool:
        raise ValueError('Need a complete session result')
    usage = row['usage']
    cost = number(row.get('total_cost_usd'))
    tokens = [number(usage.get(k),True) for k in ('input_tokens','output_tokens')]
    for key in ('cache_read_input_tokens','cache_creation_input_tokens'):
        tokens.append(number(usage[key],True) if key in usage else None)
    data = (digest(row['session_id']),kind,cost,*tokens,row['is_error'])
    old = db.execute('SELECT * FROM usage WHERE session=?',data[:1]).fetchone()
    if old and old!=data:
        raise ValueError('Conflicting session. Use one fresh session per task.')
    db.execute('INSERT OR IGNORE INTO usage VALUES(?,?,?,?,?,?,?,?)',data)


def money(value):
    try:
        amount = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError('Invalid USD amount') from error
    if not amount.is_finite() or amount<=0:
        raise ValueError('USD amounts must be positive finite numbers')
    if amount.adjusted()>8 or amount.as_tuple().exponent < -12:
        raise ValueError('Use USD amounts under 1 billion with up to 12 decimal places')
    return amount


class BaselineChanged(ValueError):
    """The task already has a different reference cost."""


def balances(db,run,baseline):
    rows = db.execute('SELECT job,baseline,amount FROM holds WHERE run=?',(run,)).fetchall()
    if rows and baseline is None:
        baseline = rows[0][1]
    reference = money(baseline) if baseline is not None else None
    if any(money(base)!=reference for _,base,_ in rows):
        raise BaselineChanged('baseline changed')
    actual=meter.costs(db,run)
    spent=sum((max(money(amount),actual.get(job,0)) for job,_,amount in rows),actual.get(None,Decimal(0)))
    return reference,spent,{job for job,_,_ in rows}


def limit(reference):
    return reference*Decimal('0.49')


def hold(db,run,job,kind,account,amount,commit=True):
    # The caller locks the ledger before reading the balance.
    reference,spent,keys = account
    if job in keys:
        return 'duplicate'
    if amount is None:
        return 'estimate required'
    if not reference or not amount or spent+money(amount)>limit(reference):
        return 'blocked'
    if not commit:
        return 'preview'
    values = (run,job,kind,str(reference),str(amount))
    db.execute('INSERT INTO holds VALUES(?,?,?,?,?)',values)
    return 'reserved'


def reserve(db,run,job,kind,baseline,amount):
    with db:
        db.execute('BEGIN IMMEDIATE')
        if not baseline or not amount:
            return 'blocked'
        try:
            account = balances(db,run,baseline)
        except BaselineChanged:
            return 'baseline changed'
        return hold(db,run,job,kind,account,amount)


def claim_status(db,run,job,cap):
    rows = db.execute('SELECT job,cap FROM claims WHERE run=?',(run,)).fetchall()
    if any(limit!=cap for _,limit in rows):
        return 'limit changed'
    if any(previous==job for previous,_ in rows):
        return 'duplicate'
    return None


def claim(db,run,key,cap,role=None):
    job,run = digest(' '.join(key.split())),run.strip()
    if not key.strip() or not run or cap<=0:
        raise ValueError('Supply job, run and positive allowance')
    with db:
        db.execute('BEGIN IMMEDIATE')
        status = claim_status(db,run,job,cap)
        if status:
            return status
        reference,spent,_=balances(db,run,None)
        if reference and spent>limit(reference):
            return 'blocked'
        estimate = allowance.estimates(db).get(role,2000)
        if allowance.used(db,run)+estimate>cap:
            return 'blocked'
        db.execute('INSERT INTO claims VALUES(?,?,?)',(run,job,cap))
        allowance.record(db,run,job,role,estimate)
        return 'reserved'


def remember(db,key,proof,now):
    if not proof.strip() or len(proof)>800:
        raise ValueError('Supply 1–800 characters of sanitized evidence')
    db.execute('DELETE FROM memory WHERE expires<=?',(now,))
    db.execute('INSERT OR REPLACE INTO memory VALUES(?,?,?)',(key,proof,now+86400))


def recall(db,key,now):
    row = db.execute('SELECT proof FROM memory WHERE key=? AND expires>?',(key,now)).fetchone()
    return row[0] if row else None


def summary(db,kind):
    rows = db.execute('SELECT cost,inputs,outputs,failed FROM usage WHERE kind=?',(kind,)).fetchall()
    if not rows:
        return {'sessions':0}
    costs,inputs,outputs,errors = zip(*rows)
    return dict(sessions=len(rows),median_usd=statistics.median(costs),usd=sum(costs),
                input_tokens=sum(inputs),output_tokens=sum(outputs),errors=sum(errors))


def cache(db,args):
    if git('status','--porcelain'):
        return 'dirty checkout, skip cache'
    key = digest(json.dumps([git('rev-parse','HEAD'),args.kind,args.key]))
    if args.action=='remember':
        remember(db,key,args.proof,time.time())
        return 'stored'
    return recall(db,key,time.time())


def reconcile(db,run,key,amount):
    # Raise this pass's hold once. A cheaper pass never frees an estimated reserve.
    job = digest(' '.join(key.split()))
    with db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT amount FROM holds WHERE run=? AND job=?',(run,job)).fetchone()
        if not row:
            return dict(status='unknown booking')
        held = max(money(row[0]),money(amount))
        db.execute('UPDATE holds SET amount=? WHERE run=? AND job=?',(str(held),run,job))
        reference,spent,_ = balances(db,run,None)
        room = limit(reference)-spent
        return dict(status='recorded' if room>=0 else 'over budget',held_usd=str(held),
                    remaining_usd=str(max(0,room)),over_usd=str(max(0,-room)))


def sync(db,args):
    db.execute('BEGIN IMMEDIATE')
    meter.save(db,args)
    run=args.run.strip()
    totals=meter.totals(db,run)
    reference,spent,_=balances(db,run,None)
    tokens=allowance.used(db,run)
    cap=db.execute('SELECT MIN(cap) FROM claims WHERE run=?',(run,)).fetchone()[0]
    over=(cap is not None and tokens>cap) or (reference is not None and spent>limit(reference))
    return dict(totals,planned_tokens_used=tokens,status='over budget' if over else 'recorded')


def execute(db,args):
    if args.action=='sync':
        return sync(db,args)
    if args.action=='import':
        record(db,args.kind,json.loads(Path(args.file).read_text(encoding='utf8')))
    if args.action in ('import','stats'):
        return summary(db,args.kind)
    if args.action=="claim":
        return claim(db,args.run,args.key,args.cap,args.role)
    if args.action=='observe':
        return allowance.observe(db,args.run.strip(),digest(' '.join(args.key.split())),args.tokens)
    if args.action=='actual':
        return reconcile(db,args.run.strip(),args.key,args.usd)
    if args.action=='reserve':
        return reserve(db,args.run,digest(' '.join(args.key.split())),args.kind,args.baseline,args.usd)
    return cache(db,args)


def configure_claim(commands):
    sub = commands.add_parser('claim')
    sub.add_argument('key')
    sub.add_argument('run')
    sub.add_argument('cap',type=int)
    sub.add_argument('--role',choices=roster.JOBS)
    observed = commands.add_parser('observe')
    observed.add_argument('run')
    observed.add_argument('key')
    observed.add_argument('tokens',type=int)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action',required=True)
    sync_cmd=commands.add_parser('sync')
    sync_cmd.add_argument('run')
    sync_cmd.add_argument('file')
    sync_cmd.add_argument('--book')
    owner=sync_cmd.add_mutually_exclusive_group(required=True)
    owner.add_argument('--lead',action='store_true')
    owner.add_argument('--worker')
    actual = commands.add_parser('actual')
    actual.add_argument('run')
    actual.add_argument('key')
    actual.add_argument('usd',type=money)
    configure_claim(commands)
    configure_metrics(commands)
    return parser.parse_args()

def configure_metrics(commands):
    for action in ('import','stats','reserve','remember','recall'):
        sub = commands.add_parser(action)
        sub.add_argument('kind')
        if action in ('remember','recall','reserve'):
            sub.add_argument('key')
        if action in ('import','remember'):
            sub.add_argument('file' if action=='import' else 'proof')
        if action=='reserve':
            sub.add_argument('run')
            for name in ('baseline','usd'):
                sub.add_argument(name,type=money)


if __name__=='__main__':
    args = arguments()
    root = Path(git('rev-parse','--git-common-dir')).resolve()
    with setup(sqlite3.connect(root/'sonnet-metrics.db')) as db:
        try:
            result = execute(db,args)
        except (ValueError,OSError,sqlite3.IntegrityError,InvalidOperation):
            db.rollback()
            print('Invalid or conflicting usage record',file=sys.stderr)
            raise SystemExit(2)
        print(json.dumps(result))
    if args.action in ('reserve','claim') and result!='reserved':
        raise SystemExit(2)
    if args.action=='observe' and result!='recorded':
        raise SystemExit(2)
    if args.action in ('sync','actual') and result['status']!='recorded':
        raise SystemExit(2)
