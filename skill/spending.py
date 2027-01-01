"""Plan whole passes against the same local reservations used by guard.py."""
import argparse
import sqlite3
import subprocess
from decimal import Decimal, InvalidOperation
from pathlib import Path

import guard
import allowance
import webcheck


def dollars(text):
    try:
        return guard.money(text)
    except (ValueError,InvalidOperation) as error:
        raise argparse.ArgumentTypeError('Expected positive USD with at most 12 decimal places') from error


def identifier(text):
    if not text.strip():
        raise argparse.ArgumentTypeError('Empty identifier')
    return text.strip()


def configure(parser):
    parser.add_argument('--run',dest='run_id',type=identifier,help='Stable task ID across all retries')
    parser.add_argument('--opus-usd',type=dollars,help='Matched whole-task reference cost')
    parser.add_argument('--estimate-usd',type=dollars,help='All-in estimate of this additional pass')
    parser.add_argument('--book',type=identifier,help='Reserve the pass atomically with a unique key')


def stopped(reason,spend=None):
    return dict(decision='budget-stop',waves=[],reserved=0,route='other',
                spend=spend or dict(status=reason))


def token_room(db,args,cap):
    rows = db.execute('SELECT cap FROM claims WHERE run=?',(args.run_id,)).fetchall()
    if any(previous!=cap for previous, in rows):
        raise ValueError('limit changed')
    args.estimates = allowance.estimates(db)
    available = max(0,cap-allowance.used(db,args.run_id))
    return available if args.remaining is None else min(available,args.remaining)


def claimed(db,run,job):
    query = 'SELECT 1 FROM claims WHERE run=? AND job=?'
    return bool(db.execute(query,(run,guard.digest(job))).fetchone())


def prediction(args,result):
    evidence = result['route_evidence']
    if args.focus or args.risk!='normal' or not evidence or evidence['pairs']<12:
        return None
    return guard.money(evidence[result['route']+'_p90_usd'])


def quote(args,result,account):
    reference,spent,_ = account
    p90 = prediction(args,result)
    estimates = [value for value in (p90,args.estimate_usd) if value is not None]
    projected = max(estimates,default=None)
    cap = guard.limit(reference)
    info = dict(candidate=result['route'],limit_usd=str(cap),prior_usd=str(spent),
                remaining_usd=str(cap-spent),p90_usd=str(p90) if p90 else None,
                projected_usd=str(projected) if projected else None)
    return projected,info


def price(db,args,result,account):
    amount,info = quote(args,result,account)
    key = guard.digest(' '.join(args.book.split())) if args.book else None
    status = guard.hold(db,args.run_id,key,args.kind,account,amount,commit=bool(key))
    info['status'] = status
    if status=='reserved':
        info['remaining_usd'] = str(Decimal(info['remaining_usd'])-amount)
    if status not in ('reserved','preview'):
        return stopped(status,info)
    action = 'preview' if status=='preview' else 'dispatch'
    return dict(result,decision=action,spend=info)


def ledger_plan(db,args,cap,candidate):
    db.execute('BEGIN IMMEDIATE')
    available = token_room(db,args,cap)
    args.researched = args.researched or claimed(db,args.run_id,'research')
    result = candidate(args,available)
    webcheck.enforce(db,args,result)
    if result['decision']!='dispatch':
        return result
    account = guard.balances(db,args.run_id,args.opus_usd)
    if account[0] is not None:
        return price(db,args,result,account)
    if args.estimate_usd or args.book:
        return stopped('baseline required')
    return dict(result,spend=dict(status='unpriced'))


def plan(args,cap,candidate):
    if not args.run_id:
        if args.opus_usd or args.estimate_usd or args.book:
            raise SystemExit('Specify --run to account for previous reservations')
        return candidate(args,args.remaining)
    try:
        path = Path(guard.git('rev-parse','--git-common-dir'))/'sonnet-metrics.db'
        with guard.setup(sqlite3.connect(path)) as db:
            return ledger_plan(db,args,cap,candidate)
    except (sqlite3.Error,subprocess.CalledProcessError,OSError,InvalidOperation):
        return stopped('ledger unavailable')
    except ValueError as error:
        return stopped(str(error))
