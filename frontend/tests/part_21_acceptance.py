"""Actual browser navigation, reflow, offline assets, live AVE and synthetic captures."""
import argparse
import json
from pathlib import Path
from time import perf_counter
from urllib.parse import urlsplit

from playwright.sync_api import expect,sync_playwright
from part_18_model_lab import capture


ROUTES={'landing':'/','workspace':'/workspace','action-agent':'/workspace/action-agent','meeting-flow':'/workspace/meeting-flow','screen-coach':'/workspace/screen-coach','artifact-studio':'/workspace/artifact-studio','model-lab':'/workspace/smart-engine?view=model-lab','documents':'/workspace/documents','architecture':'/workspace/architecture','demo':'/demo'}


def main(base,out,shots,browser_path):
    out.mkdir(parents=True,exist_ok=True); shots.mkdir(parents=True,exist_ok=True)
    results={};outside=[];errors=[]
    with sync_playwright() as play:
        browser=play.chromium.launch(executable_path=browser_path,args=['--enable-unsafe-swiftshader'])
        page=browser.new_page(viewport={'width':1440,'height':1000},reduced_motion='reduce')
        def local_only(route):
            if urlsplit(route.request.url).netloc == urlsplit(base).netloc:route.continue_()
            else:outside.append(urlsplit(route.request.url).netloc);route.abort()
        page.route('**/*',local_only);page.on('pageerror',lambda error:errors.append(str(error)))
        for name,path in ROUTES.items():
            page.set_viewport_size({'width':1440,'height':1000});start=perf_counter()
            response=page.goto(base+path,wait_until='domcontentloaded');assert response and response.ok
            page.locator('h1').first.wait_for();page.evaluate('document.fonts.ready')
            elapsed=(perf_counter()-start)*1000
            if name in ('landing','workspace','action-agent','meeting-flow','screen-coach','artifact-studio','model-lab'):
                page.wait_for_timeout(700);capture(page,shots/f'part21-{name}.webp')
            widths={}
            for width in (768,390,320):
                page.set_viewport_size({'width':width,'height':720});page.wait_for_timeout(150)
                widths[str(width)]=page.evaluate('document.documentElement.scrollWidth')
            results[name]={'navigateMs':elapsed,'widths':widths,'reflowPass':all(v<=int(k)+1 for k,v in widths.items())}
        page.set_viewport_size({'width':1440,'height':1000});page.goto(base+'/workspace')
        expect(page.get_by_role('button',name='Search workspace')).to_be_visible()
        page.wait_for_timeout(350)
        page.keyboard.press('Control+k');dialog=page.get_by_role('dialog',name='Search workspace');expect(dialog).to_be_visible()
        focus=dialog.evaluate('node=>node.contains(document.activeElement)');page.keyboard.press('Escape');expect(dialog).to_have_count(0)
        page.goto(base+ROUTES['model-lab']);panel=page.get_by_test_id('ave-lab');panel.locator('summary').click()
        with page.expect_response(lambda r:r.url.endswith('/api/v1/ave/verify')) as reply:
            panel.get_by_role('button',name='Verify evidence').click()
        assert reply.value.ok
        live=reply.value.json();expect(panel.get_by_text('Model prediction',exact=False)).to_be_visible()
        capture(panel,shots/'part21-model-lab.webp')
        report={'routes':results,'focusInDialog':focus,'escapeDismisses':True,'liveAve':live,'externalRequests':outside,'pageErrors':errors}
        (out/'browser-navigation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        browser.close();print(json.dumps(report))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--base',default='http://127.0.0.1:8021');parser.add_argument('--out',type=Path,required=True);parser.add_argument('--shots',type=Path,required=True);parser.add_argument('--browser',required=True)
    args=parser.parse_args();main(args.base,args.out,args.shots,args.browser)
