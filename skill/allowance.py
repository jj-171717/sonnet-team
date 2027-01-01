"""Private per-role estimates. Legacy claims still consume their original 2k."""
import math
import time
import roster
import meter

FLOOR = 2000


def setup(db):
    meter.setup(db)
    db.execute("""CREATE TABLE IF NOT EXISTS worker_usage(
        run, job, version, role, effort, estimate, tokens, stamp, PRIMARY KEY(run,job))""")


def used(db,run):
    rows = db.execute("""SELECT estimate,tokens FROM claims LEFT JOIN worker_usage
                       USING(run,job) WHERE run=?""",(run,))
    lead=db.execute('SELECT COALESCE(SUM(inputs+outputs),0) FROM receipts WHERE run=? AND worker IS NULL',(run,)).fetchone()[0]
    return lead+sum(max(estimate or FLOOR,tokens or 0) for estimate,tokens in rows)


def record(db,run,job,role,estimate):
    if not role:
        return
    level = roster.profile(role)['effort']
    db.execute('INSERT INTO worker_usage VALUES(?,?,?,?,?,?,NULL,NULL)',
               (run,job,roster.VERSION,role,level,estimate))


def observe(db,run,job,tokens):
    if not 0<tokens<10**9:
        return 'invalid count'
    with db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT tokens FROM worker_usage WHERE run=? AND job=?',(run,job)).fetchone()
        if not row:
            return 'unknown role claim'
        if row[0] is not None:
            return 'recorded' if row[0]==tokens else 'conflicting count'
        db.execute('UPDATE worker_usage SET tokens=?,stamp=? WHERE run=? AND job=?',
                   (tokens,time.time(),run,job))
        return 'recorded'


def estimates(db):
    rows = db.execute("""SELECT role,effort,tokens FROM worker_usage
                      WHERE version=? AND stamp>? ORDER BY tokens""",
                      (roster.VERSION,time.time()-30*86400))
    samples = {}
    for role,effort,tokens in rows:
        if role in roster.JOBS and roster.JOBS[role][0]==effort:
            samples.setdefault(role,[]).append(tokens)
    return {role:max(FLOOR,values[math.ceil(.9*len(values))-1])
            for role,values in samples.items() if len(values)>=3}


def total(waves,estimates):
    return sum(estimates.get(role,FLOOR) for wave in waves for role in wave)
