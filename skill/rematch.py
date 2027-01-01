"""Make a local blind playtest from trusted, self-contained HTML builds."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import secrets
from decimal import Decimal
import guard


def build(path,seen):
    if path.is_symlink() or not path.is_file():
        raise FileNotFoundError(f'Provide a regular HTML file at {path}')
    data = path.read_bytes()
    if not data.decode('utf-8-sig').strip():
        raise ValueError(f'Empty build at {path}')
    stamp = hashlib.sha256(data).hexdigest()
    if stamp in seen:
        raise ValueError('Repeated build. Supply distinct trials.')
    seen.add(stamp)
    return dict(html=base64.b64encode(data).decode('ascii'),sha256=stamp)


def pilot_hashes(pilot):
    if pilot is None:
        return set()
    if not pilot['id'] or len(pilot['team'])!=3 or len(pilot['builds'])!=3:
        raise ValueError('Provide the original three-pair key')
    hashes = {stamp for pair in pilot['builds'] for stamp in pair}
    if len(hashes)!=6 or any(len(stamp)!=64 for stamp in hashes):
        raise ValueError('Invalid pilot build hashes')
    return hashes


def shuffled_pairs(source,pilot):
    seen,pairs = pilot_hashes(pilot),[]
    labels = list('AB'*5) if pilot else ['A','B',secrets.choice('AB')]
    secrets.SystemRandom().shuffle(labels)
    for number,label in enumerate(labels,1):
        order = ('team','solo') if label=='A' else ('solo','team')
        pairs.append([build(source/str(number)/(arm+'.html'),seen) for arm in order])
    return labels,pairs


def prepare(source,out,pilot=None):
    labels,pairs = shuffled_pairs(source,pilot)
    trial = secrets.token_hex(16)
    hashes = [[game['sha256'] for game in pair] for pair in pairs]
    key = dict(id=trial,team=labels,builds=hashes,pilot_id=pilot and pilot["id"])
    payload = dict(id=trial,pairs=[[game['html'] for game in pair] for pair in pairs])
    template = Path(__file__).with_name('playtest.html').read_text(encoding='utf8')
    page = template.replace('@@DATA@@',json.dumps(payload)).replace('@@COUNT@@',str(len(pairs)).zfill(2))
    out.mkdir(mode=0o700)
    (out/'key.json').write_text(json.dumps(key,indent=2),encoding='utf8')
    (out/'play.html').write_text(page,encoding='utf8')


REPAIRS = {
    'playability':'Reproduce the failed start, input or restart. Replay twice on both target sizes.',
    'readability':'Strengthen contrast at the next decision. Check the moving target at phone size.',
    'controls':'Tune one input response. Repeat the same maneuver on touch and keyboard.',
    'feedback':'Make one success or miss immediately visible. Replay it with sound off.',
    'style':'Unify the focal silhouette and lighting. Compare the same action frame at phone size.',
    'challenge':'Change one obstacle timing. Replay the opening and the first recovery.',
    'other':'Read the cited notes and reproduce the moment before choosing a change.'
}


def repair(trials,failed):
    if failed:
        return dict(factor='playability',pairs=failed,test=REPAIRS['playability'])
    losses = {}
    for number,(label,row) in enumerate(trials,1):
        if row['pick'] not in (label,'tie') and row['a'] and row['b']:
            losses.setdefault(row.get('factor','other'),[]).append(number)
    if not losses:
        return None
    factor = max(losses,key=lambda name:len(losses[name]))
    return dict(factor=factor,pairs=losses[factor],test=REPAIRS[factor])


def validate(key,ballot):
    if not key['id'] or key['id']!=ballot['id']:
        raise ValueError('Wrong playtest ID')
    labels,rows = key['team'],ballot['votes']
    count = 10 if key.get('pilot_id') else 3
    if type(labels)!=list or type(rows)!=list or len(labels)!=count or len(rows)!=count:
        raise ValueError('Supply one ballot row per matched pair')
    for label,row in zip(labels,rows):
        validate_vote(label,row)


def validate_vote(label,row):
    if label not in ('A','B') or row['pick'] not in ('A','B','tie'):
        raise ValueError('Invalid label or choice')
    if type(row['a'])!=bool or type(row['b'])!=bool:
        raise ValueError('Record both playability checks')
    if row.get('factor','other') not in REPAIRS or row.get('factor')=='playability':
        raise ValueError('Invalid preference factor')
    if not isinstance(row['why'],str) or not row['why'].strip():
        raise ValueError('Give a reason for each choice')


def budget(costs,key):
    if costs is None:
        return dict(budget='cost unknown')
    size = len(key['team'])
    if (size==10 or 'id' in costs) and costs.get('id')!=key['id']:
        raise ValueError('Cost file must match this playtest ID')
    cap = guard.money(costs['limit'])
    for arm in ('team','solo'):
        if type(costs[arm])!=list or len(costs[arm])!=size:
            raise ValueError('Supply costs for every pair')
    team,solo = [[guard.money(value) for value in costs[arm]] for arm in ('team','solo')]
    status = 'budget exceeded' if max(team+solo)>cap else 'within budget'
    return dict(budget=status,team_usd=str(sum(team)),solo_usd=str(sum(solo)),
                team_minus_solo_usd=str(sum(team)-sum(solo)))


def verdict(count,wins,failed,price):
    name,minimum = ('confirmation',7) if count==10 else ('pilot',2)
    if failed:
        return 'playability failed'
    if wins<minimum:
        return 'no '+name+' win'
    return name+' win' if price=='within budget' else price


def evaluate(key,ballot,costs):
    validate(key,ballot)
    price = budget(costs,key)
    trials = list(zip(key['team'],ballot['votes']))
    wins = sum(row['pick']==label for label,row in trials)
    ties = sum(row['pick']=='tie' for _,row in trials)
    failed = [i for i,(label,row) in enumerate(trials,1) if not row[label.lower()]]
    solo = [i for i,(label,row) in enumerate(trials,1) if not row['b' if label=='A' else 'a']]
    status = verdict(len(trials),wins,failed,price['budget'])
    return dict(status=status,team_wins=wins,ties=ties,solo_wins=len(trials)-wins-ties,
                repair=repair(trials,failed),
                failed_team_pairs=failed,failed_solo_pairs=solo,team_labels=key['team'],**price)


def read(path):
    return json.loads(path.read_text(encoding='utf8'),parse_float=Decimal)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action',required=True)
    pack = commands.add_parser('prepare')
    pack.add_argument('--confirm',type=Path,help='Prior pilot key for ten fresh pairs')
    pack.add_argument('source',type=Path)
    pack.add_argument('destination',type=Path)
    score = commands.add_parser('score')
    score.add_argument('key',type=Path)
    score.add_argument('ballot',type=Path)
    score.add_argument('--costs',type=Path)
    try:
        run(parser.parse_args())
    except (OSError,ValueError,TypeError,KeyError) as error:
        parser.error(str(error))


def run(args):
    if args.action=='prepare':
        prepare(args.source,args.destination,read(args.confirm) if args.confirm else None)
        print('Give the tester play.html only. Keep key.json private.')
    else:
        costs = read(args.costs) if args.costs else None
        print(json.dumps(evaluate(read(args.key),read(args.ballot),costs),indent=2))


if __name__=='__main__':
    main()
