"""Validate release evidence separately from local test success."""
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import roster
import suite


def positive(value):
    if type(value) not in (int,float,Decimal):
        raise ValueError('Require numeric costs')
    amount=Decimal(str(value))
    if not amount.is_finite() or not 0<amount<10**9:
        raise ValueError('Invalid recorded charge')
    return amount


def receipt(record,arm):
    models=record['modelUsage']
    if not isinstance(models,dict) or not models:
        raise ValueError('No model usage')
    total=Decimal(0)
    for usage in models.values():
        if not isinstance(usage,dict) or type(usage.get('outputTokens'))!=int or usage['outputTokens']<=0:
            raise ValueError('Missing model output evidence')
        total+=positive(usage.get('costUSD'))
    if abs(total-positive(record['total_cost_usd']))>Decimal('0.000001'):
        raise ValueError('Unreconciled '+arm+' session cost')


def review(path,state,task,checking=False):
    record=json.loads(Path(path).read_text(),object_pairs_hook=suite.unique_fields)
    if not isinstance(record,dict) or record.get('type')!='result' or record.get('is_error') is not False:
        raise ValueError('Require a successful reviewer session')
    reviewer=record.get('session_id')
    if not isinstance(reviewer,str) or reviewer!=state['history'][-1]['reviewer']:
        raise ValueError('Reviewer differs from the checked candidate')
    if reviewer.strip().casefold() in {task.strip().casefold(),state['author'].strip().casefold()}:
        raise ValueError('Require a separate reviewer session')
    models=record.get('modelUsage')
    if not isinstance(models,dict) or set(models)!={roster.WORKER_MODEL}:
        raise ValueError('Require the configured Haiku reviewer')
    decision=validate_review(record,task,state)
    if checking:
        return decision
    if decision!='approve':
        raise ValueError('Require approval')
    return hashlib.sha256(reviewer.encode()).hexdigest()


def validate_review(record,task,state):
    usage=record['modelUsage'][roster.WORKER_MODEL]
    if not isinstance(usage,dict) or type(usage.get('outputTokens'))!=int or usage['outputTokens']<=0:
        raise ValueError('Missing reviewer output evidence')
    row=record.get('result')
    if isinstance(row,str):
        row=json.loads(row,object_pairs_hook=suite.unique_fields)
    if not state.get('run_id'):
        raise ValueError('Start a new loop to bind release evidence')
    if not isinstance(row,dict) or row.get('decision') not in ('approve','repair'):
        raise ValueError('Require one explicit approve or repair decision')
    required=dict(task=task,run_id=state['run_id'],author=state['author'],
                  revision=state['history'][-1]['revision'],suite=state['suite']['digest'])
    if set(row)!=set(required)|{'decision','evidence'} or any(row.get(k)!=v for k,v in required.items()):
        raise ValueError('Require approval bound to this task, author, revision and suite')
    if not isinstance(row.get('evidence'),str) or not row['evidence'].strip():
        raise ValueError('Missing review evidence')
    return row['decision']


def binding_id(state,session,revision):
    identity=[session,state['run_id'],revision,state['suite']['digest']]
    return hashlib.sha256(json.dumps(identity).encode()).hexdigest()


def released(db,state,session):
    if not state or not state.get('released_at'):
        return False
    binding=binding_id(state,session,state['history'][-1]['revision'])
    return bool(db.execute('SELECT 1 FROM reviews WHERE binding=?',(binding,)).fetchone())


def bind(db,state,args,verification):
    if not verification['verified']:
        raise ValueError('Verify the clean pinned candidate first')
    if hashlib.sha256(Path(args.review).read_bytes()).hexdigest()!=state['history'][-1]['review_hash']:
        raise ValueError('Use the exact original checked review')
    identity=review(args.review,state,args.session)
    revision=verification['tested_revision']
    binding=binding_id(state,args.session,revision)
    db.execute('CREATE TABLE IF NOT EXISTS reviews(id TEXT PRIMARY KEY, binding TEXT)')
    db.execute('INSERT OR IGNORE INTO reviews VALUES(?,?)',(identity,binding))
    if db.execute('SELECT binding FROM reviews WHERE id=?',(identity,)).fetchone()[0]!=binding:
        raise ValueError('Reviewer session already used elsewhere')
    return dict(verification,review_bound=True)
