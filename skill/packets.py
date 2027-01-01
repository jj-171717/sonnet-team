"""Build bounded role handoffs for an existing dispatch. No launches or reservations."""
import argparse
import json
from pathlib import Path
import sys

import brief
import hub
import roster


def targets(plan):
    if not isinstance(plan,dict) or plan.get('decision')!='dispatch':
        raise ValueError('Require a dispatch plan')
    roles = {}
    for wave in plan['waves']:
        if not isinstance(wave,list) or not wave:
            raise ValueError('Expected a nonempty worker wave')
        for role in wave:
            if role not in roster.JOBS:
                raise ValueError('Unknown plan role')
            roles.setdefault(role,[])
    if not roles:
        raise ValueError('Empty plan')
    return roles


def assign(roles,row):
    if not isinstance(row,list) or len(row)!=3:
        raise ValueError('Expected sender, recipients and evidence')
    sender,recipients,text = row
    if sender not in ('lead','scout') and sender not in roles:
        raise ValueError('Unknown source for this plan')
    if not isinstance(recipients,list) or not recipients or not isinstance(text,str) or not text.strip():
        raise ValueError('Supply recipients and nonempty evidence')
    for role in recipients:
        if role not in roles or (role in hub.REVIEWERS and sender!='lead'):
            raise ValueError('Use assigned recipients and lead-only reviewer briefs')
        roles[role].append(text)


def route(plan,notes,limit,total=None):
    roles = targets(plan)
    if not isinstance(notes,dict) or not isinstance(notes.get('evidence'),list):
        raise ValueError('Expected a handoff with evidence rows')
    common = dict(notes,evidence=[])
    brief.validate(common)
    for field in ('checks','risks'):
        common[field] = list(dict.fromkeys(common[field]))
    for row in notes['evidence']:
        assign(roles,row)
    result = {role:bounded(common,evidence,limit) for role,evidence in roles.items()}
    size = sum(len(brief.encode(result[r])) for wave in plan['waves'] for r in wave)
    if total is not None and size>total:
        raise ValueError('Combined handoffs exceed the pass allowance')
    return result


def bounded(common,evidence,limit):
    result = dict(common,evidence=list(dict.fromkeys(evidence)))
    if len(brief.encode(result))>limit:
        raise ValueError('Handoff too long. Split the work or shorten evidence without dropping checks.')
    return result


def select(plan,notes,packets,role,wave):
    positions = [i for i,group in enumerate(plan['waves'],1) if role in group]
    if wave is None and len(positions)==1:
        wave = positions[0]
    if wave not in positions:
        raise ValueError('Specify a valid one-based --wave for this role')
    available = {'lead','scout'}
    for group in plan['waves'][:wave-1]:
        available.update(group)
    facts = [text for sender,targets,text in notes['evidence']
             if sender in available and role in targets]
    return dict(packets[role],evidence=list(dict.fromkeys(facts)))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan',type=Path)
    parser.add_argument('--chars',type=int,default=1000)
    parser.add_argument('--total-chars',type=int,help='Limit across waves, counting repeats')
    parser.add_argument('--role',choices=roster.JOBS)
    parser.add_argument('--wave',type=int,help='One-based wave number, required for repeated roles')
    args = parser.parse_args()
    try:
        plan = json.loads(args.plan.read_text(encoding='utf8'))
        notes = json.load(sys.stdin)
        packets = route(plan,notes,args.chars,args.total_chars)
        if args.wave is not None and not args.role:
            raise ValueError('Use --wave with --role')
        print(brief.encode(select(plan,notes,packets,args.role,args.wave) if args.role else packets))
    except (OSError,ValueError,TypeError,KeyError) as error:
        parser.error(str(error))
