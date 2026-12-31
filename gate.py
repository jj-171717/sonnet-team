"""Offline screening for the predefined paired 30-task benchmark."""
import csv
import random
import sys
import compare


def groups(data):
    grouped = {}
    for (task,trial),pair in data.items():
        if not task.strip() or not trial.strip():
            raise ValueError('Missing task or trial')
        delta = pair['hybrid'][0]-pair['opus'][0]
        grouped.setdefault(task,[]).append(delta)
    if len(grouped)!=30 or any(len(scores)!=3 for scores in grouped.values()):
        raise ValueError('Require 30 tasks with three paired trials each')
    return [sum(scores)/3 for scores in grouped.values()]


def screen(data,critical):
    deltas = groups(data)
    rng = random.Random(42)
    means = sorted(sum(rng.choices(deltas,k=30))/30 for _ in range(10000))
    report = compare.report(data)
    report.update(lower95=means[249],upper95=means[9749],critical=critical)
    report['passes_numeric_gates'] = means[249]>=-3 and report['below_half'] and not critical
    return report


def evaluate(path):
    data = compare.load(path)
    with open(path,newline='',encoding='utf8') as file:
        rows = list(csv.DictReader(file))
    if any(row.get('critical') not in ('0','1') for row in rows):
        raise ValueError('Mark critical regressions with 0 or 1 for every row')
    return screen(data,any(r['critical']=='1' for r in rows if r['arm']=='hybrid'))


if __name__=='__main__':
    print(evaluate(sys.argv[1]))
