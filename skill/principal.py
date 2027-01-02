"""One Sonnet implementation step between existing Haiku waves."""
import allowance
import rendercheck
from pathlib import Path

WRITERS={'builder','engineer','unity'}
BUDGET=dict(research=5,planning=5,implementation=55,testing=15,challenge=10,refinement=10)
VISUAL=('composition','motion','hierarchy','touch','responsiveness','consistency')


def apply(args,result):
    if args.worker_writer or result['decision']!='dispatch':
        return
    waves=result['waves']
    slots=[n for n,wave in enumerate(waves) if WRITERS.intersection(wave)]
    if not slots:
        return
    if len(slots)!=1 or len(waves[slots[0]])!=1:
        raise ValueError('Require a single isolated implementation step')
    index=slots[0]
    waves.pop(index)
    result['waves']=[['critical' if role=='review' else role for role in wave] for wave in waves]
    result.update(implementation_owner='sonnet',code_owner='sonnet',lead_after_waves=index,
                  lead_reserve=max(allowance.FLOOR,args.lead_tokens),budget_percent=BUDGET,lead_effort='high',
                  next='Follow lead_after_waves. The current Sonnet writes and polishes before the next wave.')


def visual(report):
    observations=report.get('visual')
    if not isinstance(observations,dict) or not all(text(observations.get(k)) for k in VISUAL):
        raise ValueError('Need six rendered observations')
    frames=report.get('frames')
    if not isinstance(frames,dict) or not all(text(frames.get(k)) for k in ('desktop','phone')):
        raise ValueError('Identify the desktop and phone captures')
    images={view:capture(frames[view]) for view in rendercheck.VIEWS}
    if images['desktop']==images['phone'] or not text(report.get('challenge')):
        raise ValueError('Require separate captures and independent criticism')
    return {view:rendercheck.pixels(data,view) for view,data in images.items()}


def capture(name):
    path=Path(name)
    if path.is_symlink() or not path.is_file() or not 32<path.stat().st_size<=16000000:
        raise ValueError('Missing or oversized local screenshot')
    data=path.read_bytes()
    if not data.startswith((b'\x89PNG\r\n\x1a\n',b'\xff\xd8\xff')):
        raise ValueError('Expected PNG or JPEG captures')
    return data


def text(value):
    return isinstance(value,str) and bool(value.strip())
