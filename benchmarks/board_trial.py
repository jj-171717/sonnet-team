"""Compare lead-filtered history and selective inboxes without making model calls."""
import argparse
import json
import math
import statistics
from pathlib import Path
import subprocess
import sys
import tempfile

import compare

ROOT = Path(__file__).resolve().parents[1]/'skill'
ROUTES = [('art','engineer'),('engineer','runner'),('runner','lead'),('lead','review')]


class Board:
    def __init__(self, path, hub):
        self.path, self.hub = path,hub
        self.calls = self.output = self.reads = 0
        subprocess.run(['git','init','-q'],cwd=path,check=True)
        subprocess.run(['git','-c','user.name=Trial','-c','user.email=test@example.com',
                        'commit','--allow-empty','-qm','base'],cwd=path,check=True)
        self.run('add game --owner engineer --file src/game.js'+(' --hub' if hub else ''))
        self.run('start game')

    def run(self, command, *args, reject=None, payload=None):
        tool = 'hub.py' if command.split()[0] in ('inbox','ack','send','propose','post','pending','confirm') else 'board.py'
        result = subprocess.run([sys.executable,'-B',ROOT/tool,*command.split(),*args],
                                cwd=self.path,capture_output=True,input=payload)
        self.calls += 1
        self.output += len(result.stdout)+len(result.stderr)
        if result.returncode:
            if reject and result.returncode==1 and result.stderr.decode().strip().startswith(reject):
                return None
            raise RuntimeError(result.stderr.decode())
        return result.stdout.decode()

    def post(self, i, body):
        sender,receiver = ROUTES[i%len(ROUTES)]
        if self.hub:
            return self.run(f'send game {sender} {receiver} n{i}',body,reject='Task message limit') is not None
        self.run(f'note game --owner {sender} --note',receiver+' '+body)
        return True

    def collect(self, recipients):
        if not self.hub:
            self.reads += 1
            rows = self.run('history game').splitlines()[2:]
            return [tuple(json.loads(row)['note'].split(' ',2)) for row in rows]
        notes = []
        for role in sorted(recipients):
            self.reads += 1
            for item in json.loads(self.run('inbox game',role))['messages']:
                notes.append((item['sender'],role,item['body']))
                self.run('ack game',role,item['key'])
        return notes


def delivery(board, count):
    expected = []
    for i in range(count):
        body = f'Note {i} '.ljust(80,'x')
        if board.post(i,body):
            expected.append((*ROUTES[i%len(ROUTES)],body))
    actual = board.collect({role for _,role,_ in expected})
    if sorted(actual)!=sorted(expected):
        raise RuntimeError('Missing, duplicate or misdirected payload')
    return dict(arm='hub' if board.hub else 'normal',requested=count,delivered=len(actual),
                blocked=count-len(actual),calls=board.calls,reads=board.reads,output_bytes=board.output)


def grouped(count):
    with tempfile.TemporaryDirectory() as path:
        board = Board(path,True)
        rows = [[*ROUTES[i%4],f'n{i}',f'Note {i} '.ljust(80,'x')] for i in range(count)]
        board.run('post game 1',payload=json.dumps(rows).encode())
        messages = json.loads(board.run('pending game 1'))
        if [[r[k] for k in ('sender','recipient','key','body')] for r in messages]!=rows:
            raise RuntimeError('Incorrect digest')
        acknowledgements = [[r['recipient'],r['key']] for r in messages]
        board.run('confirm game 1',payload=json.dumps(acknowledgements).encode())
        return dict(arm='batch',requested=count,delivered=len(messages),calls=board.calls,
                    reads=1,output_bytes=board.output)


def pair(count):
    results = []
    for enabled in (False,True):
        with tempfile.TemporaryDirectory() as path:
            results.append(delivery(Board(path,enabled),count))
    return results


def guards(enabled):
    with tempfile.TemporaryDirectory() as path:
        board = Board(path,enabled)
        board.run('add other --owner builder --file src')
        overlap = board.run('start other',reject='File owned by game') is None
        for role,value in [('art','close'),('mobile','wide')]:
            if enabled:
                board.run(f'propose game {role} camera {value}')
            else:
                board.run(f'note game --owner {role} --note',f'camera {value}')
        dispute = board.run('check game -- git rev-parse HEAD',reject='Resolve conflicting proposals') is None
        return dict(overlap=overlap,dispute=dispute)


def matched(rows):
    tasks = {}
    for row in rows:
        key = row['task'].strip(),row['trial'].strip()
        meta = row['brief'].strip(),row['setup'].strip()
        arm = row['arm']
        group = tasks.setdefault(key,{})
        if not all(key+meta) or arm not in ('normal','hub') or arm in group:
            raise ValueError('Missing identifier, duplicate or invalid arm')
        group[arm] = meta
    if not tasks or any(len(g)!=2 or g['normal']!=g['hub'] for g in tasks.values()):
        raise ValueError('Match each task and trial on brief and setup')
    return len(tasks)


def measured(rows):
    scores,costs,accepted = zip(*(compare.metrics_row(r) for r in rows))
    times = sorted(float(r['seconds']) for r in rows)
    if any(not math.isfinite(t) or t<0 for t in times):
        raise ValueError('Invalid duration')
    total = sum(costs)
    return dict(mean_score=statistics.mean(scores),accepted=sum(accepted),total_usd=float(total),
                usd_per_accepted=float(total/sum(accepted)) if sum(accepted) else None,
                p95_seconds=times[math.ceil(.95*len(times))-1])


def summary(rows,arm):
    selected = [r for r in rows if r['arm']==arm]
    errors = [int(r['handoff_errors']) for r in selected]
    if min(errors)<0:
        raise ValueError('Invalid error count')
    return dict(measured(selected),handoff_errors=sum(errors),first_pass_rate=compare.first_pass_rate(selected))


def live(rows):
    return dict(pairs=matched(rows),normal=summary(rows,'normal'),hub=summary(rows,'hub'))


def offline():
    return dict(kind='offline fixtures',batch=[grouped(n) for n in (1,4,8)],
                delivery=[pair(n) for n in (1,4,8,9)],
                automatic_blocks=dict(normal=guards(False),hub=guards(True)))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live-csv',help='Score previously recorded normal/hub trials')
    args = parser.parse_args()
    try:
        report = live(compare.read_rows(args.live_csv)) if args.live_csv else offline()
        print(json.dumps(report,indent=2))
    except (KeyError,ValueError,ArithmeticError,OSError) as exc:
        parser.error(str(exc))
