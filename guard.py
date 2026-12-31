"""Local session metrics, scoped evidence and planned cost reservations."""
import argparse
import hashlib
import json
import sqlite3
import statistics
import time
from decimal import Decimal
from pathlib import Path
import subprocess

def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def setup(db):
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


def reserve(db,run,job,kind,baseline,amount):
    with db:
        db.execute('BEGIN IMMEDIATE')
        rows = db.execute('SELECT job,baseline,amount FROM holds WHERE run=?',(run,)).fetchall()
        if any(key==job for key,_,_ in rows):
            return 'duplicate'
        if any(base!=baseline for _,base,_ in rows):
            return 'baseline changed'
        total = sum(Decimal(str(v)) for _,_,v in rows)+Decimal(str(number(amount)))
        if not amount or total>Decimal(str(number(baseline)))*Decimal('0.49'):
            return 'blocked'
        db.execute('INSERT INTO holds VALUES(?,?,?,?,?)',(run,job,kind,baseline,amount))
        return 'reserved'


def claim(db,run,key,cap):
    job = digest(' '.join(key.split()))
    if not key.strip() or not run.strip() or cap<=0:
        raise ValueError('Supply job, run and positive allowance')
    with db:
        db.execute('BEGIN IMMEDIATE')
        rows = db.execute('SELECT job,cap FROM claims WHERE run=?',(run,)).fetchall()
        if any(limit!=cap for _,limit in rows):
            return 'limit changed'
        if any(previous==job for previous,_ in rows):
            return 'duplicate'
        if (len(rows)+1)*2000>cap:
            return 'blocked'
        db.execute('INSERT INTO claims VALUES(?,?,?)',(run,job,cap))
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


def execute(db,args):
    if args.action=='import':
        record(db,args.kind,json.loads(Path(args.file).read_text(encoding='utf8')))
    if args.action in ('import','stats'):
        return summary(db,args.kind)
    if args.action=="claim":
        return claim(db,args.run,args.key,args.cap)
    if args.action=='reserve':
        return reserve(db,args.run,digest(' '.join(args.key.split())),args.kind,args.baseline,args.usd)
    return cache(db,args)


def configure_claim(commands):
    sub = commands.add_parser('claim')
    sub.add_argument('key')
    sub.add_argument('run')
    sub.add_argument('cap',type=int)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action',required=True)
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
                sub.add_argument(name,type=float)


if __name__=='__main__':
    args = arguments()
    root = Path(git('rev-parse','--git-common-dir')).resolve()
    with setup(sqlite3.connect(root/'sonnet-metrics.db')) as db:
        result = execute(db,args)
        print(json.dumps(result))
    if args.action in ('reserve','claim') and result!='reserved':
        raise SystemExit(2)
