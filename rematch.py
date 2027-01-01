"""Make a local blind playtest from six trusted, self-contained HTML builds."""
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
        raise ValueError('Repeated build. Supply six distinct trials.')
    seen.add(stamp)
    return dict(html=base64.b64encode(data).decode('ascii'),sha256=stamp)


def shuffled_pairs(source):
    labels = ['A','B',secrets.choice('AB')]
    secrets.SystemRandom().shuffle(labels)
    seen,pairs = set(),[]
    for number,label in enumerate(labels,1):
        order = ('team','solo') if label=='A' else ('solo','team')
        pairs.append([build(source/str(number)/(arm+'.html'),seen) for arm in order])
    return labels,pairs


def prepare(source,out):
    labels,pairs = shuffled_pairs(source)
    trial = secrets.token_hex(16)
    hashes = [[game['sha256'] for game in pair] for pair in pairs]
    key = dict(id=trial,team=labels,builds=hashes)
    payload = dict(id=trial,pairs=[[game['html'] for game in pair] for pair in pairs])
    template = Path(__file__).with_name('playtest.html').read_text(encoding='utf8')
    page = template.replace('@@DATA@@',json.dumps(payload))
    out.mkdir(mode=0o700)
    (out/'key.json').write_text(json.dumps(key,indent=2),encoding='utf8')
    (out/'play.html').write_text(page,encoding='utf8')


def validate(key,ballot):
    if not key['id'] or key['id']!=ballot['id']:
        raise ValueError('Wrong playtest ID')
    labels,rows = key['team'],ballot['votes']
    if type(labels)!=list or type(rows)!=list or len(labels)!=3 or len(rows)!=3:
        raise ValueError('Need three pairs')
    for label,row in zip(labels,rows):
        if label not in ('A','B') or row['pick'] not in ('A','B','tie'):
            raise ValueError('Invalid label or choice')
        if type(row['a'])!=bool or type(row['b'])!=bool:
            raise ValueError('Record both playability checks')
        if not isinstance(row['why'],str) or not row['why'].strip():
            raise ValueError('Give a reason for each choice')


def budget(costs):
    if costs is None:
        return 'cost unknown'
    cap = guard.money(costs['limit'])
    for arm in ('team','solo'):
        values = costs[arm]
        if type(values)!=list or len(values)!=3:
            raise ValueError('Supply costs for all three pairs')
    amounts = [guard.money(value) for arm in ('team','solo') for value in costs[arm]]
    return 'budget exceeded' if max(amounts)>cap else 'within budget'


def evaluate(key,ballot,costs):
    validate(key,ballot)
    price = budget(costs)
    trials = list(zip(key['team'],ballot['votes']))
    wins = sum(row['pick']==label for label,row in trials)
    ties = sum(row['pick']=='tie' for _,row in trials)
    failed = [i for i,(label,row) in enumerate(trials,1) if not row[label.lower()]]
    solo = [i for i,(label,row) in enumerate(trials,1) if not row['b' if label=='A' else 'a']]
    status = 'pilot win' if price=='within budget' else price
    if wins<2:
        status = 'no pilot win'
    if failed:
        status = 'playability failed'
    return dict(status=status,team_wins=wins,ties=ties,solo_wins=3-wins-ties,
                failed_team_pairs=failed,failed_solo_pairs=solo,budget=price,team_labels=key['team'])


def read(path):
    return json.loads(path.read_text(encoding='utf8'),parse_float=Decimal)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action',required=True)
    pack = commands.add_parser('prepare')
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
        prepare(args.source,args.destination)
        print('Give the tester play.html only. Keep key.json private.')
    else:
        costs = read(args.costs) if args.costs else None
        print(json.dumps(evaluate(read(args.key),read(args.ballot),costs),indent=2))


if __name__=='__main__':
    main()
