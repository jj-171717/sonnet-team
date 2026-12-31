"""Offline comparison of paired results. Never starts a model."""
import csv
from decimal import Decimal
from fractions import Fraction
import sys
import statistics


def load(path):
    tasks = {}
    with open(path,newline='',encoding='utf8') as source:
        for row in csv.DictReader(source):
            key = row['task'],row['trial']
            arm = row['arm']
            if arm not in ('opus','hybrid') or arm in tasks.setdefault(key,{}):
                raise ValueError('Invalid or duplicate arm')
            score,cost,accepted = float(row['score']),Decimal(row["usd"]),int(row['accepted'])
            if not (0<=score<=100 and cost.is_finite() and cost>0 and accepted in (0,1)):
                raise ValueError('Invalid metrics')
            tasks[key][arm] = score,cost,accepted
    if not tasks or any(len(pair)!=2 for pair in tasks.values()):
        raise ValueError('Need complete matched pairs')
    return tasks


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


if __name__=='__main__':
    print(report(load(sys.argv[1])))
