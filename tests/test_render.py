"""Offline screenshot and callback timing checks. No browser performance claims."""
from io import BytesIO
import unittest
from PIL import Image
import rendercheck
from tests import test_new_game


def picture(size=(360,740),blank=False,fmt='PNG'):
    image=Image.new('RGB',size,'black')
    if not blank:
        image.paste('orange',(0,0,180,180))
    buf=BytesIO()
    image.save(buf,format=fmt)
    return buf.getvalue()


class RenderTests(unittest.TestCase):
    def test_decode(self):
        for fmt in ['PNG','JPEG']:
            data=picture(fmt=fmt)
            self.assertEqual(rendercheck.pixels(data,'phone'),[360,740])
            with self.assertRaises(ValueError):
                rendercheck.pixels(data[:100],'phone')

    def test_bad_evidence(self):
        for data in (b'\x89PNG\r\n\x1a\n'+b'a'*80,picture(blank=True),picture((1366,800))):
            with self.assertRaises(ValueError):
                rendercheck.pixels(data,'phone')

    def test_p95_and_average(self):
        data=dict(device='emulated',action='drive',viewport=[360,740],frame_ms=[10]*187+[50]*13)
        m=rendercheck.measure(data,[360,740])
        self.assertAlmostEqual(m['fps'],200000/2520)
        self.assertEqual(m['p95_ms'],50)

    def test_invalid_timing(self):
        data=dict(device='emulated',action='drive',viewport=[360,740],frame_ms=[20]*120)
        for override in [dict(frame_ms=[20]*21),dict(frame_ms=[True]*2000),dict(viewport=[740,360]),
                         dict(frame_ms=[float('nan')]*99),dict(frame_ms=[-1]*24),dict(action='')]:
            with self.assertRaises(ValueError):
                rendercheck.measure(dict(data,**override),[360,740])

    def test_approval_cannot_override_performance(self):
        case=test_new_game.EmptyProjectTests()
        case.setUp()
        self.addCleanup(case.doCleanups)
        row=case.play_fixture(b'<canvas></canvas>')
        row['performance']['phone']['frame_ms']=[40]*70
        state=case.checked(row,failed=True,targets=('--min-fps','30','--max-p95-ms','35'))
        entry=state['history'][-1]
        self.assertEqual(entry['performance']['phone']['fps'],25)
        self.assertEqual(entry['tests'][-1]['name'],'performance')
        self.assertEqual(entry['error'],'Missed timing target on phone')
        self.assertEqual(case.verify_row(row),'budget-stop')
        self.assertEqual(case.plan('--failures','1','--play-report','.git/report')['decision'],'dispatch')
        (case.root/'index.html').write_bytes(b'<canvas id="repair"></canvas>')
        import hashlib
        row.update(sha256=hashlib.sha256((case.root/'index.html').read_bytes()).hexdigest(),reviewer='fresh')
        row['performance']['phone']['frame_ms']=[20]*120
        self.assertEqual(case.checked(row,start=False)['status'],'accepted')
        self.assertEqual(case.verify_row(row),'budget-stop')
        import json
        result=case.command('loop.py','release','a','.git/review','--learn','index.html')
        self.assertEqual(json.loads(result)['learned'],'timing')
        self.assertEqual(case.verify_row(row),'complete')

    def test_missing_sample(self):
        with self.assertRaises(ValueError):
            rendercheck.summarize({},{})

    def test_invalid_targets(self):
        from argparse import Namespace
        for value in (0,-1,float('inf'),float('nan')):
            with self.assertRaises(ValueError):
                rendercheck.limits(Namespace(web_run='game',min_fps=value))
