"""Reconcile disjoint, completed host sessions without retaining their text."""
import hashlib
import json
from decimal import Decimal
from pathlib import Path
import time
import suite


def setup(db):
    db.execute("""CREATE TABLE IF NOT EXISTS receipts(
        session PRIMARY KEY, run, worker, booking, usd, inputs, outputs, reads, writes, failed,
        UNIQUE(run,worker))""")


def key(text):
    if not isinstance(text,str) or not text.strip():
        raise ValueError('Missing session or job identifier')
    return hashlib.sha256(' '.join(text.split()).encode()).hexdigest()


def count(data,name):
    n=data.get(name)
    if type(n)!=int or not 0<=n<10**9:
        raise ValueError('Invalid token count')
    return n


def parse(path):
    row=json.loads(Path(path).read_text(encoding='utf8'),object_pairs_hook=suite.unique_fields,parse_float=Decimal)
    if not isinstance(row,dict) or row.get('type')!='result' or type(row.get('is_error'))!=bool:
        raise ValueError('Require a completed host result')
    data=row.get('usage')
    cost=row.get('total_cost_usd')
    if not isinstance(data,dict) or type(cost) not in (int,Decimal) or not 0<cost<10**9:
        raise ValueError('Require reported usage and positive USD')
    tokens=[count(data,k) for k in ('input_tokens','output_tokens')]
    if not sum(tokens) or Decimal(cost).as_tuple().exponent < -12:
        raise ValueError('Missing tokens or unsupported cost precision')
    for k in ('cache_read_input_tokens','cache_creation_input_tokens'):
        tokens.append(count(data,k) if k in data else None)
    return key(row.get('session_id')), (str(Decimal(cost).normalize()),*tokens,row['is_error'])


def link_worker(db,run,worker,tokens):
    values=(run,worker)
    row=db.execute('SELECT tokens FROM worker_usage WHERE run=? AND job=?',values).fetchone()
    if not row or row[0] not in (None,tokens):
        raise ValueError('Missing role claim or conflicting token count')
    db.execute('UPDATE worker_usage SET tokens=?,stamp=? WHERE run=? AND job=? AND tokens IS NULL',
               (tokens,time.time(),*values))


def save(db,args):
    session,metrics=parse(args.file)
    run=args.run.strip()
    worker=key(args.worker) if args.worker is not None else None
    booking=key(args.book) if args.book is not None else None
    bookings={r[0] for r in db.execute('SELECT job FROM holds WHERE run=?',(run,))}
    data=(session,run,worker,booking,*metrics)
    old=db.execute('SELECT * FROM receipts WHERE session=?',(session,)).fetchone()
    if old==data:
        return
    if old or not run or (booking not in bookings if bookings else booking is not None):
        raise ValueError('Conflicting session or booking')
    if worker:
        link_worker(db,run,worker,metrics[1]+metrics[2])
    db.execute('INSERT INTO receipts VALUES(?,?,?,?,?,?,?,?,?,?)',data)


def costs(db,run):
    totals={}
    for booking,amount in db.execute('SELECT booking,usd FROM receipts WHERE run=?',(run,)):
        totals[booking]=totals.get(booking,Decimal(0))+Decimal(amount)
    return totals


def totals(db,run):
    rows=db.execute('SELECT inputs,outputs,reads,writes,failed FROM receipts WHERE run=?',(run,)).fetchall()
    result=dict(sessions=len(rows),reported_usd=str(sum(costs(db,run).values(),Decimal(0))))
    for name,values in zip(('input','output','cache_read','cache_write','failed'),zip(*rows)):
        result[name]=None if None in values else sum(values)
    return result
