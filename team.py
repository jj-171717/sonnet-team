"""Plan worker waves and keep a local, append-only evidence log."""
import sys
sys.dont_write_bytecode = True
import research
import roster
import routing
import spending
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

MODES = {'eco': (2, 14000), 'balanced': (4, 36000), 'performance': (8, 90000)}
CHANGE = ['tests','runner','builder','runner','review']
GAME_BUILD = ['engineer','runner','review']
RESEARCHED = ('bug','feature','complex','game','web-game','audit')
ROUTES = {
    'trivial': [],
    'lookup': ['scout'],
    'bug': CHANGE,
    'feature': CHANGE,
    'web-game': ['runner',*GAME_BUILD],
    'complex': ['debug','tests','runner','builder','runner','critical'],
    'game': ['gameplay ux art mobile','tests','runner','unity','runner','review'],
    'audit': ['scope inventory coverage logs compat performance edge architecture',
              'gameplay ux art mobile economy retention monetization','critic critical'],
}

def plan(kind, mode, failures, remaining=None, researched=False):
    width, default = MODES[mode]
    budget = default if remaining is None else min(default, remaining)
    if failures >= 2 or not ROUTES[kind]:
        return []
    cost = research_cost(kind,failures,researched)
    stages = split_stages(kind,mode,failures,budget-cost)
    if cost:
        stages = ['scout', *stages]
    return pack(stages,width,budget)

def research_cost(kind,failures,researched):
    # Each new change task is researched once. Replans reuse those findings.
    return 2000 if kind in RESEARCHED and not failures and not researched else 0

def split_stages(kind, mode, failures, budget):
    if failures:
        return GAME_BUILD if kind=='web-game' else ['debug']
    stages = ROUTES[kind]
    if kind == 'complex' and mode != 'eco' and budget>=18000:
        stages = ['debug edge','planner','tests','runner','engineer','runner','critical auditor']
    if kind == 'audit' and (mode == 'eco' or budget<34000):
        stages = ['scope coverage','gameplay mobile','critic critical']
    if kind=='game' and budget<18000:
        stages = ['gameplay', *ROUTES['game'][1:]]
    return stages

def pack(stages,width,budget):
    waves = []
    for stage in stages:
        roles = stage.split()
        if len(roles)*2000 > budget:
            return []
        budget -= len(roles)*2000
        waves.extend(roles[i:i+width] for i in range(0,len(roles),width))
    return waves

def accept(record):
    return bool(record.get('proof','').strip() and record.get('author','').strip()
                and record.get('reviewer','').strip()
                and record['author'].strip().lower() != record['reviewer'].strip().lower()
                and record.get('tests') == record.get('review') == 'pass')

def record(args):
    event = json.loads(args.event)
    if not event.get('task') or not event.get('kind'):
        raise SystemExit('Missing task or kind')
    if event['kind'] in ('accepted','verified-rule') and not accept(event):
        raise SystemExit('Need passing tests, independent review and proof')
    event['time'] = datetime.now(timezone.utc).isoformat()
    folder = Path('.sonnet-team')
    if folder.is_symlink() or (folder/'events.jsonl').is_symlink():
        raise SystemExit('Unsafe log path')
    folder.mkdir(exist_ok=True)
    with (folder/'events.jsonl').open('a',encoding='utf8') as log:
        print(json.dumps(event),file=log)

def adaptive(kind,mode,failures,remaining,risk,verified,researched=False):
    if verified or failures>=2:
        return [],'complete' if verified else 'replan'
    if risk=='low' and kind in ('lookup','trivial') and not failures:
        return [],'direct'
    if risk=='high' and kind in ('bug','feature'):
        kind='complex'
    if risk=='low' and kind=='audit':
        mode='eco'
    return budgeted(kind,mode,failures,remaining,risk,researched)

def budgeted(kind,mode,failures,remaining,risk,researched):
    if risk=='high' and kind=='complex' and not failures and mode!='eco':
        needed = 18000+research_cost(kind,failures,researched)
        if remaining is not None and remaining<needed:
            return [],'budget-stop'
    waves = plan(kind,mode,failures,remaining,researched)
    if not waves and kind!='trivial':
        return [],'budget-stop'
    return waves,'dispatch' if waves else 'direct'

