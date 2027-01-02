"""Check the project installation, then require a live Sonnet hook receipt."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import roster
import suite

HERE=Path(__file__).resolve().parent


def deployed():
    return HERE.name=='sonnet-team' and HERE.parent.name=='skills'


def validate_files(record,root):
    expected={'agents/'+name for name in roster.definitions()}
    expected.update('skills/sonnet-team/'+name for name in ('SKILL.md',*roster.RUNTIME))
    if not isinstance(record,dict) or not isinstance(record.get('files'),dict):
        raise ValueError('Missing installation data')
    if record.get('version')!=roster.VERSION or set(record['files'])!=expected:
        raise ValueError('Incomplete install manifest or version mismatch')
    for name in sorted(expected):
        path=root/name
        if not path.is_file() or path.resolve()!=path:
            raise ValueError('Missing or redirected '+name)
        actual=hashlib.sha256(path.read_text(encoding='utf8').encode()).hexdigest()
        if record['files'][name]!=actual:
            raise ValueError('Changed '+name)


def check():
    root=Path.cwd()/'.claude'
    if root/'skills/sonnet-team'!=HERE or (HERE/'install.json').is_symlink():
        raise ValueError('Use the installed project skill at the Git root')
    top=subprocess.check_output(['git','rev-parse','--show-toplevel'],text=True).strip()
    if Path(top).resolve()!=Path.cwd():
        raise ValueError('Run from the Git root')
    record=json.loads((HERE/'install.json').read_text(),object_pairs_hook=suite.unique_fields)
    validate_files(record,root)
    roster.check_workers([list(roster.JOBS)])
    return dict(version=roster.VERSION,commit=record['commit'],profiles=len(roster.JOBS),
                files='matched',host='pending')


def browser():
    probe=subprocess.run([sys.executable,'-B',HERE/'browser_probe.py'],capture_output=True,timeout=45)
    if probe.returncode:
        raise ValueError('Browser unavailable. Check Python Playwright, its Chromium binary and Pillow.')
    return json.loads(probe.stdout)


def ready(sid,web):
    import host
    result=check()
    folder=host.folder(sid)
    session=host.active(folder,result)
    peak=session['lead']['peak_context']
    result['lead_context_tokens']=peak
    if peak and peak>80000:
        result['context_warning']='Large starting context. Keep briefs short and avoid unrelated plugins.'
    if web:
        result['probe']=browser()
        host.write(folder/'browser.json',dict(commit=result['commit'],probe=result['probe'],time=time.time()))
    result.update(host='sonnet observed',workers='awaiting real calls',evidence=str(folder))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='action',required=True)
    commands.add_parser('check').add_argument('--web',action='store_true')
    session=commands.add_parser('ready')
    session.add_argument('sid')
    session.add_argument('--web',action='store_true')
    args=parser.parse_args()
    try:
        result=check() if args.action=='check' else ready(args.sid,args.web)
        if not result['commit']:
            raise ValueError('Install from a clean Git clone to establish the revision')
        if args.action=='check' and args.web:
            result['probe']=browser()
        print(json.dumps(result))
    except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError) as error:
        parser.error('BLOCKED. '+str(error))


if __name__=='__main__':
    main()
