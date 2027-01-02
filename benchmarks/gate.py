"""Replay paired evidence locally. Exit 0 for pass, 1 for miss, 2 for invalid inputs."""
import argparse
from decimal import Decimal, DecimalException
import json
from pathlib import Path
import random
import re
import sys
import compare
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skill'))
import proof
import suite


def groups(data):
    grouped = {}
    for (task,trial),pair in data.items():
        if not task.strip() or not trial.strip():
            raise ValueError('Missing task or trial')
        delta = pair['hybrid'][0]-pair['opus'][0]
        grouped.setdefault(task,[]).append(delta)
    if len(grouped)!=30 or any(len(scores)!=3 for scores in grouped.values()):
        raise ValueError('Require 30 tasks with three paired trials each')
    return [sum(grouped[name])/3 for name in sorted(grouped)]


def screen(data,critical):
    deltas = groups(data)
    rng = random.Random(42)
    means = sorted(sum(rng.choices(deltas,k=30))/30 for _ in range(10000))
    report = compare.report(data)
    report.update(lower95=means[249],upper95=means[9749],critical=critical)
    gates = dict(quality=means[249]>=-3,cost=report['below_half'],critical=not critical)
    report['failed_gates'] = [key for key,passed in gates.items() if not passed]
    report['passes_numeric_gates'] = all(gates.values())
    return report


def result_file(root,name):
    path = root/name
    if Path(name).name!=name or path.suffix!='.json' or path.is_symlink() or not path.is_file():
        raise ValueError('Use a regular JSON file directly in the results directory')
    record = json.loads(path.read_text(encoding='utf8'),parse_float=Decimal,object_pairs_hook=suite.unique_fields)
    if not isinstance(record,dict) or record.get('type')!='result':
        raise ValueError('Expected a final session result')
    return record


def model_family(name):
    parts = set(re.split('[^a-z0-9]+',name.lower()))
    families = parts & {'sonnet','haiku','opus'}
    return families.pop() if len(families)==1 else None


def check_models(record,arm):
    models = record.get('modelUsage')
    families = {model_family(name) for name in models} if isinstance(models,dict) else set()
    valid = 'opus' in families if arm=='opus' else families=={'sonnet','haiku'}
    if not valid:
        raise ValueError('Session models do not match the arm')


def reference_models(record,row):
    if row['arm']!='opus':
        return
    baseline = (row.get('baseline') or '').strip()
    families = {model_family(model) for model in record['modelUsage']}
    if baseline.startswith('solo-opus@') and families!={'opus'}:
        raise ValueError('Unexpected helper in solo reference')
    if baseline.startswith('opus-team@') and (None in families or len(families)<2):
        raise ValueError('Team reference needs evidence of a recognized worker')


def session_metrics(record,row):
    check_models(record,row['arm'])
    proof.receipt(record,row['arm'])
    reference_models(record,row)
    if type(record['is_error'])!=bool or (record['is_error'] and int(row['accepted'])):
        raise ValueError('Invalid or accepted error result')
    if record['is_error'] and float(row['score'])!=0:
        raise ValueError('Failed sessions must score zero')
    if any(type(record[key]) not in (int,Decimal) for key in ('total_cost_usd','duration_ms')):
        raise ValueError('Expected numeric cost and duration')
    row['usd'] = Decimal(record['total_cost_usd'])
    row['seconds'] = Decimal(record['duration_ms'])/1000


def import_sessions(rows,root):
    seen = set()
    for row in rows:
        if 'usd' in row or 'seconds' in row:
            raise ValueError('Omit manual costs and durations in archive mode')
        record = result_file(root,row['result_file'])
        session = record['session_id']
        if not isinstance(session,str) or not session.strip() or session.strip() in seen:
            raise ValueError('Missing or repeated session ID')
        seen.add(session.strip())
        session_metrics(record,row)


