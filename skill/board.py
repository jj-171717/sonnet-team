"""Local coordination for Git projects. Run with --help for commands."""
import argparse
import hub
import json
import re
import sqlite3
import subprocess
import time
from pathlib import Path


def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()


def board():
    root = Path(git('rev-parse', '--git-common-dir')).resolve()
    db = sqlite3.connect(root / 'team-board.db', timeout=10)
    db.row_factory = sqlite3.Row
    db.execute('CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, owner, state, note, tokens, tries, revision)')
    db.execute('CREATE TABLE IF NOT EXISTS links(src, relation, dst, UNIQUE(src,relation,dst))')
    db.execute('CREATE TABLE IF NOT EXISTS events(id,state,note,stamp)')
    hub.setup(db)
    return db


def require(condition, reason):
    if not condition:
        raise SystemExit(reason)


def claim(db, args):
    for dep in args.dep:
        require(db.execute('SELECT 1 FROM jobs WHERE id=?',(dep,)).fetchone(),'Unknown prerequisite')
    db.execute("INSERT INTO jobs VALUES(?,?,'queued',?,0,0,'')",(args.id,args.owner,args.note))
    if args.hub:
        db.execute('INSERT INTO hub_tasks VALUES(?)',(args.id,))
        for path in args.file:
            hub.path_parts(path)
    links = [('needs',d) for d in args.dep] + [('touches',p) for p in args.file]
    db.executemany('INSERT OR IGNORE INTO links VALUES(?,?,?)',[(args.id,k,v) for k,v in links])


def ready(db, name):
    return not db.execute("""SELECT 1 FROM links JOIN jobs ON dst=id
        WHERE src=? AND relation='needs' AND state!='done'""",(name,)).fetchone()


def workspace(name):
    root = Path(git('rev-parse','--git-common-dir')).resolve().parent
    destination = root.parent / (root.name + '-worker-' + name)
    git('worktree','add','-b','team/'+name,str(destination),'HEAD')
    print(destination)


def verify(args):
    command = args.test
    if command[:1] == ['--']:
        command = command[1:]
    require(command,'Supply a trusted test command after --')
    before = git('rev-parse','HEAD')
    require(not git('status','--porcelain'),'Commit the candidate locally before checking')
    passed = subprocess.run(command,check=False).returncode == 0
    unchanged = before == git('rev-parse','HEAD') and not git('status','--porcelain')
    return 'review' if passed and unchanged else 'repair', before


def transition(db, args, job):
    state = job['state']
    if args.action=='start':
        hub.guard_paths(db,args.id,None)
    if args.action=='link' and args.edge[0]=='touches':
        hub.guard_paths(db,args.id,args.edge[1])
    if args.action in ('check','approve'):
        hub.clear(db,job)
    if args.action in ('approve','reject'):
        return review(args,job)
    return advance(db,args,job,state)

def advance(db,args,job,state):
    if args.action == 'start':
        require(state in ('queued','repair') and ready(db,args.id),'Blocked or already started')
        require(job['tries'] < 3,'Retry limit reached. Replan with a new task ID')
        if args.worktree:
            require(state=='queued','Reuse the existing workspace')
            workspace(args.id)
        return 'active',''
    if args.action == 'check':
        require(state=='active','Start the task first')
        return verify(args)
    require(state!='done','Completed task is immutable')
    return state,job['revision']


def review(args, job):
    require(job['state']=='review','Tests must pass first')
    require(args.owner.strip().casefold()!=job['owner'].strip().casefold(),'Separate reviewer required')
    require(args.note.strip(),'Supply review evidence')
    if args.action=='reject':
        return 'repair',''
    require(job['revision']==git('rev-parse','HEAD') and not git('status','--porcelain'),
            'Candidate changed. Reject and retest')
    return 'done',job['revision']


def save(db,args,state,revision):
    note = args.owner+' '+args.note
    if args.action=='check':
        note += ' '+json.dumps(args.test)
    db.execute("""UPDATE jobs SET state=?,note=?,tokens=tokens+?,tries=tries+?,revision=?
               WHERE id=?""",(state,note,args.tokens,int(args.action=='start'),revision,args.id))
    db.execute('INSERT INTO events VALUES(?,?,?,?)',(args.id,state,note,time.time()))
    if args.action=='link':
        require(args.edge[0]!='needs','Use --dep at creation')
        db.execute('INSERT OR IGNORE INTO links VALUES(?,?,?)',(args.id,*args.edge))
    print(args.id,state)


def show(db,args):
    if args.action=='graph':
        print(json.dumps([list(row) for row in db.execute('SELECT * FROM links')]))
        return
    if args.action=='history':
        for row in db.execute('SELECT * FROM events WHERE id=?',(args.id,)):
            print(json.dumps(dict(row)))
        return
    dashboard(db,args)

def dashboard(db,args):
    while True:
        rows = list(db.execute('SELECT * FROM jobs ORDER BY id'))
        print('Task | Owner | State | Attempts | Estimated tokens | Latest note')
        for row in rows:
            print(' | '.join(str(row[k]) for k in ('id','owner','state','tries','tokens','note')))
        print('Estimated total',sum(r['tokens'] for r in rows),flush=True)
        if not args.watch:
            break
        time.sleep(3)


def parse():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices='add start note link check approve reject status graph history'.split())
    parser.add_argument('id',nargs='?',default='')
    parser.add_argument('--owner',default='')
    parser.add_argument('--note',default='')
    parser.add_argument('--tokens',type=int,default=0)
    parser.add_argument('--dep',action='append',default=[])
    parser.add_argument('--file',action='append',default=[])
    parser.add_argument('--edge',nargs=2)
    for flag in ('worktree','watch','hub'):
        parser.add_argument('--'+flag,action='store_true')
    return parser


def main():
    args,args.test = parse().parse_known_args()
    require(not args.hub or args.action=='add','Select --hub at creation')
    require(not args.test or args.action=='check','Unexpected arguments')
    db = board()
    if args.action in ('status','history','graph'):
        return show(db,args)
    require(re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_-]*',args.id),'Invalid ID')
    require(args.tokens>=0,'Negative usage')
    require(args.action not in ('add','approve','reject') or args.owner.strip(),'Missing owner')
    require(args.action!='link' or args.edge,'Missing edge')
    update(db,args)


def lock_candidate(db,job):
    db.execute('BEGIN IMMEDIATE')
    require(db.execute('SELECT * FROM jobs WHERE id=?',(job['id'],)).fetchone()==job,'Concurrent change')
    hub.clear(db,job)


def update(db,args):
    with db:
        if args.action!='check':
            db.execute('BEGIN IMMEDIATE')
        if args.action=='add':
            claim(db,args)
        job = db.execute('SELECT * FROM jobs WHERE id=?',(args.id,)).fetchone()
        require(job,'Unknown job')
        state,revision = transition(db,args,job)
        if args.action=='check':
            lock_candidate(db,job)
        save(db,args,state,revision)
    if state=='repair':
        raise SystemExit(1)


if __name__=='__main__':
    main()
