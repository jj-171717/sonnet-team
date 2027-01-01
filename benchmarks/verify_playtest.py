"""Optional offline browser integration test for the blind ballot, using only fixtures."""
from pathlib import Path
import tempfile
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skill'))
import rematch


def require(condition,message):
    if not condition:
        raise AssertionError(message)


def make_round(root):
    for i in range(1,4):
        folder = root/str(i)
        folder.mkdir()
        for j,name in enumerate(('solo','team')):
            body = f'<button onclick="this.textContent=42">Start</button><p>Fixture {2*i+j}</p>'
            (folder/(name+'.html')).write_text(body,encoding='utf8')
    destination = root/'blind'
    rematch.prepare(root,destination)
    return destination


def play(page,touch):
    button = page.frame_locator('iframe').get_by_role('button')
    require(button.inner_text()=='Start','Expected a fresh game')
    button.tap() if touch else button.click()
    require(button.inner_text()=='42','Game input failed')
    page.locator('#reset').click()
    require(button.inner_text()=='Start','Restart failed')


def vote(page,pick,touch):
    require(page.locator('#vote').is_disabled(),'Vote available before trying both games')
    play(page,touch)
    page.locator('#b').click()
    play(page,touch)
    page.locator('#vote').click()
    require(page.evaluate('document.documentElement.scrollWidth <= innerWidth'),'Viewport overflow')
    for name,value in [('pick',pick),('a','yes'),('b','yes')]:
        page.locator(f'label:has(input[name="{name}"][value="{value}"])').click()
    page.locator('#factor').select_option('controls')
    page.locator('textarea').fill('Synthetic input for ballot validation')
    page.locator('#next').click()


def inspect_ballot(page,folder,key):
    with page.expect_download() as download:
        page.locator('#save').click()
    ballot = folder/'result.json'
    download.value.save_as(ballot)
    outcome = rematch.evaluate(key,rematch.read(ballot),None)
    require(outcome['team_wins']==2 and outcome['ties']==1,'Unexpected voting result')
    require(outcome['status']=='cost unknown','Unpriced fixture must not qualify')


def exercise(browser,folder,width,height):
    touch = width<600
    errors = []
    page = browser.new_page(viewport=dict(width=width,height=height),has_touch=touch,offline=True)
    page.set_default_timeout(5000)
    page.on('pageerror',lambda error: errors.append(str(error)))
    key = rematch.read(folder/'key.json')
    page.goto((folder/'play.html').as_uri())
    page.locator('#start').click()
    for pick in ['tie',*key['team'][1:]]:
        vote(page,pick,touch)
    inspect_ballot(page,folder,key)
    require(not errors,str(errors))
    page.close()
    print(f'Fixture ballot passed at {width} x {height}')


def run():
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as work, sync_playwright() as runtime:
        folder = make_round(Path(work).resolve())
        with runtime.chromium.launch() as browser:
            exercise(browser,folder,1366,800)
            exercise(browser,folder,360,740)


if __name__=='__main__':
    run()