def check_evidence(rows):
    revisions = {}
    for row in rows:
        if row.get('tests') not in ('pass','fail') or (int(row['accepted']) and row['tests']!='pass'):
            raise ValueError('Acceptance requires a passing hidden test result')
        revision = (row.get('revision') or '').strip()
        if not revision or revisions.setdefault(row['task'].strip(),revision)!=revision:
            raise ValueError('Freeze one starting revision per task')


def check_flags(rows):
    for row in rows:
        if row.get('critical') not in ('0','1'):
            raise ValueError('Mark critical regressions with 0 or 1 for every row')
        if row['critical']=='1' and (int(row['accepted']) or float(row['score'])):
            raise ValueError('Critical regressions must be rejected and score zero')


def evaluate(path,results=None):
    rows = compare.read_rows(path)
    if results:
        import_sessions(rows,Path(results))
    check_flags(rows)
    check_evidence(rows)
    critical = any(r['critical']=='1' for r in rows if r['arm']=='hybrid')
    report = screen(compare.pairs(rows),critical)
    report['arms'] = {arm:compare.performance(rows,arm) for arm in ('hybrid','opus')}
    # Only archived session files show which models really ran.
    report['models_verified'] = bool(results)
    release_checks(report,rows)
    report['status'] = verdict(report)
    return report


def release_checks(report,rows):
    rate = report['arms']['hybrid'].get('first_pass_rate')
    references = {(row.get('baseline') or '').strip() for row in rows}
    if len(references)>1:
        raise ValueError('Mixed reference configurations')
    baseline = references.pop()
    report['baseline_identified'] = any(baseline.startswith(prefix) and baseline[len(prefix):].strip()
                                        for prefix in ('opus-team@','solo-opus@'))
    report['team_reference'] = report['baseline_identified'] and baseline.startswith('opus-team@')
    report['retries_verified'] = rate is not None
    if rate is not None and rate<.9:
        report['failed_gates'].append('first_pass')
        report['passes_numeric_gates'] = False


def verdict(report):
    if not report['passes_numeric_gates']:
        return 'fail'
    fields = ('models_verified','retries_verified','team_reference')
    return 'pass' if all(report[key] for key in fields) else 'unverified'


def reference_keys(rows):
    tasks = {}
    for row in rows:
        task,trial = row['task'].strip(),row['trial'].strip()
        if row['arm']!='opus' or not task or not trial or trial in tasks.setdefault(task,set()):
            raise ValueError('Require unique Opus reference trials')
        tasks[task].add(trial)
        compare.metrics_row(row)
    if len(tasks)!=30 or any(len(ids)!=3 for ids in tasks.values()):
        raise ValueError('Expected thirty tasks with three trials each')


def preflight(path,results):
    rows = compare.read_rows(path)
    names = {r['baseline'].strip() for r in rows}
    if not results or len(names)!=1 or not next(iter(names)).removeprefix('opus-team@').strip():
        raise ValueError('Require one named Opus Team archive')
    if not next(iter(names)).startswith('opus-team@'):
        raise ValueError('Wrong baseline family')
    import_sessions(rows,Path(results))
    reference_keys(rows)
    check_evidence(rows)
    check_flags(rows)
    compare.first_pass_rate(rows)
    metrics = compare.performance(rows,'opus')
    return dict(status='reference ready',sessions=len(rows),baseline=names.pop(),reference=metrics)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path',type=Path)
    parser.add_argument('--results',type=Path,help='Folder of previously captured session JSON files')
    parser.add_argument('--reference-only',action='store_true',help='Check the 90 archived Opus Team trials')
    return parser.parse_args()


def main():
    args = arguments()
    try:
        if args.reference_only:
            print(json.dumps(preflight(args.path,args.results),allow_nan=False))
            return 0
        report = evaluate(args.path,args.results)
        print(json.dumps(report,allow_nan=False))
        return {'pass':0,'fail':1,'unverified':3}[report['status']]
    except (OSError,ValueError,TypeError,KeyError,DecimalException,OverflowError) as error:
        print(json.dumps(dict(status='invalid',reason='Check required fields and matched evidence',
                              error=type(error).__name__)))
        return 2


if __name__=='__main__':
    sys.exit(main())
