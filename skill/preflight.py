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


WORKER_COMMAND='python3 -B "${CLAUDE_PROJECT_DIR}/.claude/skills/sonnet-team/host.py" worker'
WORKER_HOOK=dict(matcher='^st-',hooks=[dict(type='command',command=WORKER_COMMAND,timeout=20)])


def receipt_groups(settings):
    if not isinstance(settings,dict) or settings.get('disableAllHooks',False):
        raise ValueError('Require a project settings object with hooks enabled')
    hooks=settings.setdefault('hooks',{})
    if not isinstance(hooks,dict) or not isinstance(hooks.setdefault('SubagentStop',[]),list):
        raise ValueError('Invalid project hooks or SubagentStop list')
    return hooks['SubagentStop']


def has_receipt_hook(groups):
    matches=[]
    for group in groups:
        if not isinstance(group,dict) or not isinstance(group.get('hooks'),list):
            raise ValueError('Invalid SubagentStop group')
        for action in group['hooks']:
            if not isinstance(action,dict):
                raise ValueError('Invalid SubagentStop action')
            if 'sonnet-team/host.py' in str(action.get('command','')):
                matches.append(group)
    if matches and matches!=[WORKER_HOOK]:
        raise ValueError('Conflicting Sonnet Team worker hook in project settings')
    return bool(matches)


def settings_update(path):
    if path.is_symlink():
        raise ValueError('Redirected project settings')
    text=path.read_text(encoding='utf8') if path.exists() else '{}'
    settings=json.loads(text,object_pairs_hook=suite.unique_fields)
    groups=receipt_groups(settings)
    if not has_receipt_hook(groups):
        groups.append(WORKER_HOOK)
        return json.dumps(settings,indent=2,ensure_ascii=False,allow_nan=False)+'\n'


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
    if settings_update(root/'settings.json'):
        raise ValueError('Missing project SubagentStop hook. Run the installer and restart.')
    roster.check_workers([list(roster.JOBS)])
    return dict(version=roster.VERSION,commit=record['commit'],profiles=len(roster.JOBS),
                files='matched',worker_hook='configured',host='pending')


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
