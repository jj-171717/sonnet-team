"""Private, offline sampling for independent review of a frozen Opus Team comparison."""
import argparse
from decimal import DecimalException
import hashlib
import json
from pathlib import Path
import secrets

import compare
import gate
import suite

CATEGORIES=('bug','feature','mobile','economy','regression')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf8'),object_pairs_hook=suite.unique_fields)


def freeze(csv,root):
    report=gate.evaluate(csv,root)
    rows=compare.read_rows(csv)
    tasks={}
    hashes=[digest(csv.read_bytes())]
    sessions=set()
    for row in rows:
        category=row['category']
        if tasks.setdefault(row['task'].strip(),category)!=category:
            raise ValueError('Category changed within task')
        collect(root,row,hashes,sessions)
    if any(list(tasks.values()).count(c)!=6 for c in CATEGORIES):
        raise ValueError('Need six distinct tasks in each of five categories')
    return rows,digest(''.join(hashes).encode()),sessions,report


def collect(root,row,hashes,sessions):
    if not row['baseline'].startswith('opus-team@') or not row['baseline'][10:].strip():
        raise ValueError('Use one named Opus Team baseline')
    if int(row['retries'])<0:
        raise ValueError('Missing or invalid retry count')
    path=root/row['result_file']
    sessions.add(read(path)['session_id'].strip().casefold())
    hashes.append(digest(path.read_bytes()))


def select(rows,stamp):
    required=[]
    clean={}
    for row in rows:
        name=row['result_file']
        if not int(row['accepted']) or int(row['retries']) or int(row['critical']):
            required.append(name)
        else:
            clean.setdefault((row['category'],row['arm']),[]).append(name)
    for group in clean.values():
        required.append(min(group,key=lambda name:digest((stamp+name).encode())))
    return required


def prepare(csv,root,out):
    rows,stamp,_,report=freeze(csv,root)
    names=select(rows,stamp)
    secrets.SystemRandom().shuffle(names)
    items=[dict(id=secrets.token_hex(12),file=name) for name in names]
    key=dict(snapshot=stamp,items=items)
    form=dict(reviewer='',items=[dict(id=i['id'],decision='',evidence='') for i in items])
    out.mkdir(mode=0o700)
    for path,data in [('key.json',key),('review.json',form)]:
        (out/path).write_text(json.dumps(data,indent=2),encoding='utf8')
    return dict(status='pending',selected=len(names),numeric=report['status'])


def validate_ids(key,form,required):
    ids=[item['id'] for item in key['items']]
    if sorted(item['file'] for item in key['items'])!=sorted(required):
        raise ValueError('Review coverage changed')
    if len(set(ids))!=len(ids) or sorted(item['id'] for item in form['items'])!=sorted(ids):
        raise ValueError('Require exactly one response for every selected item')


def decision(form,sessions):
    reviewer=form['reviewer'].strip().casefold()
    if reviewer in sessions:
        raise ValueError('A reviewed session cannot review this set')
    pending=not reviewer
    for item in form['items']:
        choice=item['decision']
        if choice not in ('','agree','dispute'):
            raise ValueError('Unknown decision')
        if choice=='dispute':
            return 'disputed'
        if not choice or not item['evidence'].strip():
            pending=True
    return 'pending' if pending else 'review recorded'


def verify(csv,root,out,form):
    rows,stamp,sessions,report=freeze(csv,root)
    key=read(out/'key.json')
    if key['snapshot']!=stamp:
        raise ValueError('Archive changed after selection')
    validate_ids(key,form,select(rows,stamp))
    status=decision(form,sessions)
    return dict(status=status,numeric=report['status'],failed_gates=report['failed_gates'],
                selected=len(key['items']),release_authorized=False)


def run(args):
    if args.action=='prepare':
        return prepare(args.csv,args.root,args.out)
    return verify(args.csv,args.root,args.out,read(args.out/'review.json'))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','verify'])
    for name in ('csv','root','out'):
        parser.add_argument(name,type=Path)
    try:
        report=run(parser.parse_args())
    except (OSError,ValueError,TypeError,KeyError,AttributeError,DecimalException,OverflowError) as error:
        parser.error('Invalid or changed archive or response: '+type(error).__name__)
    print(json.dumps(report))
    if report['status']!='pending' and (report['status']=='disputed' or report['numeric']!='pass'):
        return 1
    return 0 if report['status']=='review recorded' else 3


if __name__=='__main__':
    raise SystemExit(main())
