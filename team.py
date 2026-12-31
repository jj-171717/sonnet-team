"""Plan worker waves and keep a local, append-only evidence log."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

MODES = {'eco': (2, 12000), 'balanced': (4, 36000), 'performance': (8, 90000)}
ROUTES = {
    'trivial': [],
    'lookup': ['scout'],
    'bug': ['builder','runner','review'],
    'feature': ['builder tests','runner','review'],
    'complex': ['debug edge','builder tests','runner','critical'],
    'game': ['gameplay ux art mobile','unity tests','runner','review'],
    'audit': ['scope inventory coverage logs compat performance edge architecture',
              'gameplay ux art mobile economy retention monetization','critic critical'],
}

def plan(kind, mode, failures, remaining=None):
    width, default = MODES[mode]
    budget = default if remaining is None else min(default, remaining)
    if failures >= 2 or not ROUTES[kind]:
        return []
    return split_stages(kind, mode, failures, width, budget)

def split_stages(kind, mode, failures, width, budget):
    stages = ['debug'] if failures else ROUTES[kind]
    if kind == 'complex' and not failures and mode != 'eco':
        stages = ['debug edge','planner','tests','runner','engineer','runner','critical auditor']
    if kind == 'audit' and mode == 'eco' and not failures:
        stages = ['scope coverage','gameplay mobile','critic critical']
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

def show(args):
    waves = plan(args.kind,args.mode,args.failures,args.remaining)
    count = sum(map(len,waves))
    print(json.dumps(dict(waves=waves, reserved=count*2000,
                         owner='workers' if waves else 'Sonnet',
                         lead_effort='high' if args.failures or args.kind in
                         ('audit','complex','game') else 'medium')))

def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(required=True)
    route = commands.add_parser('plan')
    route.add_argument('kind',choices=ROUTES)
    route.add_argument('--mode',choices=MODES,default='balanced')
    route.add_argument('--failures',type=int,choices=[0,1,2],default=0)
    route.add_argument('--remaining',type=int)
    route.set_defaults(run=show)
    log = commands.add_parser('record')
    log.add_argument('event')
    log.set_defaults(run=record)
    args = parser.parse_args()
    args.run(args)

if __name__ == '__main__':
    main()
