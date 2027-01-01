"""Descriptive high vs xhigh comparisons. Never changes the installed roster."""
import argparse
from decimal import DecimalException
from fractions import Fraction
import json

import compare
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skill'))
import roster


def trial(row):
    score,usd,accepted = compare.metrics_row(row)
    checks,critical = row['checks'],row['critical']
    if checks not in ('pass','fail') or critical not in ('0','1'):
        raise ValueError('Missing check or critical status')
    if accepted and (checks!='pass' or critical=='1'):
        raise ValueError('Cannot accept a failed or critical result')
    return score,Fraction(usd),accepted


def matched(rows):
    tasks = {}
    for row in rows:
        task,setup = row['task'].strip(),row['setup'].strip()
        effort = row['effort']
        pair = tasks.setdefault(task,{'setup':setup})
        if not task or not setup or setup!=pair['setup']:
            raise ValueError('Match the frozen setup for each task')
        if effort not in ('high','xhigh') or effort in pair:
            raise ValueError('Expected one high and one xhigh observation per task')
        pair[effort] = trial(row)
    if not tasks or any(len(pair)!=3 for pair in tasks.values()):
        raise ValueError('Need complete paired observations')
    return list(tasks.values())


def totals(pairs,effort):
    scores,costs,accepted = zip(*(pair[effort] for pair in pairs))
    rate = sum(costs)/sum(accepted) if sum(accepted) else None
    stats = dict(accepted=sum(accepted),mean_score=sum(scores)/len(scores),
                 total_usd=float(sum(costs)),usd_per_accepted=float(rate) if rate else None)
    return rate,stats


def report(rows):
    pairs = matched(rows)
    role = rows[0]['role']
    if any(row['role']!=role for row in rows) or role not in roster.ROLES['xhigh']:
        raise ValueError('Compare one existing xhigh role at a time')
    low,high_stats = totals(pairs,'high')
    base,default_stats = totals(pairs,'xhigh')
    safe = all(p['high'][2] and p['high'][0]>=p['xhigh'][0] for p in pairs)
    candidate = safe and base and low<base
    return dict(role=role,pairs=len(pairs),high=high_stats,xhigh=default_stats,
                decision='confirm on fresh tasks' if candidate else 'keep default')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv')
    try:
        print(json.dumps(report(compare.read_rows(parser.parse_args().csv)),allow_nan=False))
    except (OSError,ValueError,KeyError,DecimalException) as error:
        parser.error(str(error))
