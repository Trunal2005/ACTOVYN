"""Exercise the real imported-frame OCR and local guidance without screen sharing."""
import json
from pathlib import Path
from time import perf_counter
from playwright.sync_api import expect,sync_playwright


def main():
    base='http://127.0.0.1:8021';out=Path('../../part-21/screen');out.mkdir(exist_ok=True)
    report={}
    with sync_playwright() as play:
        browser=play.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe')
        page=browser.new_page(viewport={'width':1440,'height':900},reduced_motion='reduce')
        page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
        try:
            page.goto(base+'/workspace/screen-coach');page.get_by_label('Screenshot',exact=True).set_input_files('demo/fixtures/synthetic-screen.png')
            expect(page.get_by_role('img',name='Current screen frame')).to_be_visible()
            start=perf_counter()
            with page.expect_response(lambda r:'/frames?' in r.url,timeout=45000) as uploaded:
                page.get_by_role('button',name='Analyze frame',exact=True).click()
            assert uploaded.value.ok;frame=uploaded.value.json();report['ocrSeconds']=perf_counter()-start
            expected=next(item for item in frame['regions'] if 'Connection timeout' in item['text'])
            page.get_by_label('Question about this frame').fill('What does the Connection timeout error mean?')
            start=perf_counter()
            with page.expect_response(lambda r:r.url.endswith('/ask'),timeout=90000) as guidance:
                page.get_by_role('button',name='Ask from this frame').click()
            assert guidance.value.ok;answer=guidance.value.json();report['guidanceSeconds']=perf_counter()-start
            report['expectedReference']=expected['id'] in answer['references'];report['ocrRegions']=len(frame['regions']);report['answer']=answer['answer']
            page.screenshot(path=out/'grounded-guidance.png')
            page.get_by_role('button',name='Clear session').click();expect(page.get_by_role('img',name='Current screen frame')).to_have_count(0)
            report['cleared']=True
        except Exception as exc:report['failure']=str(exc)
        finally:browser.close();(out/'results.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(report)


if __name__=='__main__':main()
