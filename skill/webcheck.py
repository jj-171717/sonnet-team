"""Plan first-playable milestones and validate local, build-specific play evidence."""
import hashlib
import json
from pathlib import Path
import time
import suite
import principal
import proof


def clock(db,args):
    db.execute('CREATE TABLE IF NOT EXISTS game_clock(run PRIMARY KEY,started,minutes)')
    now=int(time.time())
    minutes=args.game_minutes
    if minutes is not None and not 1<=minutes<=1440:
        raise ValueError('Specify a game budget of 1 to 1440 minutes')
    db.execute('INSERT OR IGNORE INTO game_clock VALUES(?,?,?)',(args.run_id,now,minutes or 60))
    start,total=db.execute('SELECT started,minutes FROM game_clock WHERE run=?',(args.run_id,)).fetchone()
    if now<start or minutes is not None and minutes!=total:
        raise ValueError('Game clock changed')
    return dict(first_playable=start+total*18,review_by=start+total*33,
                freeze=start+total*45,deadline=start+total*60,now=now)


def enforce(db,args,result):
    if args.kind!='web-game':
        if args.visual and result['decision']=='verify':
            validate(args,result)
        return
    times=clock(db,args)
    result['game_clock_unix']=times
    if result['decision']=='dispatch':
        cutoff=('first_playable','freeze','review_by')[args.failures]
        if times['now']>=times[cutoff]:
            result.update(decision='budget-stop',waves=[],reserved=0,worker_tokens={},
                          next='Stop editing. Preserve the build and report missing checks.')
    if result['decision']=='verify' or (args.failures and result['decision']=='dispatch'):
        validate(args,result,times)


def validate(args,result,times=None):
    if not args.play_report or (times and times['now']>=times['deadline']):
        raise ValueError('Need a current play report before deadline')
    final=result['decision']=='verify'
    report=read_report(args.play_report,args.run_id,final,result['research']['new_entry'],
                       retry=not final and args.kind=='web-game')
    linked(args,report,final)
    if final:
        result['decision']='complete'


def read_report(path,run,final,expected=None,retry=False,metrics=None):
    report=json.loads(Path(path).read_text(),object_pairs_hook=suite.unique_fields)
    if not isinstance(report,dict) or report.get('run')!=run:
        raise ValueError('Wrong play report')
    entry=expected or report.get('entry')
    if not isinstance(entry,str) or entry!=report.get('entry'):
        raise ValueError('Wrong HTML entry')
    page=suite.project_file(entry)
    if page.suffix.lower() not in ('.html','.htm') or not page.stat().st_size:
        raise ValueError('Expected a nonempty HTML build')
    if hashlib.sha256(page.read_bytes()).hexdigest()!=report.get('sha256'):
        raise ValueError('Build changed after playtest')
    sizes=evidence(report,final or (retry and report.get('decision')=='approve'))
    if metrics is not None and sizes:
        import rendercheck
        metrics.update(rendercheck.summarize(report,sizes))
    return report


def fingerprint(report):
    frames=[]
    if report['decision']=='approve':
        frames=[hashlib.sha256(principal.capture(report['frames'][key])).hexdigest() for key in ('desktop','phone')]
    return hashlib.sha256(json.dumps([report,frames],sort_keys=True).encode()).hexdigest()


def attach(args,state):
    run=state.get('web_run') or state['visual_run']
    if not args.play_report or any(h['reviewer'].strip().casefold()==args.reviewer.strip().casefold()
                                   for h in state['history']):
        raise ValueError('Require a play report and fresh reviewer')
    args.metrics={} if state.get('web_run') else None
    row=read_report(args.play_report,run,args.verdict=='approve',metrics=args.metrics)
    if row['writer']!=args.session or row['reviewer']!=args.reviewer:
        raise ValueError('Play and independent review sessions differ')
    if state.get('activation'):
        import host
        host.confirm(args,state,row)
    args.play_hash=fingerprint(row)


def linked(args,report,final):
    import loop
    key=hashlib.sha256(report['writer'].encode()).hexdigest()
    with loop.connect() as db:
        state=loop.read(db,key)
        if final and not proof.released(db,state,report['writer']):
            raise ValueError('Require loop.py release for this review')
    field='web_run' if args.kind=='web-game' else 'visual_run'
    if not state or state.get(field)!=args.run_id or not state['history'] or 'pending' in state:
        raise ValueError('Require a checked web loop for this run')
    last=state['history'][-1]
    if last.get('play_hash')!=fingerprint(report) or last['revision']!=loop.git('rev-parse','HEAD'):
        raise ValueError('Play evidence differs from the checked candidate')
    if final:
        if not loop.verify(state)['verified']:
            raise ValueError('Missing independent approval or tests')
        if state.get('activation'):
            import host
            import preflight
            if preflight.check()['commit']!=state['activation']:
                raise ValueError('Skill changed before completion')
            host.write(host.folder(report['writer'])/'complete.json',dict(run_id=state['run_id']))
    elif report['decision']=='approve' and last.get('tests_passed') is not False:
        raise ValueError('Retry requires a failed test or reviewer repair')
    elif state['status']!='continue' or len(state['history'])!=args.failures or loop.git('status','--porcelain'):
        raise ValueError('Repair attempt does not match the live loop')


def evidence(report,final):
    identities=[report.get(k) for k in ('writer','runner','reviewer')]
    if any(not isinstance(i,str) or not i.strip() for i in identities):
        raise ValueError('Need three worker session IDs')
    if len({i.strip().casefold() for i in identities})!=3:
        raise ValueError('Need separate writer, runner and approving reviewer')
    if not final:
        issues=report.get('issues')
        if report.get('decision')!='repair' or not isinstance(issues,str) or not issues.strip():
            raise ValueError('Require a consolidated reviewer repair request')
        return
    passing_checks(report)
    return principal.visual(report)


def passing_checks(report):
    if report.get('decision')!='approve':
        raise ValueError('Final reviewer approval required')
    checks=report.get('checks')
    required=('primary_input','hard_case','restart','desktop','touch')
    if not isinstance(checks,dict) or any(not observed(checks.get(k)) for k in required):
        raise ValueError('Provide passing observations for all five play checks')


def observed(item):
    return (isinstance(item,dict) and item.get('passed') is True
            and isinstance(item.get('evidence'),str) and bool(item['evidence'].strip()))
