"""Descriptive comparison of paired results. Never starts a model."""
import csv
from decimal import Decimal
from fractions import Fraction
import math
import statistics
import sys


def read_rows(path):
    with open(path,newline='',encoding='utf8') as source:
        reader = csv.DictReader(source)
        fields = reader.fieldnames or []
        if not fields or len(fields)!=len(set(fields)):
            raise ValueError('Missing or duplicate CSV columns')
        rows = list(reader)
    if any(None in row or None in row.values() for row in rows):
        raise ValueError('Inconsistent CSV row length')
    return rows


def metrics_row(row):
    score,cost,accepted = float(row['score']),Decimal(row['usd']),int(row['accepted'])
    if not (0<=score<=100 and cost.is_finite() and cost>0 and accepted in (0,1)):
        raise ValueError('Invalid metrics')
    if not -300<=cost.adjusted()<=100:
        raise ValueError('Unsupported cost magnitude')
    return score,cost,accepted


def pairs(rows):
    tasks = {}
    for row in rows:
        key = row['task'].strip(),row['trial'].strip()
        arm = row['arm']
        if not all(key) or arm not in ('opus','hybrid') or arm in tasks.setdefault(key,{}):
            raise ValueError('Invalid or duplicate task, trial or arm')
        tasks[key][arm] = metrics_row(row)
    if not tasks or any(len(pair)!=2 for pair in tasks.values()):
        raise ValueError('Need complete matched pairs')
    return tasks


def load(path):
    return pairs(read_rows(path))


def metrics(tasks,arm):
    scores,costs,accepted = zip(*(pair[arm] for pair in tasks.values()))
    if not sum(accepted):
        raise ValueError('No accepted tasks for '+arm)
    return statistics.mean(scores),sum(Fraction(str(cost)) for cost in costs)/sum(accepted)


def report(tasks):
    score,usd = metrics(tasks,'hybrid')
    reference,base = metrics(tasks,'opus')
    return dict(pairs=len(tasks),score_delta=score-reference,cost_ratio=float(usd/base),
                below_half=2*usd<base)


def performance(rows,arm):
    selected = [row for row in rows if row['arm']==arm]
    scores,costs,accepted = zip(*(metrics_row(row) for row in selected))
    if not sum(accepted):
        raise ValueError('No accepted tasks for '+arm)
    total = sum(costs)
    result = dict(mean_score=statistics.mean(scores),accepted=sum(accepted),
                  total_usd=float(total),usd_per_accepted=float(total/sum(accepted)))
    if 'seconds' in selected[0]:
        times = sorted(float(row['seconds']) for row in selected)
        if any(not math.isfinite(t) or t<0 for t in times):
            raise ValueError('Invalid duration')
        result['p95_seconds'] = times[math.ceil(.95*len(times))-1]
    if all(str(row.get('retries','')).strip() for row in selected):
        result['first_pass_rate'] = first_pass_rate(selected)
    return result


def first_pass_rate(rows):
    retries = [int(row['retries']) for row in rows]
    if any(count<0 for count in retries):
        raise ValueError('Invalid retry count')
    passed = sum(int(row['accepted']) for row,count in zip(rows,retries) if count==0)
    return passed/len(rows)


if __name__=='__main__':
    print(report(load(sys.argv[1])))
