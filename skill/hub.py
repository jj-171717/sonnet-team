"""Lead-operated routing for opted-in Git board tasks. See COORDINATION.md."""
import argparse
import json
from pathlib import PurePosixPath
import re
import time
import sys

from roster import JOBS

REVIEWERS = {'review','critic','auditor','critical'}


def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


def setup(db):
    db.execute('CREATE TABLE IF NOT EXISTS hub_tasks(id TEXT PRIMARY KEY)')
    db.execute('''CREATE TABLE IF NOT EXISTS hub_messages(task,attempt,sender,recipient,key,body,
                ack DEFAULT 0, PRIMARY KEY(task,recipient,key))''')
    db.execute('''CREATE TABLE IF NOT EXISTS hub_choices(task,attempt,topic,sender,value,
                PRIMARY KEY(task,attempt,topic,sender))''')
    db.execute('''CREATE TABLE IF NOT EXISTS hub_memory(task,key,body,revision,stamp,
                PRIMARY KEY(task,key))''')


def enabled(db, task):
    return bool(db.execute('SELECT 1 FROM hub_tasks WHERE id=?',(task,)).fetchone())


def path_parts(path):
    item = PurePosixPath(path.replace('\\','/'))
    require(item.parts and not item.is_absolute() and '..' not in item.parts and ':' not in path,
            'Use a project-relative file or directory')
    return item.parts


def guard_paths(db, task, extra):
    files = [r[0] for r in db.execute("SELECT dst FROM links WHERE src=? AND relation='touches'",(task,))]
    if extra is not None:
        files.append(extra)
    opted = enabled(db,task)
    others = db.execute("""SELECT src,dst FROM links JOIN jobs ON src=id WHERE relation='touches'
        AND src!=? AND (state IN ('active','review') OR (state='repair' AND tries<3)) AND (? OR src IN (SELECT id FROM hub_tasks))""",
        (task,opted)).fetchall()
    if opted or others:
        for path in files:
            parts = path_parts(path)
            for owner,other in others:
                prefix = path_parts(other)
                size = min(len(parts),len(prefix))
                require(parts[:size]!=prefix[:size], 'File owned by '+owner)


def choices(db, scope):
    grouped = {}
    for topic,value in db.execute('SELECT topic,value FROM hub_choices WHERE task=? AND attempt=?',scope):
        grouped.setdefault(topic,set()).add(value)
    return grouped


def clear(db, job):
    groups = choices(db,(job['id'],job['tries']))
    require(all(len(values)==1 for values in groups.values()),'Resolve conflicting proposals first')


def role(name):
    require(name=='lead' or name in JOBS,'Unknown role')


def send(db, scope, sender, recipient, key, body):
    role(sender)
    role(recipient)
    require(sender!=recipient and (sender=='lead' or recipient not in REVIEWERS),'Invalid route')
    identity = (scope[0],recipient,key)
    old = db.execute('SELECT attempt,sender,body FROM hub_messages WHERE task=? AND recipient=? AND key=?',
                     identity).fetchone()
    if old:
        require(tuple(old)==(scope[1],sender,body),'Use a new key')
        return
    count = db.execute('SELECT count(*) FROM hub_messages WHERE task=?',scope[:1]).fetchone()[0]
    require(count<8,'Task message limit reached')
    db.execute('INSERT INTO hub_messages VALUES(?,?,?,?,?,?,0)',(*scope,sender,recipient,key,body))


def ack(db, scope, recipient, key):
    changed = db.execute('UPDATE hub_messages SET ack=1 WHERE task=? AND attempt=? AND recipient=? AND key=?',
                         (*scope,recipient,key))
    require(changed.rowcount,'No such delivery')


def inbox(db, scope, recipient):
    role(recipient)
    rows = db.execute('''SELECT sender,key,body FROM hub_messages WHERE task=? AND attempt=?
                       AND recipient=? AND ack=0 ORDER BY rowid''',(*scope,recipient))
    result = dict(messages=[dict(row) for row in rows])
    if recipient=='lead':
        groups = choices(db,scope)
        result['conflicts'] = sorted(k for k,v in groups.items() if len(v)>1)
        result['proposals'] = {k:sorted(v) for k,v in groups.items()}
        deps = db.execute("""SELECT id,revision FROM links JOIN jobs ON dst=id
            WHERE src=? AND relation='needs' AND state='done' ORDER BY id""",scope[:1])
        result['dependencies'] = [dict(row) for row in deps]
    return result


