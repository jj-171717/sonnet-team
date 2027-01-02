"""Pin trusted test plans and collect per-stage evidence without recording logs."""
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import unittest


def unique_fields(items):
    result = {}
    for key,value in items:
        if key in result:
            raise ValueError('Duplicate test field: '+key)
        result[key] = value
    return result


def project_file(name):
    if not isinstance(name,str) or not name.strip():
        raise ValueError('Expected project file')
    path = Path(name)
    if path.is_absolute() or not path.resolve().is_relative_to(Path.cwd()) or not path.is_file():
        raise ValueError('Use an existing project-relative file')
    return path


def strings(items):
    return isinstance(items,list) and items and all(
        isinstance(item,str) and item.strip() and '\x00' not in item for item in items)


def command(spec):
    if strings(spec):
        return spec
    if isinstance(spec,dict) and set(spec)=={'unittest'} and strings(spec['unittest']):
        return [sys.executable,'-B',str(Path(__file__).resolve()),*spec['unittest']]
    raise ValueError('Use a nonempty argument array or a unittest list')


def steps(plan):
    required = {'focus','regression','protect'}
    if not isinstance(plan,dict) or set(plan)-{'extra','challenge'}!=required:
        raise ValueError('Expected focus, regression, protect and optional extra')
    extras = plan.get('extra',{})
    if not isinstance(extras,dict) or set(extras)&(required|{'challenge'}):
        raise ValueError('Invalid extra checks')
    if not all(re.fullmatch(r'[a-z][a-z0-9_-]{0,47}',key) for key in extras):
        raise ValueError('Use short lowercase test names')
    checks = [('focus',command(plan['focus'])),('regression',command(plan['regression']))]
    checks.extend((name,command(spec)) for name,spec in extras.items())
    if len({tuple(cmd) for _,cmd in checks})!=len(checks):
        raise ValueError('Specify distinct test commands')
    return strict_focus(plan['focus'],checks)


def strict_focus(spec,checks):
    if isinstance(spec,dict):
        checks[0][1].insert(3,'--strict')
    return checks


def challenge(plan,checks):
    import replay
    case=plan.get('challenge')
    if not isinstance(case,dict) or set(case)!={'designer','check','expected','command'}:
        raise ValueError('Pin an independent challenge before editing')
    if not strings([case['designer'],case['check']]) or not replay.scalar(case['expected']):
        raise ValueError('Specify designer, check and a scalar expected result')
    argv=case['command']
    if not strings(argv) or argv in [cmd for _,cmd in checks]:
        raise ValueError('Use a distinct challenge command')
    if not set(argv).intersection(plan['protect']):
        raise ValueError('List the challenge script under protect and in its command')
    checks.append(('challenge',case))
    return case['designer'].strip().casefold()


def load(name):
    raw = project_file(name).read_bytes()
    plan = json.loads(raw,object_pairs_hook=unique_fields)
    checks = steps(plan)
    if not strings(plan['protect']):
        raise ValueError('Pin at least one test source')
    designer=challenge(plan,checks)
    fingerprint = hashlib.sha256(raw)
    for source in plan['protect']:
        with project_file(source).open('rb') as handle:
            fingerprint.update(hashlib.file_digest(handle,'sha256').digest())
    pin = dict(designer=designer,file=name,digest=fingerprint.hexdigest(),stages=[key for key,_ in checks])
    return pin,checks


def resolve(pin):
    current,checks = load(pin['file'])
    if current!=pin:
        raise ValueError('Test plan or protected source changed. Restore it before testing.')
    return checks


def intact(pin):
    try:
        if pin:
            resolve(pin)
        return True
    except (OSError,ValueError):
        return False


def execute(steps,run,unchanged,seconds=300):
    deadline = time.monotonic()+seconds
    results = []
    failed = None
    for name,argv in steps:
        if failed:
            results.append(dict(name=name,status='skipped',duration_ms=0,exit_code=None))
            continue
        result = stage(name,argv,run,unchanged,deadline)
        results.append(result)
        if result['status']!='passed':
            failed = result
    return failed or results[-1],results


def challenge_result(case,unchanged,deadline):
    import replay
    import subprocess
    for _ in range(2):
        remaining=deadline-time.monotonic()
        if remaining<=0 or not unchanged():
            return None,'interrupted challenge'
        try:
            result=subprocess.run(case['command'],stdin=subprocess.DEVNULL,capture_output=True,
                                  timeout=min(30,remaining))
            row=json.loads(result.stdout,object_pairs_hook=unique_fields) if len(result.stdout)<=4096 else None
        except (ValueError,OSError,RecursionError,subprocess.TimeoutExpired):
            return None,'inconclusive challenge'
        if not isinstance(row,dict) or set(row)!={'check','actual'} or row['check']!=case['check']:
            return None,'invalid challenge output'
        if not replay.scalar(row['actual']) or result.returncode:
            return result.returncode,'inconclusive challenge'
        if replay.mismatch(dict(expected=case['expected'],actual=row['actual'])):
            return 1,'challenge mismatch'
    return 0,None


def stage(name,argv,run,unchanged,deadline):
    start = time.monotonic()
    remaining = deadline-start
    if name=='challenge':
        code,error=challenge_result(argv,unchanged,deadline)
    else:
        code,error = run(argv,remaining) if remaining>0 else (None,'timeout')
    clean = unchanged()
    status = 'passed' if code==0 and clean and not error else 'failed'
    return dict(name=name,status=status,exit_code=code,error=error,unchanged=clean,
                duration_ms=round(1000*(time.monotonic()-start)))


def run_units(names):
    strict = names[:1]==['--strict']
    names = names[strict:]
    sys.path.insert(0,str(Path.cwd()))
    loader = unittest.TestLoader()
    tests = loader.discover('.') if names==['discover'] else loader.loadTestsFromNames(names)
    result = unittest.TextTestRunner().run(tests)
    unproven = len(result.skipped)+len(result.expectedFailures)
    # A skipped focus test would hide that the bug was never reproduced.
    if result.testsRun<=unproven or (strict and unproven):
        raise SystemExit('Required tests did not execute')
    return result.wasSuccessful()


if __name__=='__main__':
    sys.exit(0 if run_units(sys.argv[1:]) else 1)