def candidate(args,remaining):
    result = task_plan(args,remaining)
    roster.check_workers(result['waves'])
    return result


def task_plan(args,remaining):
    note = research.status(args)
    if not note:
        return research.request(args,remaining)
    entry = note.get('new_entry')
    result = implement(args,remaining,entry)
    if args.kind=='web-game' and result['decision']=='dispatch':
        result.update(creative_owner=roster.TEAM,code_owner=roster.profile('engineer')['agent'],
                      before_review=['build','play','inspect','refine','retest'])
    if args.kind=='lookup' and not args.failures and not args.verified:
        result.update(waves=[],decision='direct',reserved=0)
    return dict(result,division='delivery',research=dict(new_entry=entry,agent=note['agent'],check=note['check'],
                finding=note['finding'],approach=note['approach'],sources=list(note['sources'])))


def scout_covers_baseline(args,entry):
    if not entry or args.verified or args.failures>=2:
        return False
    if args.failures:
        research.entry_path(entry)
        return False
    research.fresh_entry(args.kind,entry)
    return args.risk!='high'


def game_build(mode,remaining):
    width,cap = MODES[mode]
    budget = cap if remaining is None else min(cap,remaining)
    waves = pack(GAME_BUILD,width,budget)
    return waves,'dispatch' if waves else 'budget-stop'


def delivery(args,remaining,entry):
    if scout_covers_baseline(args,entry):
        return game_build(args.mode,remaining)
    shared = research.shared_job(args)
    if not shared or args.failures or args.verified:
        return adaptive(args.kind,args.mode,args.failures,remaining,args.risk,args.verified,researched=True)
    # The scout already did one discovery job. Preserve every test and review.
    waves = plan(args.kind,'eco',0,researched=True)
    pending = [[name for name in wave if name!=shared] for wave in waves]
    pending = [wave for wave in pending if wave]
    if remaining is not None and sum(map(len,pending))*2000>remaining:
        return [],'budget-stop'
    return pending,'dispatch'


def implement(args,remaining,entry):
    waves,decision = delivery(args,remaining,entry)
    # The web-game engineer does not share the complex-task quality or cost history.
    is_complex = args.kind!='web-game' and (['engineer'] in waves or ['critical'] in waves and ['builder'] in waves)
    stats = routing.history() if is_complex else None
    if stats:
        waves = routing.select(waves,args.risk,args.mode,stats)
    if stats and not waves:
        decision='budget-stop'
    label = ('full' if ['engineer'] in waves else 'compact') if stats and waves else 'other'
    high = args.failures or args.risk=='high' or args.kind in ('audit','complex','game')
    return dict(waves=waves,reserved=sum(map(len,waves))*2000,decision=decision,
                route=label,route_evidence=stats,lead_effort='high' if high else 'medium')


def show(args):
    result = spending.plan(args,MODES[args.mode][1],candidate)
    result.update(version=roster.VERSION,team=roster.TEAM,lead_model=roster.TEAM,
                  worker_calls=roster.counts(result['waves']))
    if args.details:
        result['jobs'] = [[roster.profile(name) for name in wave] for wave in result['waves']]
    print(json.dumps(result))


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(required=True)
    configure_route(commands)
    log = commands.add_parser("record")
    log.add_argument("event")
    log.set_defaults(run=record)
    args = parser.parse_args()
    args.run(args)

def configure_route(commands):
    route = commands.add_parser('plan')
    route.add_argument('kind',choices=ROUTES)
    route.add_argument('--mode',choices=MODES,default='balanced')
    route.add_argument('--failures',type=int,choices=[0,1,2],default=0)
    route.add_argument('--remaining',type=int)
    route.add_argument("--risk",choices=["low","normal","high"],default="normal")
    route.add_argument("--verified",action="store_true")
    route.add_argument('--details',action='store_true',help='Include native worker briefs for each wave')
    route.add_argument('--current',action='store_true',help='Require a current external source')
    route.add_argument('--researched',action='store_true',help='Resume research, still require its note')
    route.add_argument('--refresh',action='store_true',help='Replace an invalidated handoff with one new scout')
    spending.configure(route)
    route.set_defaults(run=show)

if __name__ == '__main__':
    main()
