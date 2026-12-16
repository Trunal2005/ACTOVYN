"""Run the native OCR and audio workflow through the actual Part 12 UI."""
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from playwright.sync_api import expect,sync_playwright
from part_09_browser import API,BACKEND,BASE,require

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'test-output/part-12'


def main():
    (OUT/'after').mkdir(parents=True,exist_ok=True)
    observed={}
    external=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ['ACTOVYN_CHROMIUM'],args=['--enable-unsafe-swiftshader'])
        context=browser.new_context(viewport={'width':1440,'height':940},reduced_motion='reduce')
        def intercept(route):
            url=urlsplit(route.request.url)
            if url.scheme in ('http','https') and url.hostname not in ('127.0.0.1','localhost'):
                external.append(url.hostname)
                route.abort()
            elif url.path.startswith('/api/'):
                path=url.path+('?' + url.query if url.query else '')
                route.fulfill(response=route.fetch(url=BACKEND+path,timeout=100_000,max_redirects=0))
            else:
                route.continue_()
        context.route('**/*',intercept)
        page=context.new_page()
        try:
            page.goto(BASE+'/workspace/screen-coach')
            fixture=ROOT/'demo/fixtures/synthetic-screen.png'
            page.get_by_label('Screenshot',exact=True).set_input_files(str(fixture))
            expect(page.get_by_role('img',name='Current screen frame')).to_be_visible()
            with page.expect_response(lambda reply:'/frames?' in reply.url,timeout=40000) as captured:
                page.get_by_role('button',name='Analyze frame',exact=True).click()
            frame=require(captured.value)
            assert any('Connection timeout' in item['text'] for item in frame['regions'])
            page.screenshot(path=OUT/'after'/'screen-ocr-result.png',full_page=True)
            page.get_by_role('button',name='Clear session').click()
            expect(page.get_by_role('img',name='Current screen frame')).to_have_count(0)
            observed['native_ocr']={'regions':len(frame['regions']),'expected_text_verified':True,'cleared':True}

            audio = os.getenv('ACTOVYN_TEST_AUDIO')
            if not audio:
                observed['native_speech'] = {'status':'not run','reason':'Set ACTOVYN_TEST_AUDIO to a local synthetic English WAV containing invoice.'}
                assert not external
                return
            api=context.request
            scope=require(api.post(API+'/collections',data={'name':'Part 12 speech '+uuid4().hex[:8]}))['id']
            page.goto(BASE+'/workspace/meeting-flow')
            page.get_by_label('Meeting collection').select_option(scope)
            page.get_by_label('Meeting title').fill('Part 12 synthetic audio review')
            page.get_by_label('Audio file').set_input_files(audio)
            page.get_by_label('Speech language').select_option('en')
            with page.expect_response(lambda reply:'/meetings/audio?' in reply.url) as uploaded:
                page.get_by_role('button',name='Save meeting').click()
            require(uploaded.value)
            meeting_id=page.get_by_label('Meeting history').input_value()
            with page.expect_response(lambda reply:'/transcribe?' in reply.url,timeout=100000) as spoken:
                page.get_by_role('button',name='Transcribe locally').click()
            require(spoken.value)
            expect(page.locator('.meeting-transcript')).to_contain_text('invoice')
            detail=require(api.get(API+'/meetings/'+meeting_id,params={'collection':scope}))
            assert detail['speech_config']['reported_language']=='en' and detail['reviewed_at'] is None
            assert detail['segments'][0]['end_ms']>detail['segments'][0]['start_ms']
            page.screenshot(path=OUT/'after'/'meeting-transcript.png',full_page=True)
            observed['native_speech']={'segments':len(detail['segments']),'reported_language':'en','awaits_review':True}
            assert not external
        finally:
            observed['external_requests']=external
            (OUT/'media-regression.json').write_text(json.dumps(observed,indent=2),encoding='utf-8')
            page.wait_for_timeout(350)
            context.unroute_all(behavior='wait')
            browser.close()


if __name__=='__main__':
    main()
