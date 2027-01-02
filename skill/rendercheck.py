"""Decode local screenshots and derive browser callback timing from raw observations."""
from io import BytesIO
import math

VIEWS=('desktop','phone')


def pixels(data,view):
    try:
        from PIL import Image
    except ImportError as error:
        raise ValueError('Visual checks require Pillow in the Python environment') from error
    try:
        with Image.open(BytesIO(data),formats=('PNG','JPEG')) as image:
            dimensions(image.size,view)
            image.verify()
        with Image.open(BytesIO(data),formats=('PNG','JPEG')) as image:
            if getattr(image,'is_animated',False):
                raise ValueError('Supply one still screenshot')
            image.load()
            visible=image.convert('RGBA').convert('RGBa')
            if all(lo==hi for lo,hi in visible.getextrema()):
                raise ValueError('Blank screenshot')
            return list(image.size)
    except (OSError,SyntaxError,Image.DecompressionBombError,OverflowError) as error:
        raise ValueError('Invalid or incomplete screenshot') from error


def dimensions(size,view):
    width,height=size
    if width*height>12000000 or min(size)<240 or max(size)>8192:
        raise ValueError('Unsupported screenshot dimensions')
    if view=='desktop' and (width<800 or height<480):
        raise ValueError('Need a desktop viewport')
    if view=='phone' and (min(size)>600 or max(size)<480):
        raise ValueError('Need a phone viewport')


def positive(value):
    return type(value) in (float,int) and 0<value<=60000


def measure(sample,size):
    if not isinstance(sample,dict) or sample.get('device') not in ('desktop','emulated','physical'):
        raise ValueError('Label the device for each view')
    if not isinstance(sample.get('action'),str) or not sample['action'].strip():
        raise ValueError('Describe the sampled action')
    if sample.get('viewport')!=size:
        raise ValueError('Viewport differs from screenshot. Capture at CSS scale.')
    values=sample.get('frame_ms')
    if not isinstance(values,list) or not 20<=len(values)<=4096 or not all(map(positive,values)):
        raise ValueError('Supply raw positive frame intervals')
    duration=math.fsum(values)
    if not 2000<=duration<=15000:
        raise ValueError('Collect 2 to 15 seconds of visible play')
    return dict(device=sample['device'],samples=len(values),fps=1000*len(values)/duration,
                p95_ms=sorted(values)[math.ceil(.95*len(values))-1])


def summarize(report,sizes):
    data=report.get('performance')
    if not isinstance(data,dict) or set(data)!=set(VIEWS):
        raise ValueError('Require desktop and phone frame samples')
    results={view:measure(data[view],sizes[view]) for view in VIEWS}
    if results['phone']['device']=='desktop' or results['desktop']['device']!='desktop':
        raise ValueError('Label phone as emulated or physical and desktop as desktop')
    return results


def limits(args):
    targets={k:getattr(args,k,None) for k in ('min_fps','max_p95_ms') if getattr(args,k,None) is not None}
    if targets and (not getattr(args,'web_run',None) or not all(map(positive,targets.values()))):
        raise ValueError('Use positive performance targets with --web-run')
    return targets


def misses(results,targets):
    return [view for view,sample in results.items()
            if sample['fps']<targets.get('min_fps',0) or sample['p95_ms']>targets.get('max_p95_ms',60000)]
