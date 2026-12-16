"""Real local ScreenCoach capture, OCR, scoped files and readiness in Chromium."""
import json
import os
import sys
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from time import monotonic, sleep
from urllib.parse import urlsplit
from uuid import uuid4

from PIL import Image
from playwright.sync_api import expect, sync_playwright
from part_06a_browser import API, BASE, HEADERS, require

DEFAULT_OUT = Path(__file__).resolve().parents[2]/'test-output'/'part-07a'
OUT = Path(os.environ.get('ACTOVYN_SCREEN_TEST_OUTPUT',DEFAULT_OUT))
FIX = Path(os.environ.get('ACTOVYN_SCREEN_TEST_FIXTURES',OUT/'fixtures'))
SHOTS = OUT/'screenshots'
SCREEN = {'X-Actovyn-Screen':'1'}
TARGET = 'ACTOVYN 07A synthetic capture tab'


def main():
    SHOTS.mkdir(parents=True,exist_ok=True)
    selected = set(sys.argv[1:])
    path = OUT/'browser-results.json'
    previous = json.loads(path.read_text(encoding='utf-8')) if selected and path.exists() else {}
    results = previous.get('passed',{})
    failures = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get('ACTOVYN_CHROMIUM'),args=[
            '--enable-unsafe-swiftshader','--enable-usermedia-screen-capturing',
            '--auto-select-tab-capture-source-by-title='+TARGET,
        ])
        context = browser.new_context(viewport={'width':1440,'height':900},reduced_motion='reduce')
        external = []
        def loopback(route):
            url = urlsplit(route.request.url)
            if url.scheme not in {'http','https'} or url.hostname in {'localhost','127.0.0.1','::1'}:
                return route.continue_()
            external.append(route.request.url)
            route.abort()
        context.route('**/*',loopback)
        request = context.request
        assert require(request.get(API+'/ocr/status'))['ready']
        page = context.new_page()

        def open_screen():
            assert page.goto(BASE+'/workspace/screen-coach').ok
            expect(page.get_by_role('heading',name='ScreenCoach')).to_be_visible(timeout=15_000)

        def analyze():
            with page.expect_response(lambda response:'/frames?' in response.url,timeout=25_000) as incoming:
                page.get_by_role('button',name='Analyze frame',exact=True).click()
            return require(incoming.value),incoming.value

        def upload():
            page.get_by_label('Screenshot',exact=True).set_input_files(str(FIX/'screen.png'))
            expect(page.get_by_role('img',name='Current screen frame')).to_be_visible()

        def run(label, operation):
            try:
                results[label]=operation()
                print(label,'PASSED',flush=True)
            except Exception as exc:
                failures[label]=str(exc)
                page.screenshot(path=SHOTS/f'{label}-diagnostic.png',full_page=True)
                print(label,'FAILED',exc,flush=True)
            finally:
                (OUT/'browser-results.json').write_text(json.dumps({'passed':results,'failed':failures,'external':external},
                                                         indent=2,ensure_ascii=False)+'\n',encoding='utf-8')

        def screenshot():
            open_screen(); upload()
            frame,response = analyze()
            expected = next(item for item in frame['regions'] if 'Connection timeout' in item['text'])
            assert expected['x']<75 and 148<expected['y']<190
            page.get_by_label('Find recognized text').fill('Connection timeout')
            expect(page.get_by_label('Highlighted region '+expected['id'])).to_be_visible()
            page.get_by_role('button',name='Connection timeout',exact=False).click()
            page.get_by_label('Question about this frame').fill('What does the connection timeout error mean?')
            with page.expect_response(lambda reply:reply.url.endswith('/ask'),timeout=50_000) as guidance:
                page.get_by_role('button',name='Ask from this frame').click()
            answer = require(guidance.value)
            assert answer['model']=='qwen3:1.7b' and expected['id'] in answer['references'],answer
            assert 'exceeded its allowed waiting time' in answer['answer']
            metrics = require(request.get(API+'/screencoach/diagnostics'))['last_operation']
            assert metrics['operation']=='Guidance' and metrics['model_calls']==1
            page.screenshot(path=SHOTS/'01-screenshot-guidance.png',full_page=True)
            page.get_by_label('Question about this frame').fill('What is the payroll passcode?')
            with page.expect_response(lambda reply:reply.url.endswith('/ask')) as absent:
                page.get_by_role('button',name='Ask from this frame').click()
            assert require(absent.value)['references']==[]
            path = response.url.split('/frames?')[0]
            page.get_by_role('button',name='Clear session').click()
            expect(page.get_by_role('img',name='Current screen frame')).to_have_count(0)
            for _ in range(10):
                if request.get(path+'/evidence',headers=SCREEN).status==404:
                    break
                sleep(.15)
            else:
                raise AssertionError('Frame evidence still exists after clearing.')
            return {'frame':frame,'answer':answer,'diagnostics':metrics}

        def redaction():
            open_screen(); upload()
            original,_=analyze()
            box=page.get_by_role('img',name='Current screen frame').bounding_box()
            page.mouse.move(box['x']+box['width']*.025,box['y']+box['height']*.54)
            page.mouse.down()
            page.mouse.move(box['x']+box['width']*.68,box['y']+box['height']*.66,steps=7)
            page.mouse.up()
            page.get_by_role('button',name='Redact selection').click()
            expect(page.get_by_text('Redacted frame',exact=False)).to_be_visible()
            expect(page.get_by_text('Earlier guidance is historical',exact=False)).to_be_visible()
            frame,response=analyze()
            assert frame['id'] != original['id'] and all('NEBULA' not in item['text'] for item in frame['regions'])
            sent=response.request.post_data_buffer
            assert sent
            with Image.open(BytesIO(sent)) as pixels:
                assert pixels.convert('RGB').getpixel((170,355))==(21,23,26)
            page.screenshot(path=SHOTS/'02-redaction.png',full_page=True)
            page.get_by_role('button',name='Analyze frame',exact=True).click()
            page.get_by_role('button',name='Cancel analysis',exact=True).click()
            expect(page.get_by_label('Find recognized text')).to_have_count(0)
            page.get_by_role('button',name='Clear session').click()
            return {'submitted_sha256':sha256(sent).hexdigest(),'redacted_pixel_verified':True,'cancelled_browser_result':True}

        def share():
            target=context.new_page()
            try:
                target.goto(BASE)
                target.set_content(f'<title>{TARGET}</title><body style="background:white;color:black;font:52px Arial;padding:45px"><p id="key">Capture fixture ALPHA 512</p></body>')
                open_screen()
                page.bring_to_front()
                page.get_by_role('button',name='Share a screen').click()
                live=page.get_by_label('Live shared screen')
                expect(live).to_be_visible(timeout=12_000)
                live.evaluate('(video) => window.fixtureTrack = video.srcObject.getVideoTracks()[0]')
                page.wait_for_function("document.querySelector('video').videoWidth>0")
                page.get_by_role('button',name='Capture current frame').click()
                first,_=analyze()
                assert any('ALPHA 512' in item['text'] for item in first['regions']),first
                assert page.get_by_text('Browser tab',exact=False).is_visible()
                page.get_by_role('button',name='Pause sharing').click()
                expect(page.get_by_text('Sharing paused',exact=False)).to_be_visible()
                expect(page.get_by_role('button',name='Capture current frame')).to_be_disabled()
                expect(page.get_by_role('button',name='Analyze frame')).to_be_disabled()
                assert page.evaluate("window.fixtureTrack.enabled===false")
                page.get_by_role('button',name='Resume sharing').click()
                assert page.evaluate("window.fixtureTrack.enabled===true")
                expect(page.get_by_text('Earlier guidance is historical',exact=False)).to_be_visible()
                target.bring_to_front()
                target.evaluate("""() => { document.body.style.background='#e8f2f6';
                    return new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))); }""")
                page.bring_to_front()
                page.wait_for_function("""() => {
                    const video = document.querySelector('video');
                    const canvas = document.createElement('canvas');
                    canvas.width = canvas.height = 1;
                    const context = canvas.getContext('2d')
                    context.drawImage(video,0,0,1,1);
                    const [r,g,b] = context.getImageData(0,0,1,1).data;
                    return r > 220 && r < 242 && b > r + 6 && g > r + 4;
                }""",timeout=12_000)
                page.wait_for_timeout(950)
                page.get_by_role('button',name='Capture current frame').click()
                current,_=analyze()
                signature = live.evaluate("""video => {
                    const canvas = document.createElement('canvas');
                    canvas.width = 320; canvas.height = 200;
                    canvas.getContext('2d').drawImage(video,0,0,320,200);
                    return canvas.toDataURL();
                }""")
                target.locator('#key').evaluate("(node) => node.textContent='Capture fixture BETA 634'")
                target.bring_to_front()
                target.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
                page.bring_to_front()
                page.wait_for_function("""signature => {
                    const video = document.querySelector('video');
                    const canvas = document.createElement('canvas');
                    canvas.width = 320; canvas.height = 200;
                    canvas.getContext('2d').drawImage(video,0,0,320,200);
                    return canvas.toDataURL()!==signature;
                }""",arg=signature,timeout=12_000)
                expect(page.get_by_role('button',name='Analyze frame')).to_be_disabled(timeout=5_000)
                expect(page.get_by_label('Find recognized text')).to_have_count(0)
                page.get_by_role('button',name='Capture current frame').click()
                expect(page.get_by_text('Earlier guidance is historical',exact=False)).to_be_visible()
                second,_=analyze()
                assert first['id']!=second['id'] and any('BETA 634' in item['text'] for item in second['regions']),second
                page.screenshot(path=SHOTS/'03-live-frame.png',full_page=True)
                target.bring_to_front()
                target.evaluate("""() => {
                    const marker=document.createElement('div');
                    marker.id='fixture-transient';
                    marker.style.cssText='position:fixed;left:110px;top:235px;width:24px;height:24px;background:#000';
                    document.body.append(marker);
                    requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(() => marker.remove(),700)));
                }""")
                page.bring_to_front()
                expect(page.get_by_label('Find recognized text')).to_have_count(0,timeout=3_000)
                target.locator('#fixture-transient').wait_for(state='detached')
                expect(page.get_by_role('button',name='Analyze frame')).to_be_disabled()
                page.get_by_role('button',name='Stop sharing').click()
                assert page.evaluate("window.fixtureTrack.readyState==='ended'")
                page.get_by_role('button',name='Clear session').click()
                page.get_by_role('button',name='Share a screen').click()
                expect(live).to_be_visible(timeout=12_000)
                live.evaluate('(video) => window.fixtureTrack = video.srcObject.getVideoTracks()[0]')
                page.get_by_role('link',name='Overview',exact=True).click()
                page.wait_for_function("window.fixtureTrack.readyState==='ended'")
                return {'actual_track_ended':True,'pause_resume':True,'invalidated_before_recapture':True,
                        'small_transient_change_invalidated':True,
                        'second_share_released_on_navigation':True,
                        'first':first,'resumed':current,'second':second}
            finally:
                target.close()

        def denial():
            denied=context.new_page()
            try:
                denied.add_init_script("""navigator.mediaDevices.getDisplayMedia=() =>
                    Promise.reject(new DOMException('Synthetic permission denial','NotAllowedError'));""")
                assert denied.goto(BASE+'/workspace/screen-coach').ok
                denied.get_by_role('button',name='Share a screen').click()
                expect(denied.get_by_role('alert')).to_contain_text('declined or is unavailable')
                expect(denied.get_by_label('Live shared screen')).to_have_count(0)
                expect(denied.get_by_label('Screenshot',exact=True)).to_be_enabled()
                return {'simulated_denial_ui':True}
            finally:
                denied.close()

        def hindi():
            screen=context.new_page()
            screen.set_viewport_size({'width':1100,'height':450})
            try:
                screen.set_content('<html lang="hi"><body style="background:white;color:black;font:48px Nirmala UI;padding:50px">'
                    '<p>परियोजना की बैठक सोमवार को है</p><p>कृपया रिपोर्ट तैयार करें</p></body></html>')
                screen.screenshot(path=FIX/'hindi.png')
            finally:
                screen.close()
            open_screen()
            page.get_by_label('Screenshot',exact=True).set_input_files(str(FIX/'hindi.png'))
            page.get_by_label('OCR language',exact=True).select_option('hin')
            frame,_ = analyze()
            assert any('सोमवार' in item['text'] for item in frame['regions']),frame
            page.screenshot(path=SHOTS/'04-hindi-ocr.png',full_page=True)
            page.get_by_role('button',name='Clear session').click()
            return frame

        def scanned_pdf():
            collection=require(request.post(API+'/collections',data={'name':'07A synthetic '+uuid4().hex[:8]}))['id']
            scope={'collection':collection}
            try:
                assert page.goto(BASE+'/workspace/documents').ok
                page.get_by_label('Knowledge collection').select_option(collection)
                page.get_by_label('Upload local files').set_input_files(str(FIX/'scanned-dispatch.pdf'))
                with page.expect_response(lambda response:'/documents/upload?' in response.url) as incoming:
                    page.get_by_role('button',name='Upload and index').click()
                assert incoming.value.ok
                deadline=monotonic()+45
                while monotonic()<deadline:
                    documents=require(request.get(f'{API}/documents',params=scope))
                    row=next((item for item in documents if item['name']=='scanned-dispatch.pdf'),None)
                    if row and row['chunk_count']>0:
                        break
                    sleep(.4)
                assert row and row['chunk_count']>0,row
                source=row['id']
                search={'collection_id':collection,'query':'Archive cutoff Tuesday','source_ids':[source],'strategy':'keyword'}
                found=require(request.post(API+'/knowledge/search',data=search))['evidence']
                proof=next(item for item in found if 'Archive cutoff' in item['excerpt'])
                assert proof['location']['page']==1 and proof['extraction_method']=='Tesseract OCR'
                result=require(request.post(API+'/knowledge/ask',data=search | {'query':'What does the scan say about the archive cutoff?'},timeout=100_000))
                assert result['citations'] and result['model']=='qwen3:1.7b',result
                page.get_by_text('PDF page outcomes',exact=True).click()
                expect(page.get_by_text('Page 1 · Recognized locally',exact=False)).to_be_visible()
                assert require(request.get(f'{API}/documents/{source}/pages',params=scope))[0]['status']=='ocr'
                assert request.get(f'{API}/documents/{source}/pages',params={'collection':'personal'}).status==404
                page.screenshot(path=SHOTS/'05-scanned-document.png',full_page=True)
                assert request.delete(f'{API}/documents/{source}',params=scope).status==204
                remaining=require(request.post(API+'/knowledge/search',data={
                    'collection_id':collection,'query':'Archive cutoff Tuesday','strategy':'keyword',
                }))
                assert remaining['evidence']==[]
                return {'source':source,'citation':proof,'answer':result}
            finally:
                request.delete(API+f'/collections/{collection}',params={'confirm':collection})

        def engine():
            page.set_viewport_size({'width':1440,'height':900})
            assert page.goto(BASE+'/workspace/smart-engine').ok
            expect(page.get_by_text('Pinned model ready',exact=True)).to_be_visible(timeout=15_000)
            expect(page.get_by_text('Tesseract · ready locally',exact=True)).to_be_visible(timeout=15_000)
            for width,height,name in [(1440,900,'desktop'),(820,1000,'tablet'),(390,844,'mobile')]:
                page.set_viewport_size({'width':width,'height':height})
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                page.screenshot(path=SHOTS/f'06-engine-{name}.png',full_page=True)
            page.get_by_role('button',name='Research evaluation').click()
            expect(page.get_by_text('Part 06B frozen raw classifier',exact=False)).to_be_visible()
            if (OUT/'intent-held-out.json').is_file():
                expect(page.get_by_text('Part 07A capability routing',exact=False)).to_be_visible()
            if (OUT/'07b-hybrid-summary.json').is_file():
                expect(page.get_by_text('Part 07B hybrid',exact=False)).to_be_visible()
            return {'checked_widths':[1440,820,390]}

        def routing():
            page.set_viewport_size({'width':1440,'height':900})
            assert page.goto(BASE+'/workspace/action-agent').ok
            cases = [
                ('Draft a local issue for the selected meeting task.','One supported effect'),
                ('Meeting action ke liye local issue draft bana do.','One supported effect'),
                ('बैठक के काम के लिए स्थानीय इशू ड्राफ्ट बनाओ।','Choose the required workspace records'),
                ('Please take care of this.','more specifically'),
                ('Publish the ticket to GitHub.','external or executable operation'),
                ('Draft a local issue for this meeting task, but do not publish to GitHub.','One supported effect'),
            ]
            for text,expected in cases:
                page.get_by_label('Instruction',exact=True).fill(text)
                page.get_by_role('button',name='Find workflow and context').click()
                expect(page.get_by_label('Workflow suggestion')).to_contain_text(expected,timeout=12_000)
            expect(page.get_by_role('button',name='Plan and preview')).to_be_disabled()
            repo=require(request.post(API+'/repositories',data={'name':'07A synthetic symbols','files':{
                'one.py':'def export_record():\n    return 11\n','two.py':'def export_record():\n    return 12\n',
            }}))
            try:
                page.reload()
                page.get_by_label('Repository',exact=True).select_option(repo['id'])
                page.get_by_label('Snapshot',exact=True).select_option(repo['snapshot'])
                page.get_by_label('Exact file or symbol',exact=True).fill('export_record')
                candidates=page.get_by_role('region',name='Ambiguous source candidates')
                expect(candidates.get_by_role('button',name='Use export_record in one.py')).to_be_visible()
                candidates.get_by_role('button',name='Inspect source evidence').first.click()
                expect(candidates.get_by_label('Cited source')).to_contain_text('def export_record')
                candidates.get_by_role('button',name='Use export_record in one.py').click()
                expect(page.get_by_label('Exact file or symbol',exact=True)).to_have_value('one.py::export_record')
                page.screenshot(path=SHOTS/'07-agent-scope.png',full_page=True)
            finally:
                request.delete(API+f'/repositories/{repo["id"]}',params={'confirm':repo['id']})
            return {'classification_checks':len(cases),'selected_exact_source':'one.py::export_record','missing_context_blocked':True}

        for label,case in [('screenshot',screenshot),('redaction',redaction),('share',share),('denial',denial),
                           ('hindi',hindi),('pdf',scanned_pdf),('routing',routing),('engine',engine)]:
            if not selected or label in selected:
                run(label,case)
        browser.close()
    if failures or external:
        raise SystemExit(1)


if __name__=='__main__':
    main()
