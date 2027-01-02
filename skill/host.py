"""Private, session-scoped receipts from Claude Code hooks. No model or network calls."""
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile
import time

import guard
import meter
import preflight
import proof
import roster
import suite

COUNTERS=('input_tokens','output_tokens','cache_read_input_tokens','cache_creation_input_tokens')


def folder(sid):
    base=Path(guard.git('rev-parse','--git-dir')).resolve()
    target=base/'sonnet-runs'/meter.key(sid)
    if target.resolve()!=target:
        raise ValueError('Unsafe evidence folder')
    return target


def read(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError('Missing host evidence '+path.name)
    return json.loads(path.read_text(encoding='utf8'),object_pairs_hook=suite.unique_fields)


def write(path,data):
    if path.is_symlink():
        raise ValueError('Unsafe evidence file')
    with tempfile.NamedTemporaryFile(dir=path.parent,mode='w',delete=False) as handle:
        json.dump(data,handle,allow_nan=False)
    os.replace(handle.name,path)


class PendingTranscript(ValueError):
    """Claude can dispatch a hook before writing the assistant event."""


def messages(path):
    # Streaming events can repeat the same model response. Count its final usage once.
    seen={}
    with Path(path).expanduser().open(encoding='utf8') as stream:
        for line in stream:
            row=json.loads(line)
            if row.get('type')!='assistant' or row.get('isApiErrorMessage'):
                continue
            msg=row.get('message',{})
            if msg.get('model') in (None,'<synthetic>'):
                continue
            seen[msg['id']]=(msg['model'],msg.get('usage',{}))
    if not seen:
        raise PendingTranscript('No model evidence in the host transcript')
    return list(seen.values())


def recorded_calls(path):
    for delay in (0.05,0.1,0.2,0.3,0.4):
        try:
            return messages(path)
        except (FileNotFoundError,PendingTranscript,json.JSONDecodeError):
            time.sleep(delay)
    return messages(path)


def usage(path,worker=False):
    calls=recorded_calls(path)
    models=sorted({model for model,_ in calls})
    if worker and models!=[roster.WORKER_MODEL]:
        raise ValueError('Unexpected worker model')
    if not worker and any(not re.search(r'(^|[./-])sonnet([.-]|$)',m.lower()) for m in models):
        raise ValueError('Use a fresh Sonnet-only session')
    tokens={}
    for key in COUNTERS:
        values=[data.get(key) for _,data in calls]
        tokens[key]=sum(values) if all(type(n)==int and n>=0 for n in values) else None
    samples=[sum(data[k] for k in (COUNTERS[0],*COUNTERS[2:])) for _,data in calls
             if all(type(data.get(k))==int for k in (COUNTERS[0],*COUNTERS[2:]))]
    return dict(models=models,calls=len(calls),tokens=tokens,peak_context=max(samples,default=None))


def begin(event,root,identity):
    if event['hook_event_name']!='PreToolUse' or event.get('agent_id') or not identity['commit']:
        raise ValueError('Require the project skill in a clean Sonnet session')
    lead=usage(event['transcript_path'])
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    if (root/'active.json').exists():
        active(root,identity)
        return
    write(root/'active.json',dict(commit=identity['commit'],started=time.time(),lead=lead))


def active(root,identity):
    marker=read(root/'active.json')
    if not identity['commit'] or marker['commit']!=identity['commit'] or not 0<=time.time()-marker['started']<86400:
        raise ValueError('Restart Claude Code with the verified project skill')
    return marker


def worker_path(root,agent):
    if not isinstance(agent,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',agent):
        raise ValueError('Invalid host agent ID')
    return root/('worker-'+agent+'.json')


def review_text(event):
    text=event.get('last_assistant_message','')
    try:
        return json.loads(text,object_pairs_hook=suite.unique_fields)
    except ValueError:
        pass
    with Path(event['agent_transcript_path']).expanduser().open(encoding='utf8') as stream:
        for line in stream:
            msg=json.loads(line).get('message',{})
            for part in msg.get('content',[]):
                if isinstance(part,dict) and part.get('name')=='SubagentHandback':
                    text=part.get('input',{}).get('message','')
    return json.loads(text,object_pairs_hook=suite.unique_fields)


def reviewed_images(path):
    requests={}
    seen=set()
    with Path(path).expanduser().open(encoding='utf8') as stream:
        for line in stream:
            msg=json.loads(line).get('message',{})
            for part in msg.get('content',[]):
                if isinstance(part,dict):
                    image_event(part,requests,seen)
    return sorted(seen)


def image_event(part,requests,seen):
    if part.get('type')=='tool_use' and part.get('name')=='Read':
        requests[part['id']]=part['input'].get('file_path')
    path=requests.get(part.get('tool_use_id'))
    if part.get('type')=='tool_result' and path and not part.get('is_error'):
        content=part.get('content',[])
        if isinstance(content,list) and any(isinstance(c,dict) and c.get('type')=='image' for c in content):
            file=Path(path).resolve()
            if file.is_file() and file.stat().st_size<=16000000:
                seen.add(image_id(file))


def image_id(path):
    return meter.key(str(path.resolve())+' '+hashlib.sha256(path.read_bytes()).hexdigest())


def review(event,root,worker):
    tokens=worker['usage']['tokens']['output_tokens']
    result=review_text(event)
    if not isinstance(result,dict) or not tokens or result.get('task')!=event['session_id']:
        raise ValueError('Missing structured review or usage')
    record=dict(type='result',session_id=worker['id'],is_error=False,result=result,
                modelUsage={roster.WORKER_MODEL:dict(outputTokens=tokens)},origin='SubagentStop')
    path=root/('review-'+worker['id']+'.json')
    worker['images']=reviewed_images(event['agent_transcript_path'])
    write(path,record)
    worker['review_hash']=hashlib.sha256(path.read_bytes()).hexdigest()


def worker(event,root):
    role=event['agent_type']
    if event['hook_event_name']!='SubagentStop' or role not in {roster.PREFIX+r for r in roster.JOBS}:
        raise ValueError('Unregistered worker')
    path=worker_path(root,event['agent_id'])
    row=dict(id=event['agent_id'],role=role,ended=time.time(),usage=usage(event['agent_transcript_path'],True),
             requested_effort=roster.profile(role.removeprefix('st-'))['effort'],applied_effort=None)
    if role in ('st-runner','st-critical','st-review'):
        row['revision']=guard.git('rev-parse','HEAD')
    if role in ('st-critical','st-review'):
        review(event,root,row)
    write(path,row)


def receipt(root,agent,role):
    row=read(worker_path(root,agent))
    if row['role']!=role or row['id']!=agent or row['usage']['models']!=[roster.WORKER_MODEL]:
        raise ValueError('Missing matching '+role+' worker')
    return row


def arm(args,state):
    root=folder(args.session)
    identity=preflight.check()
    marker=active(root,identity)
    probe=read(root/'browser.json')
    if set(probe['probe'])!={'desktop','phone'}:
        raise ValueError('Missing browser views')
    if probe['commit']!=identity['commit'] or not marker['started']<=probe['time']<=time.time():
        raise ValueError('Repeat browser preflight')
    scout=receipt(root,state['suite']['designer'],'st-scout')
    if not probe['time']<=scout['ended']<=time.time():
        raise ValueError('Scout must run after the browser check')
    if not args.features or len(set(args.features))!=len(args.features) or any(not f.strip() for f in args.features):
        raise ValueError('Pin each promised feature once with --feature NAME')
    if state.get('web_run'):
        import research
        db=Path(guard.git('rev-parse','--git-common-dir'))
        if not research.lookup(db,state['web_run'],'web-game',False):
            raise ValueError('Record the scout handoff before starting the game loop')
    state.update(activation=identity['commit'],features=args.features,armed=time.time())


def features(state,row,approved):
    if not approved:
        return {}
    checks=row.get('features')
    if not isinstance(checks,dict) or set(checks)!=set(state['features']):
        raise ValueError('Every promised feature needs evidence')
    if not all(isinstance(value,str) and value.strip().casefold() not in ('','unknown','unverified','not run')
               for value in checks.values()) or row.get('open_findings')!=[]:
        raise ValueError('Address open findings or submit repair')
    return checks


def confirm(args,state,row):
    root=folder(args.session)
    if preflight.check()['commit']!=state['activation']:
        raise ValueError('Skill changed after start')
    runner=receipt(root,row['runner'],'st-runner')
    critic=receipt(root,row['reviewer'],'st-critical')
    if not state['armed']<=runner['ended']<=critic['ended']<=time.time():
        raise ValueError('Require runner then independent review for this candidate')
    if any(w['revision']!=guard.git('rev-parse','HEAD') for w in (runner,critic)) or critic['review_hash']!=args.digest:
        raise ValueError('Use current runner and original host review')
    args.features=features(state,row,args.verdict=='approve')
    args.issues=row.get('issues')
    if args.verdict=='approve':
        for name in ('desktop','phone'):
            if image_id(Path(row['frames'][name])) not in critic['images']:
                raise ValueError('Critic must open both current captures')


def reported(run):
    path=Path(guard.git('rev-parse','--git-common-dir'))/'sonnet-metrics.db'
    if run and path.is_file():
        with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as db:
            totals=meter.totals(db,run)
            if totals['sessions']:
                return totals
    return None


def summary(state,sid):
    import loop
    history=state.get('history',[])
    final=history[-1] if history else {}
    run=state.get('web_run') or state.get('visual_run')
    with loop.connect() as db:
        released=proof.released(db,state,sid) and loop.verify(state)['verified']
    return dict(loop=state.get('status','not started'),release_bound=released,
                attempts=len(history),failures=[loop.failed_stage(h) or h.get('decision') for h in history if not h['passed']],
                tests=final.get('tests',[]),performance=final.get('performance'),features=final.get('features'),
                reviewer_issues=[h['issues'] for h in history if h.get('issues')],
                measured_receipts=reported(run),billed_usd=None)


def finish(event,root,identity):
    import loop
    sid=event['session_id']
    with loop.connect() as db:
        state=loop.read(db,guard.digest(sid)) or {}
    lead=usage(event['transcript_path'])
    rows=[read(p) for p in sorted(root.glob('worker-*.json'))]
    report=summary(state,sid)
    report['browser_complete']=bool(report['release_bound'] and (root/'complete.json').exists()
                                    and read(root/'complete.json').get('run_id')==state.get('run_id'))
    report.update(version=roster.VERSION,commit=identity['commit'],lead=lead,workers=rows,
                  elapsed_seconds=round(time.time()-active(root,identity)['started'],2))
    write(root/'report.json',report)


def main(action,event):
    root=folder(event['session_id'])
    # Project hooks also see workers outside a Sonnet Team invocation.
    if action=='worker' and not (root/'active.json').exists():
        return
    identity=preflight.check()
    if action=='begin':
        return begin(event,root,identity)
    active(root,identity)
    if action=='worker':
        if event.get('agent_type') in ('st-review','st-critical') and not (root/'browser.json').exists():
            return
        return worker(event,root)
    if action=='finish':
        return finish(event,root,identity)
    raise ValueError('Unknown hook')


if __name__=='__main__':
    try:
        main(sys.argv[1],json.load(sys.stdin))
    except (OSError,ValueError,TypeError,KeyError,AttributeError,sqlite3.Error,subprocess.SubprocessError) as error:
        print('Sonnet Team host evidence unavailable. Check the project root and hook records.',type(error).__name__,file=sys.stderr)
        raise SystemExit(2 if sys.argv[1]=='begin' else 1)
