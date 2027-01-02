"""Optional offline Chromium smoke test with real viewport screenshots and frame timings."""
import json
from pathlib import Path
import sys
import tempfile
from playwright.sync_api import sync_playwright

SKILL=Path(__file__).resolve().parents[1]/'skill'
sys.path.insert(0,str(SKILL))
import principal
import rendercheck

PAGE = """<meta name="viewport" content="width=device-width, initial-scale=1">
<button>Start</button><progress max="100"></progress>
<script>
const bar = document.querySelector("progress");
function step(t) { bar.value = t % 1000 / 10; requestAnimationFrame(step); }
document.querySelector("button").onclick = () => requestAnimationFrame(step);
</script>"""


def capture(browser,folder,view,width,height):
    mobile=view=='phone'
    page=browser.new_page(viewport=dict(width=width,height=height),has_touch=mobile,is_mobile=mobile)
    page.set_content(PAGE)
    button=page.get_by_role('button')
    button.tap() if mobile else button.click()
    device='emulated' if mobile else 'desktop'
    sample=page.evaluate((SKILL/'frame_sample.js').read_text(),dict(device=device,action='progress'))
    path=folder/(view+'.png')
    page.screenshot(path=str(path),scale='css')
    page.close()
    return str(path),sample


def run(browser,folder):
    report=dict(frames={},performance={},challenge='fixture',visual={k:'fixture' for k in principal.VISUAL})
    for view,width,height in [('desktop',1366,800),('phone',360,740)]:
        path,sample=capture(browser,folder,view,width,height)
        report['frames'][view]=path
        report['performance'][view]=sample
    return rendercheck.summarize(report,principal.visual(report))


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        browser=pw.chromium.launch()
        print(json.dumps(run(browser,Path(folder))))
        browser.close()
