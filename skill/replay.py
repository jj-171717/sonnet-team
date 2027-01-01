"""Run a trusted, repeatable assertion twice against one clean Git revision."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import suite


def clean(root,revision):
    def git(*args):
        return subprocess.check_output(['git',*args],cwd=root,text=True).strip()
    if git('rev-parse','HEAD')!=revision or git('status','--porcelain'):
        raise ValueError('Require a clean checkout at the named full revision')


def scalar(value):
    return (type(value) in (bool,int) or (type(value)==float and math.isfinite(value))
            or (type(value)==str and 0<len(value)<=200))


def observation(output,check):
    row=json.loads(output.stdout,object_pairs_hook=suite.unique_fields)
    if type(row)!=dict or set(row)!={'check','expected','actual'} or row['check']!=check:
        return None
    expected,actual=row['expected'],row['actual']
    if not scalar(expected) or not scalar(actual):
        return None
    differs=mismatch(row)
    if output.returncode!=int(differs):
        return None
    return json.dumps(row,sort_keys=True)


def attempt(root,command,check):
    try:
        result=subprocess.run(command,cwd=root,capture_output=True,timeout=30,stdin=subprocess.DEVNULL)
        if len(result.stdout)<=4096:
            return observation(result,check)
    except (OSError,ValueError,subprocess.TimeoutExpired,RecursionError):
        return None


def evaluate(root,revision,check,command):
    if not command or not check.strip():
        raise ValueError('Provide a check ID and a trusted local command')
    clean(root,revision)
    first=attempt(root,command,check)
    clean(root,revision)
    result=dict(revision=revision,check=check,status='inconclusive')
    if first and first==attempt(root,command,check):
        result.update(json.loads(first))
        result['status']='reproduced' if mismatch(result) else 'not reproduced'
    clean(root,revision)
    return result


def mismatch(row):
    return type(row['expected'])!=type(row['actual']) or row['expected']!=row['actual']


def controlled(root,args,command):
    control,revision=args.control
    if Path(control).resolve()==root.resolve() or revision==args.revision:
        raise ValueError('Use a distinct known-good checkout and revision')
    baseline=evaluate(Path(control),revision,args.check,command)
    if baseline['status']!='not reproduced':
        raise ValueError('Known-good control failed or could not be verified')
    result=evaluate(root,args.revision,args.check,command)
    if result['status']!='inconclusive' and json.dumps(result['expected'])!=json.dumps(baseline['expected']):
        raise ValueError('Expected value differs between builds')
    return dict(result,control=revision)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--control',nargs=2,required=True,metavar=('ROOT','REVISION'))
    parser.add_argument('revision')
    parser.add_argument('check')
    parser.add_argument('command',nargs=argparse.REMAINDER)
    args=parser.parse_args()
    command=args.command[1:] if args.command[:1]==['--'] else args.command
    try:
        result=controlled(Path.cwd(),args,command)
    except (ValueError,OSError,subprocess.SubprocessError) as error:
        parser.error(str(error))
    print(json.dumps(result))
    return {'reproduced':1,'not reproduced':0,'inconclusive':2}[result['status']]


if __name__=='__main__':
    sys.exit(main())
