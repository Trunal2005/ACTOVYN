"""Real offline MeetingFlow workflow using original synthetic speech and source."""
import os
import json
from pathlib import Path
from time import perf_counter
from urllib.parse import urlsplit
from uuid import uuid4

from playwright.sync_api import expect,sync_playwright

ROOT=Path(__file__).resolve().parents[2]/'test-output'/'part-05'
BASE='http://localhost:5173'
API='http://127.0.0.1:8000/api/v1'


def main(screenshots=None):
    screenshots=screenshots or ROOT.parent/'part-05b'/'screenshots'
    screenshots.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch(executable_path=os.getenv('ACTOVYN_CHROMIUM'),args=[
            '--enable-unsafe-swiftshader','--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream'])
        context=browser.new_context(viewport={'width':1440,'height':900},reduced_motion='reduce')
        external=[]
        def local_only(route):
            if urlsplit(route.request.url).hostname in {'localhost','127.0.0.1','::1'}:
                return route.continue_()
            external.append(route.request.url)
            route.abort()
        context.route('**/*',local_only)
        name=f'MeetingFlow smoke {uuid4().hex[:6]}'
        collection=context.request.post(f'{API}/collections',data={'name':name}).json()['id']
        repo=context.request.post(f'{API}/repositories',data={'name':name,'files':{'invoice.py':'def send_invoice():\n    return "Ready to send"\n'}}).json()
        try:
            page=context.new_page()
            assert page.goto(BASE+'/workspace/meeting-flow').ok
            expect(page.get_by_role('heading',name='MeetingFlow')).to_be_visible()
            assert context.request.get(f'{API}/speech/status').json()['ready']
            with page.expect_response(lambda response: f'/meetings?collection={collection}' in response.url) as collection_loaded:
                page.get_by_label('Meeting collection').select_option(collection)
            assert collection_loaded.value.ok
            page.get_by_role('button',name='Record microphone').click()
            expect(page.get_by_text('Microphone recording',exact=True)).to_be_visible(timeout=12_000)
            page.get_by_role('button',name='Stop recording').click()
            expect(page.get_by_text('Recording selected',exact=False)).to_be_visible()
            page.get_by_label('Meeting title').fill('Invoice review')
            page.get_by_label('Audio file').set_input_files(str(ROOT/'fixtures'/'english.wav'))
            page.get_by_label('Speech language').select_option('en')
            with page.expect_response(lambda response: '/meetings/audio?' in response.url) as saved_audio:
                page.get_by_role('button',name='Save meeting').click()
            assert saved_audio.value.ok,saved_audio.value.text()
            expect(page.get_by_role('button',name='Transcribe locally')).to_be_visible(timeout=20_000)
            identifier=page.get_by_label('Meeting history').input_value()
            endpoint=f'{API}/meetings/{identifier}'
            scope={'collection':collection}
            started=perf_counter()
            with page.expect_response(lambda response: '/transcribe?' in response.url,timeout=100_000) as spoken:
                page.get_by_role('button',name='Transcribe locally').click()
                expect(page.locator('.vyn-position')).to_have_attribute('data-ai-phase','knowledge-speech-transcribing',timeout=12_000)
            assert spoken.value.ok,spoken.value.text()
            english_elapsed=perf_counter()-started
            expect(page.locator('.meeting-transcript')).to_contain_text('invoice',timeout=15_000)
            original=context.request.get(endpoint,params=scope).json()
            assert original['speech_config']['language']=='en' and original['reviewed_at'] is None
            transcripts=original['segments']
            assert transcripts[0]['start_ms'] is not None and transcripts[0]['end_ms']>transcripts[0]['start_ms']
            page.locator('.meeting-transcript button').first.click()
            expect(page.locator('audio')).to_have_js_property('paused',False)
            page.locator('audio').evaluate('(audio) => audio.pause()')
            page.screenshot(path=screenshots/'timestamped-transcript.png',full_page=True)

            page.get_by_role('button',name='Correct transcript').click()
            page.get_by_label('Segment 1',exact=True).fill('Please send the updated invoice. We decided to keep the current budget. Maya Patel will check the ledger by Friday.')
            page.get_by_role('button',name='Save correction').click()
            expect(page.get_by_label('Transcript version')).to_have_value('2')
            with page.expect_response(lambda response: '/analyze?' in response.url,timeout=100_000) as analysis:
                page.get_by_role('button',name='Analyze meeting').click()
            assert analysis.value.ok,analysis.value.text()
            expect(page.get_by_role('heading',name='Meeting overview')).to_be_visible(timeout=20_000)
            reviewed=context.request.get(endpoint,params=scope).json()
            task=next(item for item in reviewed['findings'] if item['kind']=='action' and 'send the updated invoice' in item['quote'].lower() and item['owner'] is None)
            action=page.locator(f'[data-meeting-finding="{task["id"]}"]')
            expect(action).to_contain_text('Owner unspecified')
            expect(action).to_contain_text('Deadline unspecified')
            action.get_by_role('button',name='Supporting evidence').click()
            expect(page.get_by_label('Meeting evidence')).to_contain_text('Please send the updated invoice.')
            action.locator('summary').click()
            expect(action.get_by_label('Review state').locator('option').filter(has_text='approved')).to_have_attribute('disabled','')
            task_endpoint=f"{endpoint}/actions/{task['id']}"
            approval={'title':task['title'],'review':'approved'}
            assert context.request.patch(task_endpoint,params=scope,data=approval).status==409
            page.get_by_role('button',name='Mark transcript reviewed').click()
            expect(page.get_by_text('Current transcript · Reviewed',exact=True)).to_be_visible()
            action.get_by_label('Review state').select_option('approved')
            action.get_by_role('button',name='Save task review').click()
            expect(action.locator('summary')).to_contain_text('approved')
            if not action.get_by_label('Task repository').is_visible():
                action.locator('summary').click()
            action.get_by_label('Task repository').select_option(repo['id'])
            file_select=action.get_by_label('Repository file',exact=True)
            try:
                expect(file_select).to_be_visible(timeout=8000)
            except AssertionError:
                page.screenshot(path=screenshots/'repository-picker-diagnostic.png',full_page=True)
                print(action.inner_html(),flush=True)
                raise
            file_select.select_option('invoice.py')
            action.get_by_label('Repository symbol').select_option('send_invoice')
            action.get_by_role('button',name='Link source and create local draft').click()
            expect(action).to_contain_text('invoice.py:1')
            if not action.get_by_label('Local issue draft').is_visible():
                action.locator('summary').click()
            editor=action.get_by_label('Local issue draft')
            expect(editor).to_be_visible()
            editor.fill('Send the invoice\n\nReview invoice.py:1. Local draft only.')
            with page.expect_response(lambda response: '/draft?' in response.url) as draft_saved:
                action.get_by_role('button',name='Save local draft').click()
            assert draft_saved.value.ok
            saved=context.request.get(endpoint,params=scope).json()
            assert any(item['draft'] and 'Local draft only.' in item['draft'] for item in saved['findings'])
            if not action.get_by_role('button',name='invoice.py:1').is_visible():
                action.locator('summary').click()
            action.get_by_role('button',name='invoice.py:1').click()
            expect(action.locator('pre')).to_contain_text('def send_invoice')
            page.evaluate('window.scrollTo(0,0)')
            page.screenshot(path=screenshots/'reviewed-draft.png',full_page=True)
            page.set_viewport_size({'width':390,'height':844})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
            page.screenshot(path=screenshots/'meeting-mobile.png',full_page=True)
            page.set_viewport_size({'width':1440,'height':900})

            with page.expect_response(lambda response: '/embed?' in response.url,timeout=35_000) as embedded:
                page.get_by_role('button',name='Embed next batch').click()
            assert embedded.value.ok and embedded.value.json()['indexed'] > 0,embedded.value.text()
            semantic=context.request.post(f'{API}/knowledge/search',data={
                'collection_id':collection,'query':'updated invoice', 'strategy':'semantic'}).json()
            assert semantic['strategy']=='semantic' and semantic['evidence']

            assert page.goto(BASE+'/workspace/memory').ok
            page.get_by_label('Knowledge collection').select_option(collection)
            expect(page.locator('.knowledge-sources')).to_contain_text('Invoice review')
            page.get_by_label('Question or search phrase').fill('current budget')
            page.get_by_label('Retrieval').select_option('keyword')
            page.get_by_role('button',name='Search evidence').click()
            expect(page.locator('.knowledge-answer')).to_contain_text('current budget')
            assert page.goto(BASE+'/workspace').ok
            page.get_by_role('button',name='Meeting',exact=True).click()
            page.get_by_label('Meeting collection').select_option(collection)
            page.get_by_label('Meeting history').select_option(identifier)
            page.get_by_label('Question about this meeting').fill('What did we decide about the budget?')
            with page.expect_response(lambda response: '/ask?' in response.url,timeout=100_000) as answer:
                page.get_by_role('button',name='Ask meeting').click()
            assert answer.value.ok and answer.value.json()['citations'],answer.value.text()

            assert page.goto(BASE+'/workspace/meeting-flow').ok
            page.get_by_label('Meeting collection').select_option(collection)
            page.get_by_label('Meeting history').select_option(identifier)
            page.get_by_label('Language for next transcription').select_option('auto')
            started=perf_counter()
            with page.expect_response(lambda response: '/transcribe?' in response.url,timeout=100_000) as retried:
                page.get_by_role('button',name='Retry transcription').click()
            assert retried.value.ok,retried.value.text()
            retry_elapsed=perf_counter()-started
            expect(page.get_by_label('Transcript version')).to_have_value('3')
            expect(page.get_by_text('Current transcript · Review required',exact=True)).to_be_visible()
            latest=context.request.get(endpoint,params=scope).json()
            assert latest['speech_config']['language']=='auto' and latest['reviewed_at'] is None
            old=context.request.get(endpoint,params={**scope,'version':1}).json()
            assert old['segments']==original['segments'] and old['speech_config']==original['speech_config']
            historical=context.request.get(endpoint,params={**scope,'version':2}).json()
            assert historical['reviewed_at'] and any('Local draft only.' in (item['draft'] or '') for item in historical['findings'])
            evidence=context.request.get(f"{API}/knowledge/evidence/{task['evidence_id']}",params=scope).json()
            assert evidence['location']['transcript_version']==2 and evidence['location']['start_ms']==transcripts[0]['start_ms']
            assert context.request.patch(task_endpoint,params=scope,data=approval).status==404
            assert context.request.put(task_endpoint+'/draft',params=scope,data={'text':'stale'}).status==404
            assert context.request.delete(endpoint,params=scope).status==204
            result=context.request.post(f'{API}/knowledge/search',data={'collection_id':collection,'query':'current budget','strategy':'keyword'}).json()
            assert not result['evidence']
            assert context.request.get(f"{API}/repositories/{repo['id']}/{repo['snapshot']}/graph").ok
            assert not external,external
            (screenshots.parent/'browser-speech.json').write_text(json.dumps([
                {'speech_config': item['speech_config'], 'browser_elapsed_s': round(seconds, 3),
                 'text': ' '.join(segment['text'] for segment in item['segments'])}
                for item,seconds in [(original,english_elapsed),(latest,retry_elapsed)]],ensure_ascii=False,indent=2),encoding='utf-8')
        finally:
            context.request.delete(f'{API}/collections/{collection}?confirm={collection}')
            context.request.delete(f"{API}/repositories/{repo['id']}?confirm={repo['id']}")
            browser.close()
    print('Part 05 Chromium passed with non-loopback browser requests blocked.')


if __name__ == '__main__':
    main()
