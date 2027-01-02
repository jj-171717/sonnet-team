"""Plan Sonnet and Haiku work after one research pass."""
import sys
sys.dont_write_bytecode = True
import research
import assignments
import principal
import allowance
import roster
import routing
import spending
import argparse
import json

MODES = {'eco': (2, 14000), 'balanced': (4, 36000), 'performance': (8, 90000)}
CHANGE = ['tests','runner','builder','runner','review']
GAME_BUILD = ['engineer','runner','review']
RESEARCHED = ('docs','bug','feature','complex','game','web-game','audit')
ROUTES = {
    'trivial': [],
    'lookup': ['scout'],
    'bug': CHANGE,
    'feature': CHANGE,
    'docs': ['docs','runner','review'],
    'web-game': ['runner',*GAME_BUILD],
    'complex': ['debug','tests','runner','builder','runner','critical'],
    'game': ['gameplay ux art mobile','tests','runner','unity','runner','review'],
    'audit': ['scope inventory coverage logs compat performance edge architecture',
              'gameplay ux art mobile economy retention monetization','critic critical'],
}

def plan(kind, mode, failures, remaining=None, researched=False,risk='normal'):
    width, default = MODES[mode]
    budget = default if remaining is None else min(default, remaining)
    if failures >= 2 or not ROUTES[kind]:
        return []
    cost = research_cost(kind,failures,researched)
    stages = split_stages(kind,mode,failures,budget-cost,risk)
    if not stages:
        return []
    if cost:
        stages = ['scout', *stages]
    return pack(stages,width,budget)

def research_cost(kind,failures,researched):
    # Each new change task is researched once. Replans reuse those findings.
    return 2000 if kind in RESEARCHED and not failures and not researched else 0

def split_stages(kind,mode,failures,budget,risk):
    if failures:
        return assignments.repair(kind,risk,mode)
    if kind=='audit':
        return assignments.audit_roles(mode,risk,budget)
    if kind=='complex' and (risk=='high' or mode=='performance'):
        return ['debug edge','planner','tests','runner','engineer','runner','critical auditor']
    if kind=='complex' and mode=='balanced' and budget>=14000:
        return ['debug','planner','tests','runner','engineer','runner','critical']
    if kind=='game' and mode!='performance' and risk!='high':
        checks = 'gameplay mobile' if budget>=14000 and mode!='eco' else 'gameplay'
        return [checks,*ROUTES['game'][1:]]
    return ROUTES[kind]


def pack(stages,width,budget):
    waves = []
    for stage in stages:
        roles = stage.split()
        if len(roles)*2000 > budget:
            return []
        budget -= len(roles)*2000
        waves.extend(roles[i:i+width] for i in range(0,len(roles),width))
    return waves

def adaptive(kind,mode,failures,remaining,risk,researched=False):
    if failures>=2:
        return [],'replan'
    if risk=='low' and kind in ('lookup','trivial') and not failures:
        return [],'direct'
    if risk=='high' and kind in ('bug','feature'):
        kind='complex'
    if risk=='low' and kind=='audit':
        mode='eco'
    return budgeted(kind,mode,failures,remaining,risk,researched)

def budgeted(kind,mode,failures,remaining,risk,researched):
    if risk=='high' and kind=='complex' and not failures:
        needed = 18000+research_cost(kind,failures,researched)
        if remaining is not None and remaining<needed:
            return [],'budget-stop'
    waves = plan(kind,mode,failures,remaining,researched,risk)
    if not waves and kind!='trivial':
        return [],'budget-stop'
    return waves,'dispatch' if waves else 'direct'

def candidate(args,remaining):
    import preflight
    if preflight.deployed():
        preflight.check()
    assignments.validate(args)
    result = task_plan(args,remaining)
    principal.apply(args,result)
    if result['waves']:
        estimates = getattr(args,'estimates',{})
        width=MODES[args.mode][0]
        assignments.adapt(result,min(width,args.max_parallel or width),estimates)
        cost = allowance.total(result['waves'],estimates)+result.get('lead_reserve',0)
        if remaining is not None and cost>remaining:
            return spending.stopped('worker estimates exceed remaining allowance')
        result.update(reserved=cost,worker_tokens={role:estimates.get(role,2000)
                      for wave in result['waves'] for role in wave})
    roster.check_workers(result['waves'])
    return result


def completion(args):
    # Finalization must never dispatch another worker or reuse a scout's old prose.
    if args.kind!='web-game' and not args.visual:
        return dict(decision='verify',waves=[],reserved=0,route='other',route_evidence=None,
                    next='Use loop.py verify and loop.py release for the pinned revision.')
    from guard import git
    from pathlib import Path
    if git('rev-parse','--show-prefix'):
        raise ValueError('Verify at the Git root')
    note=research.load_note(Path(git('rev-parse','--git-common-dir')),args.run_id,args.kind)
    if not note:
        raise ValueError('Missing research for this run')
    return dict(decision='verify',waves=[],reserved=0,route='other',route_evidence=None,
                division='delivery',research=dict(new_entry=note.get('new_entry')))


def task_plan(args,remaining):
    if args.verified:
        return completion(args)
    note = research.status(args)
    if not note:
        return research.request(args,remaining)
    entry = note.get('new_entry')
    research.verify_red(args,note)
    result = implement(args,remaining,entry)
    if result['decision']=='dispatch':
        import lessons
        lessons.suggest(result,note['sources'])
    if args.kind=='web-game' and result['decision']=='dispatch':
        result.update(creative_owner=roster.TEAM,code_owner=roster.profile('engineer')['agent'],
                      before_review=['build','play'],after_review=['batch-repair','retest','fresh-review'])
    if args.kind=='lookup' and not args.failures:
        result.update(waves=[],decision='direct',reserved=0)
    return dict(result,division='delivery',research=dict(new_entry=entry,agent=note['agent'],check=note['check'],
                finding=note['finding'],approach=note['approach'],sources=list(note['sources'])))


