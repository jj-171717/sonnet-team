"""Allocate existing Haiku roles by need. One writer owns production changes."""
import allowance

AUDIT = ('scope coverage gameplay mobile economy monetization architecture edge performance '
         'ux art inventory logs compat retention critic critical').split()
FOCUS = ('art','ux','mobile','gameplay','performance','economy','monetization',
         'architecture','edge','compat','retention','inventory','logs')
NEXT = {
    'preview':'Check the estimate and book the same pass before dispatch.',
    'budget-stop':'Report the missing allowance or blocked check. Do not launch.',
    'direct':'Answer from the scout evidence and give the next useful step.',
    'complete':'Report the evidence and the next milestone.',
    'replan':'Have the original lead reconsider the failed approach before more work.',
    'dispatch':'Claim the first wave, then verify its evidence before the next wave.',
}


def audit_roles(mode,risk,budget,focus=(),shared=None,full=False,estimates=None,lean=False):
    required = ['scope','coverage','gameplay','mobile','critic','critical',*focus]
    if risk=='high' or {'economy','monetization'} & set(focus):
        required.extend(['economy','monetization','architecture'])
    chosen = set(AUDIT if full else required)-{shared}
    limit = 6 if mode=='eco' or risk=='low' else 11
    for role in AUDIT:
        if lean or len(chosen)>=limit:
            break
        if role!=shared and allowance.total([chosen|{role}],estimates or {})<=budget:
            chosen.add(role)
    if allowance.total([chosen],estimates or {})>budget:
        return []
    return [' '.join(r for r in group if r in chosen) for group in (AUDIT[:-2],AUDIT[-2:])]


def repair(kind,risk,mode,owner=None):
    if kind in ('lookup','trivial'):
        return ['debug']
    if kind=='audit':
        return ['coverage','critic critical']
    if kind in ('complex','bug','feature') and (kind=='complex' or risk=='high'):
        writer = owner or ('builder' if mode=='eco' and risk!='high' else 'engineer')
        if writer not in ('builder','engineer') or (risk=='high' and writer!='engineer'):
            raise ValueError('Use the original eligible complex-task writer')
        review = 'critical auditor' if risk=='high' else 'critical'
        return ['debug',writer,'runner',review]
    writer = {'game':'unity','web-game':'engineer','docs':'docs'}.get(kind,'builder')
    return [writer,'runner','review']


def specialists(args,waves):
    if not waves or not args.focus:
        return waves
    assigned = {role for wave in waves for role in wave}
    roles = list(dict.fromkeys(r for r in args.focus if r not in assigned))
    width = {'eco':2,'balanced':4,'performance':8}[args.mode]
    return [roles[i:i+width] for i in range(0,len(roles),width)]+waves


def validate(args):
    if getattr(args,'lean_audit',False) and (args.kind!='audit' or args.full_audit):
        raise ValueError('Lean coverage requires an audit without --full-audit')
    if {'economy','monetization'} & set(args.focus):
        args.risk = 'high'
    if args.full_audit and args.kind!='audit':
        raise ValueError('Full coverage applies only to audits')
    if args.focus and args.kind in ('trivial','lookup'):
        raise ValueError('Choose a change or audit for specialist review')
    if args.red_proof:
        if args.risk!='low' or args.kind not in ('bug','feature'):
            raise ValueError('Existing failure evidence applies only to low-risk bugs and features')
    if args.owner and (not args.worker_writer or args.kind!='complex' or args.failures!=1):
        raise ValueError('Use --owner only for complex --worker-writer repairs')


def describe(args,result):
    if result['decision'] in NEXT and (result['decision']!='dispatch' or 'next' not in result):
        result['next'] = NEXT[result['decision']]
    roles = {role for wave in result['waves'] for role in wave}
    if result.get('division')!='delivery' or not roles:
        return
    if args.kind=='audit':
        done = {'scope'} if args.mode=='eco' and args.risk!='high' else set()
        result['omitted'] = sorted(set(AUDIT)-roles-done)
        result['coverage'] = 'sampled' if result['omitted'] else 'full'
    for name in ('engineer','builder','docs','unity'):
        if name in roles:
            result['implementation_owner'] = name


def split_wave(wave,width,estimates):
    """Split only within independent stages. Heavy workers can run alone."""
    batch=[]
    load=0
    for role in wave:
        cost=estimates.get(role,allowance.FLOOR)
        if batch and (len(batch)>=width or load+cost>width*allowance.FLOOR):
            yield batch
            batch=[]
            load=0
        batch.append(role)
        load+=cost
    if batch:
        yield batch


def adapt(result,width,estimates):
    before=result.get('lead_after_waves')
    batches=[]
    for index,wave in enumerate(result['waves']):
        if index==before:
            result['lead_after_waves']=len(batches)
        batches.extend(split_wave(wave,width,estimates))
    if before==len(result['waves']):
        result['lead_after_waves']=len(batches)
    result['waves']=batches
    result['peak_parallel']=max(map(len,batches),default=0)
