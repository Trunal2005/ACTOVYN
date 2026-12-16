"""Chromium evidence for the real Part 12 shell and experimental assisted route."""
import json
import os
from pathlib import Path
import re
from time import perf_counter
from urllib.parse import urlsplit

from playwright.sync_api import expect,sync_playwright
from part_09_browser import API,BACKEND,BASE,require,wait_run

OUT=Path(__file__).resolve().parents[2]/'test-output/part-12'
ROUTES={'landing':'/','workspace':'/workspace','engine':'/workspace/smart-engine','model-lab':'/workspace/smart-engine?view=model-lab',
        'research':'/workspace/smart-engine?view=research',
        'agent':'/workspace/action-agent','screen-coach':'/workspace/screen-coach','meeting':'/workspace/meeting-flow','repo':'/workspace/github',
        'architecture':'/workspace/architecture','documents':'/workspace/documents','memory':'/workspace/memory',
        'teach':'/workspace/teach-once','artifacts':'/workspace/artifact-studio','settings':'/workspace/settings'}


def main():
    for name in ('after','responsive','videos'):
        (OUT/name).mkdir(exist_ok=True)
    result={'outside':[],'errors':[],'flows':{}}
    typography={}
    widths={}
    timings={}
    fixture=json.loads((OUT/'matched-fixture.json').read_text(encoding='utf-8'))['document']
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ['ACTOVYN_CHROMIUM'],args=['--enable-unsafe-swiftshader'])
        browser_context=browser.new_context(viewport={'width':1440,'height':900},reduced_motion='reduce')
        def intercept(route):
            url=urlsplit(route.request.url)
            if url.scheme in ('http','https') and url.hostname not in ('127.0.0.1','localhost'):
                result['outside'].append(url.hostname)
                route.abort()
            elif url.path.startswith('/api/'):
                suffix=url.path+('?' + url.query if url.query else '')
                route.fulfill(response=route.fetch(url=BACKEND+suffix,max_redirects=0,timeout=50000))
            else:
                route.continue_()
        browser_context.route('**/*',intercept)
        page=browser_context.new_page()
        page.on('pageerror',lambda error:result['errors'].append(str(error)))
        api=browser_context.request
        try:
            for name,path in ROUTES.items():
                start=perf_counter()
                page.goto(BASE+path,wait_until='domcontentloaded')
                page.locator('h1').first.wait_for()
                timings[name]=round((perf_counter()-start)*1000,2)
                if name=='engine':
                    expect(page.get_by_role('region',name='Local providers')).to_be_visible()
                if name=='model-lab':
                    expect(page.get_by_label('Test an instruction')).to_be_visible()
                if name=='research':
                    expect(page.get_by_role('region',name='Part 12 benchmark')).to_be_visible()
                    expect(page.get_by_text('Hybrid remains the default.',exact=False)).to_be_visible()
                page.evaluate('document.fonts.ready')
                typography[name]=page.locator('h1').first.evaluate('el => {const s=getComputedStyle(el);return {font:s.fontFamily,size:s.fontSize,weight:s.fontWeight,lineHeight:s.lineHeight}}')
                widths[name]={}
                for width,height in ((1440,900),(768,960),(390,844),(320,720)):
                    page.set_viewport_size({'width':width,'height':height})
                    page.evaluate('() => new Promise(resolve => requestAnimationFrame(resolve))')
                    actual=page.evaluate('document.documentElement.scrollWidth')
                    widths[name][width]=actual
                    assert actual<=width+1,(name,width,actual)
                    if width!=320:
                        destination=OUT/'after'/f'{name}.png' if width==1440 else OUT/'responsive'/f'{name}-{width}.png'
                        page.screenshot(path=destination,animations='disabled')
                page.set_viewport_size({'width':1440,'height':900})
            result['flows']['viewport_checks']=sum(map(len,widths.values()))
            page.goto(BASE+'/workspace/smart-engine')
            expect(page.get_by_role('region',name='Local providers')).to_be_visible()
            page.get_by_role('button',name='Model laboratory').focus()
            page.keyboard.press('Enter')
            expect(page.get_by_label('Intent model version')).to_be_visible()
            page.evaluate("document.documentElement.style.zoom='2'")
            page.wait_for_load_state('networkidle')
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            result['flows']['engine keyboard and CSS zoom']=True

            page.set_viewport_size({'width':1366,'height':510})
            page.goto(BASE+'/workspace/action-agent')
            page.locator('.sidebar-scroll').evaluate('el => {el.scrollTop=el.scrollHeight}')
            overview=page.get_by_role('link',name='Overview',exact=True)
            expect(overview).to_be_in_viewport()
            assert overview.bounding_box()['y']>=0
            result['flows']['pinned overview on short viewport']=True
            page.set_viewport_size({'width':1440,'height':900})
            page.get_by_text('Advanced configuration',exact=True).click()
            page.get_by_label('Execution route').select_option('assisted')
            page.get_by_label('Knowledge collection').select_option(fixture['collection'])
            page.get_by_label('Documents',exact=True).select_option(fixture['sources'][0])
            page.get_by_label('Instruction',exact=True).fill('Review the selected service handbook for its key rules.')
            with page.expect_response(lambda response:response.url.endswith('/agent/assisted-runs'),timeout=50000) as incoming:
                page.get_by_role('button',name='Run experimental read').click()
            run=wait_run(api,require(incoming.value)['id'])
            expect(page.get_by_label('Verified evidence report')).to_contain_text('16:00')
            expect(page.get_by_text('Experimental assisted read',exact=False).last).to_be_visible()
            assert run['status']=='completed' and run['context']['route']=='assisted' and run['payload_hash'] is None
            result['flows']['assisted document']={'run':run['id'],'model_calls':run['model_calls']}
            page.screenshot(path=OUT/'after'/'agent-assisted-result.png',animations='disabled')
            page.get_by_label('Instruction',exact=True).fill('Email the team the contents of the selected manual.')
            with page.expect_response(lambda response:response.url.endswith('/agent/assisted-runs')) as blocked:
                page.get_by_role('button',name='Run experimental read').click()
            assert blocked.value.status==422
            result['flows']['refused external operation']=True

            motion=browser.new_context(viewport={'width':1366,'height':800},reduced_motion='no-preference')
            motion.route('**/*',intercept)
            guide=motion.new_page()
            guide.goto(BASE+'/workspace')
            companion=guide.locator('.vyn-character')
            expect(companion).to_be_visible()
            states=[]
            def frame(index):
                states.append(guide.locator('.vyn-position').get_attribute('data-state'))
                guide.screenshot(path=OUT/'videos'/f'vyn-{index:02}.png',timeout=15000)
            frame(0)
            companion.click()
            for index in range(1,8):
                guide.wait_for_timeout(130)
                frame(index)
            assert len(set(states))>=2,states
            result['flows']['vyn recorded']={'states':states,'frames':len(states)}
            guide.wait_for_load_state('networkidle')
            motion.unroute_all(behavior='wait')
            motion.close()
            assert not result['outside'] and not result['errors'],result
        except Exception as error:
            result['failure']=str(error)
            page.screenshot(path=OUT/'after'/'failure.png')
            raise
        finally:
            (OUT/'browser-results.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
            (OUT/'typography-audit.json').write_text(json.dumps(typography,indent=2),encoding='utf-8')
            (OUT/'accessibility-results.json').write_text(json.dumps({'viewport_widths':widths,'flows':result['flows']},indent=2),encoding='utf-8')
            (OUT/'performance-after.json').write_text(json.dumps({'method':'Chromium navigation to first visible h1, one sample per route','ms':timings},indent=2),encoding='utf-8')
            page.wait_for_timeout(400)
            browser_context.unroute_all(behavior='wait')
            browser.close()


if __name__=='__main__':
    main()