def propose(db, scope, sender, topic, value):
    role(sender)
    require(sender!='lead','Use resolve for a disputed topic')
    rows = db.execute('SELECT topic,sender FROM hub_choices WHERE task=? AND attempt=?',scope).fetchall()
    require(len(rows)<8,'Proposal limit reached')
    require(all(k!=topic or s not in (sender,'lead') for k,s in rows),'Topic already submitted or settled')
    db.execute('INSERT INTO hub_choices VALUES(?,?,?,?,?)',(*scope,topic,sender,value))


def resolve(db, scope, topic, value):
    options = choices(db,scope).get(topic,set())
    require(len(options)>1 and value in options,'Choose one disputed option')
    db.execute('DELETE FROM hub_choices WHERE task=? AND attempt=? AND topic=?',(*scope,topic))
    db.execute('INSERT INTO hub_choices VALUES(?,?,?,?,?)',(*scope,topic,'lead',value))


def memory(db, job, key, *body):
    from board import git
    require(job['state']=='done' and job['revision']==git('rev-parse','HEAD')
            and not git('status','--porcelain'),'Require clean approved revision')
    identity = (job['id'],key)
    if body:
        count = db.execute('SELECT count(*) FROM hub_memory WHERE task=?',identity[:1]).fetchone()[0]
        require(count<8,'Memory full')
        inserted = db.execute('INSERT OR IGNORE INTO hub_memory VALUES(?,?,?,?,?)',
                              (*identity,*body,job['revision'],time.time()))
        require(inserted.rowcount,'Key already recorded')
    row = db.execute('SELECT * FROM hub_memory WHERE task=? AND key=?',identity).fetchone()
    require(row and row['revision']==job['revision'] and 0<=time.time()-row['stamp']<86400,'Missing or stale')
    return dict(row)


COMMANDS = dict(send=(send,4),ack=(ack,2),inbox=(inbox,1),propose=(propose,3),
                resolve=(resolve,2),remember=(memory,2),recall=(memory,1))


BATCH = {'post','pending','confirm'}


def batch_input(action):
    if action not in ('post','confirm'):
        return []
    raw = sys.stdin.buffer.read(65537)
    require(len(raw)<=65536,'Batch too large')
    try:
        items = json.loads(raw)
    except (ValueError,RecursionError):
        raise SystemExit('Expected JSON rows')
    require(type(items)==list and 1<=len(items)<=8,'Supply one to eight rows')
    return items


def batch(db,args,job):
    scope = (args.task,job['tries'])
    require(args.fields==[str(scope[1])],'Specify the current attempt')
    if args.action=='pending':
        rows = db.execute('''SELECT sender,recipient,key,body FROM hub_messages
            WHERE task=? AND attempt=? AND ack=0 ORDER BY rowid''',scope)
        return [dict(row) for row in rows]
    action = 'send' if args.action=='post' else 'ack'
    for fields in args.items:
        require(type(fields)==list and all(type(x)==str for x in fields),'Expected string fields')
        dispatch(db,argparse.Namespace(action=action,task=args.task,fields=fields))
    return dict(processed=len(args.items))


def dispatch(db, args):
    job = db.execute('SELECT * FROM jobs WHERE id=?',(args.task,)).fetchone()
    require(job and enabled(db,args.task),'Add the task with --hub first')
    if args.action not in ('remember','recall'):
        require(job['state'] in ('active','review'),'Task is not running')
    if args.action in BATCH:
        return batch(db,args,job)
    return single(db,args,job)


def single(db,args,job):
    fn,size = COMMANDS[args.action]
    fields = args.fields
    require(len(fields)==size,'Incorrect field count. See COORDINATION.md')
    require(all(re.fullmatch('[a-zA-Z0-9_.-]{1,48}',x) for x in fields[:-1]),'Invalid name or key')
    require(not re.search(r'[\ud800-\udfff]',fields[-1]),'Invalid Unicode')
    require(fields[-1].strip() and len(fields[-1])<=400,'Expected 1 to 400 characters')
    if fn is memory:
        return fn(db,job,*fields)
    return fn(db,(args.task,job['tries']),*fields)


def main():
    from board import board
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=sorted(set(COMMANDS)|BATCH))
    parser.add_argument('task')
    parser.add_argument('fields',nargs='*')
    args = parser.parse_args()
    args.items = batch_input(args.action)
    with board() as db:
        db.execute('BEGIN IMMEDIATE')
        result = dispatch(db,args)
    print(json.dumps(result if result is not None else {'ok':True}))


if __name__=='__main__':
    main()
