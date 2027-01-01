"""Choose between independently measured complex-task routes without model calls."""
import argparse
import hashlib
import json
import math
import sqlite3
import subprocess
import time
from decimal import Decimal
from pathlib import Path

from roster import VERSION
AGE = 30*86400


def validate(row):
    if not isinstance(row.get('task'),str) or not row['task'].strip():
        raise ValueError('Missing task ID')
    for key in ('critical','full_pass','compact_pass'):
        if type(row.get(key))!=bool:
            raise ValueError('Require boolean '+key)
    for key in ('full_score','compact_score','full_usd','compact_usd'):
        value = row.get(key)
        if type(value) not in (int,float) or not math.isfinite(value):
            raise ValueError('Invalid '+key)
        if not (0<=value<=100 if key.endswith('score') else value>0):
            raise ValueError('Out of range '+key)


def forecast(rows,route):
    costs = sorted(r[route+'_usd'] for r in rows)
    accepted = sum(r[route+'_pass'] for r in rows)
    return dict(p90_usd=costs[math.ceil(.9*len(costs))-1],
                accepted=accepted,cost_per_pass=sum(map(lambda x: Decimal(str(x)),costs))/accepted
                if accepted else None)


def reason(rows,small,full):
    if any(r['critical'] or not r['compact_pass'] for r in rows):
        return 'compact regression'
    if any(r['full_score']-r['compact_score']>3 for r in rows):
        return 'quality loss'
    if len(rows)<12:
        return 'insufficient pairs'
    if not full['accepted'] or small['cost_per_pass']>Decimal('.8')*full['cost_per_pass']:
        return 'insufficient savings'
    return 'qualified'


def policy(rows):
    if not rows:
        return dict(compact=False,pairs=0,reason='no history')
    for row in rows:
        validate(row)
    if len({r['task'].strip() for r in rows})!=len(rows):
        raise ValueError('Duplicate task')
    small,full = forecast(rows,'compact'),forecast(rows,'full')
    outcome = reason(rows,small,full)
    return dict(compact=outcome=='qualified',pairs=len(rows),reason=outcome,
                compact_p90_usd=small['p90_usd'],full_p90_usd=full['p90_usd'])


def qualified(stats):
    return stats['compact'] and stats['compact_p90_usd']<=stats['full_p90_usd']


def select(waves,risk,mode,stats):
    blocked = stats.get('suspended') or stats['reason'] in ('quality loss','compact regression')
    if ['builder'] in waves and ['critical'] in waves:
        if blocked or (mode=='balanced' and not qualified(stats)):
            return []
    if risk=='normal' and mode=='balanced' and qualified(stats) and ['engineer'] in waves:
        research = [wave for wave in waves if wave==['scout']]
        return research+[['debug'],['tests'],['runner'],['builder'],['runner'],['critical']]
    return waves


def location():
    result = subprocess.run(['git','rev-parse','--git-common-dir'],capture_output=True,text=True)
    if result.returncode:
        return None
    return Path(result.stdout.strip()).resolve()/'sonnet-routes.db'


def store(db,row):
    validate(row)
    clean = {k:row[k] for k in ('full_pass','compact_pass','critical','full_usd',
                                 'compact_usd','full_score','compact_score')}
    clean['task'] = hashlib.sha256(row['task'].strip().encode()).hexdigest()
    db.execute('CREATE TABLE IF NOT EXISTS pairs(version,id,stamp,data,PRIMARY KEY(version,id))')
    db.execute('INSERT INTO pairs VALUES(?,?,?,?)',(VERSION,clean['task'],time.time(),json.dumps(clean)))


def reset_time(path):
    if not path.exists():
        return 0
    with sqlite3.connect(path) as db:
        table = db.execute("SELECT 1 FROM sqlite_master WHERE name='compact_reset'").fetchone()
        if not table:
            return 0
        return db.execute('SELECT stamp FROM compact_reset WHERE id=1').fetchone()[0]


def recent(path,cutoff):
    if not path.exists():
        return []
    with sqlite3.connect(path) as db:
        records = db.execute('SELECT data FROM pairs WHERE version=? AND stamp>?',
                             (VERSION,cutoff))
        return [json.loads(data) for data, in records]


def history():
    path = location()
    if not path:
        return policy([])
    try:
        reset = reset_time(path.with_name('sonnet-loop.db'))
        stats = policy(recent(path,max(reset,time.time()-AGE)))
        if reset and not stats['compact']:
            stats.update(suspended=True,reason='fresh qualification required')
        return stats
    except (sqlite3.Error,ValueError,TypeError,KeyError,OverflowError):
        return dict(compact=False,suspended=True,pairs=0,reason='history unavailable')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--add',type=Path)
    args = parser.parse_args()
    if args.add:
        path = location()
        if not path:
            parser.error('Run in a Git project')
        with sqlite3.connect(path) as db:
            store(db,json.loads(args.add.read_text(encoding='utf8')))
    print(json.dumps(history()))