def scout_covers_baseline(args,entry):
    if not entry or args.failures>=2:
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


def audit_delivery(args,remaining):
    width,cap = MODES[args.mode]
    budget = cap if remaining is None else min(cap,remaining)
    stages = assignments.audit_roles(args.mode,args.risk,budget,args.focus,
              research.shared_job(args),args.full_audit,getattr(args,'estimates',{}),args.lean_audit)
    waves = pack(stages,width,budget)
    return waves,'dispatch' if waves else 'budget-stop'


def base_delivery(args,remaining,entry):
    second=args.kind=='web-game' and args.failures==2 and args.play_report
    if args.failures>=2 and not second:
        return [],'replan'
    fresh = scout_covers_baseline(args,entry)
    if args.kind=='audit':
        return audit_delivery(args,remaining)
    if args.failures:
        stages = assignments.repair(args.kind,args.risk,args.mode,args.owner)
        return pack(stages,MODES[args.mode][0],MODES[args.mode][1]),'dispatch'
    if fresh:
        return game_build(args.mode,remaining)
    if args.red_proof:
        return [['builder'],['runner'],['review']],'dispatch'
    return standard_delivery(args,remaining)


def standard_delivery(args,remaining):
    shared = research.shared_job(args)
    if not shared:
        return adaptive(args.kind,args.mode,0,remaining,args.risk,researched=True)
    waves = plan(args.kind,'eco',0,researched=True)
    pending = [[name for name in wave if name!=shared] for wave in waves]
    return [wave for wave in pending if wave],'dispatch'


def implement(args,remaining,entry):
    waves,decision = base_delivery(args,remaining,entry)
    complex_work = args.kind=='complex' or (args.risk=='high' and args.kind in ('bug','feature'))
    stats = routing.history() if args.worker_writer and complex_work and waves and not args.failures else None
    if complex_work and not args.worker_writer and args.mode=='balanced' and ['builder'] in waves and not args.failures:
        return dict(waves=[],decision='budget-stop',reserved=0,route='other',route_evidence=None)
    if stats:
        waves = routing.select(waves,args.risk,args.mode,stats)
        if not waves:
            decision='budget-stop'
    label = ('full' if ['engineer'] in waves else 'compact') if stats and waves else 'other'
    if args.kind!='audit':
        waves = assignments.specialists(args,waves)
    high = args.failures or args.risk=='high' or args.kind in ('audit','complex','game')
    return dict(waves=waves,reserved=0,decision=decision,route=label,
                route_evidence=stats,lead_effort='high' if high else 'medium')


def show(args):
    if (args.kind=='web-game' or args.visual) and not args.run_id:
        raise SystemExit('Use --run for browser delivery')
    result = spending.plan(args,MODES[args.mode][1],candidate)
    result.update(version=roster.VERSION,team=roster.TEAM,lead_model=roster.TEAM,
                  worker_calls=roster.counts(result['waves']))
    assignments.describe(args,result)
    if args.wave_details is not None:
        index=args.wave_details-1
        result['wave_jobs']=[roster.profile(name) for name in result['waves'][index]] if 0<=index<len(result['waves']) else []
    elif args.details:
        result['jobs'] = [[roster.profile(name) for name in wave] for wave in result['waves']]
    print(json.dumps(result))


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(required=True)
    configure_route(commands)
    args = parser.parse_args()
    show(args)

def configure_route(commands):
    route = commands.add_parser('plan')
    route.add_argument('kind',choices=ROUTES)
    route.add_argument('--mode',choices=MODES,default='balanced')
    route.add_argument('--failures',type=int,choices=[0,1,2],default=0)
    route.add_argument('--remaining',type=int)
    route.add_argument("--risk",choices=["low","normal","high"],default="normal")
    route.add_argument('--verified',action='store_true',help='Check the released browser build without dispatch')
    detail=route.add_mutually_exclusive_group()
    detail.add_argument('--wave-details',type=int,help='Show briefs only for this one-based wave')
    detail.add_argument('--details',action='store_true',help='Include native worker briefs for each wave')
    route.add_argument('--current',action='store_true',help='Require a current external source')
    route.add_argument('--researched',action='store_true',help='Resume research, still require its note')
    route.add_argument('--refresh',action='store_true',help='Replace an invalidated handoff with one new scout')
    configure_specialists(route)
    spending.configure(route)


def configure_specialists(route):
    route.add_argument('--max-parallel',type=int,choices=range(1,9),help='Lower the mode limit')
    route.add_argument('--lead-tokens',type=int,default=2000)
    route.add_argument('--visual',action='store_true',help='Require visual checks for an HTML feature')
    route.add_argument('--worker-writer',action='store_true',help='Use the previous implementation route')
    route.add_argument('--game-minutes',type=int)
    route.add_argument('--play-report')
    route.add_argument('--focus',action='append',default=[],choices=assignments.FOCUS)
    route.add_argument('--lean-audit',action='store_true',help='Only required and requested audit roles')
    route.add_argument('--full-audit',action='store_true')
    route.add_argument('--owner',choices=['builder','engineer'])
    route.add_argument('--red-proof',help='Scout-cited JSON reproduction for a low-risk change')

if __name__ == '__main__':
    main()
