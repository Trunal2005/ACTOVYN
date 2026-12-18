"""Browser acceptance for actual local public-document and uploaded-audio workflows."""
import argparse
import json
from pathlib import Path
from time import perf_counter
from uuid import uuid4
from playwright.sync_api import expect,sync_playwright


def main(out,browser_path):
    base='http://127.0.0.1:8021';api=base+'/api/v1';results={}
    with sync_playwright() as play:
        browser=play.chromium.launch(executable_path=browser_path)
        context=browser.new_context(viewport={'width':1440,'height':900},reduced_motion='reduce')
        context.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
        page=context.new_page();request=context.request
        def checked(response):
            assert response.ok,(response.status,response.text());return response.json()
        suffix=uuid4().hex[:8]
        collection=checked(request.post(api+'/collections',data={'name':'Part 21 browser public '+suffix}))['id']
        try:
            started=perf_counter();page.goto(base+'/workspace/documents')
            page.get_by_label('Knowledge collection').select_option(collection)
            page.get_by_label('Upload local files').set_input_files(str(out/'documents/source-files/article.txt'))
            page.get_by_role('button',name='Upload and index').click()
            source=page.locator('.knowledge-sources li').filter(has_text='article.txt')
            expect(source.locator('small').first).to_contain_text('ready',timeout=65_000)
            source.get_by_role('checkbox').check()
            prompt=page.get_by_label('Question or search phrase');prompt.fill('In what country is Normandy located?')
            with page.expect_response(lambda reply:reply.url.endswith('/knowledge/ask'),timeout=100_000) as reply:
                page.get_by_role('button',name='Ask locally').click()
            answer=checked(reply.value);assert 'France' in answer['answer'] and answer['citations']
            page.get_by_role('button',name='[1] article.txt',exact=False).click()
            expect(page.get_by_role('complementary',name='Evidence inspector')).to_be_visible()
            prompt.fill('What is the modern telephone number of Rollo?')
            with page.expect_response(lambda reply:reply.url.endswith('/knowledge/ask'),timeout=100_000) as reply:
                page.get_by_role('button',name='Ask locally').click()
            absent=checked(reply.value);assert absent['status']=='insufficient_evidence' and not absent['citations']
            results['documents']={'actualCorrect':True,'citationInspector':True,'unanswerableAbstention':True,'seconds':perf_counter()-started}
            (out/'browser-documents-meeting.json').write_text(json.dumps(results,indent=2))
            # Re-use the uploaded non-sensitive audio that the earlier native transcription created.
            meeting_collection=next(item['id'] for item in checked(request.get(api+'/collections')) if item['name'].startswith('Part 12 speech '))
            meetings=checked(request.get(api+'/meetings',params={'collection':meeting_collection}));meeting=meetings[0]['id']
            endpoint=api+'/meetings/'+meeting;scope={'collection':meeting_collection}
            original=checked(request.get(endpoint,params=scope));assert original['segments'] and original['segments'][0]['end_ms']>original['segments'][0]['start_ms']
            repo=checked(request.post(api+'/repositories',data={'name':'Part 21 invoice '+suffix,'files':{'invoice.py':'def send_invoice():\n    return "ready"\n'}}))
            started=perf_counter();page.goto(base+'/workspace/meeting-flow')
            page.get_by_label('Meeting collection').select_option(meeting_collection);page.get_by_label('Meeting history').select_option(meeting)
            page.get_by_role('button',name='Correct transcript').click()
            page.get_by_label('Segment 1',exact=True).fill('Please send the updated invoice. We decided to keep the current budget. Maya Patel will check the ledger by Friday.')
            page.get_by_role('button',name='Save correction').click();expect(page.get_by_label('Transcript version')).to_have_value('2')
            with page.expect_response(lambda reply:'/analyze?' in reply.url,timeout=100_000) as analyzed:
                page.get_by_role('button',name='Analyze meeting').click()
            checked(analyzed.value)
            detail=checked(request.get(endpoint,params=scope))
            task=next(item for item in detail['findings'] if item['kind']=='action' and 'invoice' in item['quote'].lower())
            page.get_by_role('button',name='Mark transcript reviewed').click()
            action=page.locator(f'[data-meeting-finding="{task["id"]}"]')
            if not action.get_by_label('Review state').is_visible():action.locator('summary').click()
            action.get_by_label('Review state').select_option('approved');action.get_by_role('button',name='Save task review').click()
            expect(action.locator('summary')).to_contain_text('approved')
            run=checked(request.post(api+'/agent/runs',headers={'X-Actovyn-Agent':'1'},data={'instruction':'','context':{'workflow':'meeting.issue_draft','route':'direct','collection':meeting_collection,'meeting':meeting,'transcript_version':2,'tasks':[task['id']],'repo':repo['id'],'snapshot':repo['snapshot'],'source':'invoice.py'}}))
            from part_09_browser import wait_run
            import part_09_browser
            part_09_browser.API=api
            pending=wait_run(request,run['id']);assert pending['status']=='awaiting_approval'
            page.goto(base+'/workspace/action-agent?run='+run['id'])
            confirmation=page.get_by_role('button',name='Confirm selected local changes');expect(confirmation).to_be_visible()
            with page.expect_response(lambda reply:reply.url.endswith('/approve')) as approved:confirmation.click()
            done=checked(approved.value);assert done['status']=='completed'
            persisted=checked(request.get(endpoint,params=scope));saved=next(item for item in persisted['findings'] if item['id']==task['id']);assert saved['draft']
            results['meeting']={'correctedVersion':2,'reviewed':True,'exactApproval':True,'completed':True,'persistedDraft':True,'run':run['id'],'seconds':perf_counter()-started,'segments':len(original['segments'])}
        except Exception as exc:
            results['failure']=str(exc)
            raise
        finally:
            (out/'browser-documents-meeting.json').write_text(json.dumps(results,indent=2),encoding='utf-8');browser.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True);parser.add_argument('--browser',required=True);args=parser.parse_args();main(args.out,args.browser)
