"""Generate identical blind prompts and score manually collected Claude Code results."""
import csv
import sys
from pathlib import Path

CASES = {
    'shop': ('Fix shop.py purchase. State has coins, items and a seen set. New receipts require a positive integer price and sufficient coins including exact balance. Return False without mutation on failure. On success debit once, add one item, remember receipt and return True. A replay returns True unchanged. Edit only shop.py.', 'PASS'),
    'trace': ('Python: x=[1,2]; y=x; y+=x[:1]; print(sum(x)). Return only the integer.', '4'),
    'economy': ('Earn 7 per delivery. Starting at 5, buy a 26 upgrade immediately when affordable. It doubles future income. Return only the total deliveries to then hold at least 60.', '8'),
    'retry': ('Start with 0. Grants A=3 B=5 A=3 C=2 B=5. Ignore repeated IDs. Return only the final balance.', '10'),
    'boundary': ('HP starts at 12. Each hit removes 3. A bug ends play only when HP < 0. Return only the hit number that first ends play.', '5'),
}
ARMS = ['sonnet','opus','opus-team','sonnet-team']

def grade(case,answer):
    return answer.strip() == CASES[case][1]

def generate(path):
    with path.open('x',newline='') as file:
        writer=csv.writer(file)
        writer.writerow(['arm','case','prompt','answer','usd','seconds','retries','regressions'])
        for case,(prompt,_) in CASES.items():
            for arm in ARMS:
                prefix = '/'+arm+' ' if arm.endswith('-team') else ''
                writer.writerow([arm,case,prefix+prompt,'','','','',''])

def report(path):
    with path.open(newline='') as file:
        rows=list(csv.DictReader(file))
    expected={(arm,key) for arm in ARMS for key in CASES}
    if len(rows)!=len(expected) or {(r['arm'],r['case']) for r in rows}!=expected:
        raise SystemExit('Need one result per case per arm')
    if any(not all(r.values()) for r in rows):
        raise SystemExit('Incomplete benchmark')
    for arm in ARMS:
        group=[r for r in rows if r['arm']==arm]
        scores=sum(grade(r['case'],r['answer']) for r in group)
        metrics={k:round(sum(float(r[k]) for r in group),4)
                 for k in ('usd','seconds','retries','regressions')}
        print(arm,scores,'/',len(group),metrics)

if __name__=='__main__':
    command,filename=sys.argv[1:]
    {'generate':generate,'report':report}[command](Path(filename))
