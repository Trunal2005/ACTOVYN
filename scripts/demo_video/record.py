"""Capture real ACTOVYN interactions in an isolated production workspace."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from time import monotonic,sleep
from urllib.parse import urlencode,urlsplit

from playwright.sync_api import expect,sync_playwright
from narration import chapters

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'frontend/tests'))
import part_09_browser as checks

BASE='http://127.0.0.1:8013'
API=BASE+'/api/v1'
checks.API=API
SIZE={'width':1440,'height':810}
CURSOR="""(() => {
  const move = event => {
    if (!document.body) return;
    let cursor = document.getElementById('recording-pointer');
    if (!cursor) {
      cursor = document.createElement('div');
      cursor.id = 'recording-pointer';
      cursor.setAttribute('aria-hidden','true');
      cursor.style.cssText = 'position:fixed;top:0;left:0;width:14px;height:14px;border:2px solid #c9f9ff;border-radius:50%;background:#153846;pointer-events:none;z-index:2147483647;box-shadow:0 0 0 2px #060c14';
      document.body.append(cursor);
    }
    cursor.style.transform = `translate(${event.clientX-7}px,${event.clientY-7}px)`;
    if (event.type==='pointerdown') cursor.animate([{opacity:.45,scale:1.8},{opacity:1,scale:1}],{duration:440});
  };
  addEventListener('pointermove',move,true);
  addEventListener('pointerdown',move,true);
})();"""


class Film:
    def __init__(self,out,seed):
        self.out,self.seed=out,seed
        self.scope={'collection':seed['collection']}
        self.state_file=out/'recording-state.json'
        self.state=json.loads(self.state_file.read_text()) if self.state_file.exists() else {}

    def open(self,route=''):
        self.page.goto(BASE+route,wait_until='domcontentloaded')
        self.page.locator('h1').first.wait_for()
        self.page.evaluate('document.fonts.ready')

    def click(self,name,exact=True):
        self.page.get_by_role('button',name=name,exact=exact).click()

    def choose(self,name,value):
        self.page.get_by_label(re.compile('^'+re.escape(name))).and_(self.page.locator('select')).select_option(value)

    def type(self,name,text):
        field=(self.page.get_by_label(name,exact=name!='Question or search phrase')
               if name in {'Question or search phrase','Exact file or symbol'}
               else self.page.get_by_role('textbox',name=name,exact=True))
        field.fill('')
        field.press_sequentially(text,delay=23)

    def read(self,path,params=None):
        return checks.require(self.page.request.get(API+path,params=params or {}))

    def response(self,needle,action,method=None):
        with self.page.expect_response(lambda r: needle in r.url and (not method or r.request.method==method),timeout=105000) as observed:
            action()
        return checks.require(observed.value)

    def hold(self,milliseconds=2200):
        self.page.wait_for_timeout(milliseconds)

    def intro(self):
        self.open()
        expect(self.page.locator('canvas').first).to_be_visible(timeout=12000)
        self.hold(3800)
        self.page.get_by_role('link',name='Launch workspace').click()
        expect(self.page.get_by_role('heading',name='Workspace overview')).to_be_visible()
        self.hold(3500)

    def workspace(self):
        self.open('/workspace')
        expect(self.page.get_by_role('link',name='Local AI ready')).to_be_visible(timeout=18000)
        box=self.page.get_by_role('textbox').first
        box.press_sequentially('Give one short checklist item for checking a dispatch cutoff against a written notice.',delay=23)
        response=self.response('/api/v1/ai/runs',lambda:self.click('Run command'),'POST')
        deadline=monotonic()+90
        while monotonic()<deadline:
            result=self.read('/ai/runs/'+response['id'])
            if result['status'] in ('completed','error','cancelled'):
                break
            self.hold(350)
        assert result['status']=='completed',result
        self.page.get_by_role('heading',name='Local response').scroll_into_view_if_needed()
        self.state['command']=response['id']
        self.hold(3500)

    def documents(self):
        self.open('/workspace/documents')
        self.choose('Knowledge collection',self.scope['collection'])
        content=b'The dispatch desk closes at 16:00 on Thursday. Verify the cutoff against the signed handover notice.'
        self.page.get_by_label('Upload local files').set_input_files({'name':'signed-handover.txt','mimeType':'text/plain','buffer':content})
        received=self.response('/documents/upload',lambda:self.click('Upload and index'),'POST')['source']['id']
        self.state['document']=received
        item=self.page.get_by_role('checkbox',name='signed-handover.txt')
        expect(item).to_be_enabled(timeout=40000)
        item.check()
        self.type('Question or search phrase','When does the dispatch desk close?')
        self.response('/knowledge/ask',lambda:self.click('Ask locally'),'POST')
        result=self.page.locator('.knowledge-answer')
        expect(result).to_contain_text('16:00',timeout=12000)
        self.page.get_by_role('button',name='signed-handover.txt',exact=False).click()
        expect(self.page.get_by_role('complementary',name='Evidence inspector')).to_be_visible()
        self.hold(3200)
        self.click('Close evidence inspector')
        self.type('Question or search phrase','What is the vehicle registration number?')
        self.response('/knowledge/ask',lambda:self.click('Ask locally'),'POST')
        expect(result).to_be_visible()
        self.hold(2600)

    def meeting(self):
        self.open('/workspace/meeting-flow')
        self.choose('Meeting collection',self.scope['collection'])
        form=self.page.get_by_text('New meeting',exact=True)
        if not self.page.get_by_label('Meeting title').is_visible():
            form.click()
        self.type('Meeting title','Synthetic dispatch audio')
        self.page.get_by_label('Audio file').set_input_files(str(self.out/'narration/dispatch-audio.wav'))
        self.choose('Speech language','en')
        self.response('/meetings/audio?',lambda:self.click('Save meeting'),'POST')
        self.response('/transcribe?',lambda:self.click('Transcribe locally'),'POST')
        expect(self.page.locator('.meeting-transcript')).to_contain_text('dispatch',ignore_case=True)
        self.click('Mark transcript reviewed')
        expect(self.page.get_by_text('Current transcript · Reviewed')).to_be_visible()
        self.hold(3000)
        self.choose('Meeting history',self.seed['meeting'])
        self.response('/analyze?',lambda:self.click('Analyze meeting'),'POST')
        meeting=self.read('/meetings/'+self.seed['meeting'],self.scope)
        task=next(row for row in meeting['findings'] if row['kind']=='action')
        self.page.locator('.meeting-review summary').first.click()
        self.page.get_by_label('Review state').first.select_option('approved')
        self.response('/actions/',lambda:self.page.get_by_role('button',name='Save task review',exact=True).first.click(),'PATCH')
        self.state['task']=task['id']
        self.hold(2800)

    def repository(self):
        self.open('/workspace/github')
        self.choose('Repository',self.seed['repository'])
        self.page.get_by_role('button',name='dispatch.py',exact=True).click()
        expect(self.page.get_by_label('Snapshot source')).to_contain_text('from clock import')
        self.hold(3000)
        self.page.get_by_role('link',name='Architecture Analyzer').click()
        self.choose('Repository',self.seed['repository'])
        self.page.locator('.repo-edge').first.click()
        expect(self.page.get_by_label('Snapshot source')).to_contain_text('from clock import')
        self.hold(3000)

    def bind(self,kind):
        self.choose('Knowledge collection',self.scope['collection'])
        if kind=='write':
            self.choose('Meeting',self.seed['meeting'])
            self.choose('Approved action',self.state['task'])
            self.choose('Repository',self.seed['repository'])
            self.choose('Snapshot',self.seed['snapshot'])
            self.type('Exact file or symbol','dispatch.py')
        else:
            self.choose('Documents',self.state['document'])

    def agent(self):
        self.open('/workspace/action-agent')
        self.type('Instruction','Prepare a local issue draft for the approved meeting action.')
        self.click('Find workflow and context')
        self.page.get_by_role('button',name=re.compile('Use .* draft directly',re.I)).click()
        self.bind('write')
        run=self.response('/agent/runs',lambda:self.click('Run workflow'),'POST')
        pending=checks.wait_run(self.page.request,run['id'])
        assert pending['status']=='awaiting_approval' and not pending['result'],pending['status']
        control=self.page.get_by_role('button',name='Confirm selected local changes')
        expect(control).to_be_visible()
        control.scroll_into_view_if_needed()
        self.hold(4500)
        self.response('/approve',control.click,'POST')
        saved=checks.wait_run(self.page.request,run['id'])
        assert saved['status']=='completed' and saved['result'],saved['status']
        self.hold(3500)
        self.open('/workspace/action-agent')
        self.type('Instruction','Push the changes to GitHub.')
        self.click('Find workflow and context')
        expect(self.page.get_by_label('Workflow suggestion')).to_contain_text('external',ignore_case=True)
        self.state['approved_run']=run['id']
        self.hold(2400)

    def reuse(self):
        self.open('/workspace/action-agent?workflow=documents.evidence_brief')
        self.bind('read')
        read=self.response('/agent/runs',lambda:self.click('Run workflow'),'POST')
        assert checks.wait_run(self.page.request,read['id'])['status']=='completed'
        self.state['read_run']=read['id']
        self.open('/workspace/teach-once?run='+read['id'])
        self.type('Template name','Verify dispatch handover')
        self.click('Save workflow template')
        self.page.get_by_role('link',name='Bind inputs and replay').click()
        self.bind('read')
        replay=self.response('/replay',lambda:self.click('Start template replay'),'POST')
        assert checks.wait_run(self.page.request,replay['id'])['status']=='completed'
        self.hold(2400)
        self.open('/workspace/memory')
        self.choose('Knowledge collection',self.scope['collection'])
        self.type('Title','Dispatch review note')
        self.type('Note','Check the signed handover before repeating the dispatch cutoff.')
        self.choose('Reference document',self.state['document'])
        self.click('Save to memory')
        expect(self.page.get_by_text('Saved to persistent memory.',exact=False)).to_be_visible()
        self.hold(2200)

    def screen(self):
        self.open('/workspace/screen-coach')
        self.page.get_by_label('Screenshot').set_input_files(str(ROOT/'demo/fixtures/synthetic-screen.png'))
        image=self.page.get_by_role('img',name='Current screen frame')
        image.scroll_into_view_if_needed()
        box=image.bounding_box()
        x,y,w,h=[box[k] for k in ('x','y','width','height')]
        self.page.mouse.move(x+w*.035,y+h*.57)
        self.page.mouse.down()
        self.page.mouse.move(x+w*.60,y+h*.69,steps=12)
        self.page.mouse.up()
        self.click('Redact selection')
        self.hold(1100)
        frame=self.response('/frames?',lambda:self.click('Analyze frame'),'POST')
        assert any('Connection timeout' in row['text'] for row in frame['regions'])
        assert all('NEBULA' not in row['text'] for row in frame['regions'])
        self.page.get_by_role('button',name='Connection timeout',exact=False).click()
        self.hold(2800)
        self.type('Question about this frame','What error message is visible here?')
        self.click('Ask from this frame')
        expect(self.page.get_by_role('region',name='Screen guidance')).to_be_visible(timeout=45000)
        self.hold(4800)
        self.click('Clear session')
        expect(self.page.get_by_role('img',name='Current screen frame')).to_have_count(0)

    def artifact(self):
        self.open('/workspace/artifact-studio?'+urlencode(self.scope|{'run':self.state['read_run']}))
        self.click('Prepare verified agent result')
        expect(self.page.get_by_label('Paragraph',exact=True)).to_have_value(re.compile('16:00'))
        self.type('Title','Dispatch handover evidence')
        self.click('Save artifact revision')
        expect(self.page.get_by_text('Saved artifact revision 1.')).to_be_visible()
        self.click('Export saved revision')
        with self.page.expect_download() as download:
            self.page.get_by_role('link',name='Download Dispatch handover evidence.pdf').click()
        destination=self.out/'verified-dispatch.pdf'
        download.value.save_as(destination)
        import pypdf
        assert '16:00' in ''.join(page.extract_text() for page in pypdf.PdfReader(destination).pages)
        self.state['pdf_sha256']=hashlib.sha256(destination.read_bytes()).hexdigest()
        self.page.get_by_text('Rendered PDF preview',exact=True).click()
        expect(self.page.get_by_role('img',name='Rendered PDF page 1')).to_be_visible()
        self.hold(4000)

    def engine(self):
        self.open('/workspace/smart-engine')
        expect(self.page.get_by_role('region',name='Local providers')).to_be_visible()
        self.hold(3300)
        self.click('Model laboratory')
        self.choose('Intent model version','v2')
        self.type('Test an instruction','Summarize the selected PDF documents with citations.')
        result=self.response('/intent-model/predict',lambda:self.click('Predict locally'),'POST')
        assert result['intent']=='documents.evidence_brief'
        self.page.get_by_text('Confidence',exact=False).first.scroll_into_view_if_needed()
        self.hold(4400)
        self.click('Research evaluation')
        expect(self.page.get_by_role('region',name='Part 12 benchmark')).to_be_visible()
        self.hold(2900)

    def finish(self):
        self.open('/workspace')
        vyn=self.page.locator('.vyn-character')
        expect(vyn).to_be_visible()
        self.hold(2500)
        vyn.click()
        self.click('Show me around')
        self.hold(6200)
        self.page.keyboard.press('Escape')
        self.hold(1900)

    def record(self,browser,spec,replace):
        name=spec['id']
        path=self.out/'raw'/f'{name}.webm'
        if path.exists() and not replace:
            print(f'Preserved {name}',flush=True)
            return
        context=browser.new_context(viewport=SIZE,record_video_dir=self.out/'scratch',record_video_size=SIZE,
                                    accept_downloads=True)
        outside=[]
        def route(request):
            url=urlsplit(request.request.url)
            if url.scheme in ('http','https') and (url.hostname,url.port)!=('127.0.0.1',8013):
                outside.append(url.hostname)
                request.abort()
            else:
                request.continue_()
        context.route('**/*',route)
        context.add_init_script(CURSOR)
        self.page=context.new_page()
        self.page.set_default_timeout(15000)
        video=self.page.video
        try:
            started=monotonic()
            getattr(self,name)()
            assert not outside,outside
            remaining=max(0,min(9000,(spec['seconds']-4-(monotonic()-started))*1000))
            self.hold(remaining)
            keep=True
        except BaseException:
            self.page.screenshot(path=self.out/f'{name}-diagnostic.png')
            raise
        finally:
            context.close()
        if keep:
            video.save_as(path)
            video.delete()
            self.state_file.write_text(json.dumps(self.state,indent=2),encoding='utf-8')
            print(f'Captured {name}',flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--chapter',action='append',choices=[item['id'] for item in chapters()])
    parser.add_argument('--replace-chapter',action='store_true')
    parser.add_argument('--keep-going',action='store_true',help='Try later chapters if one fails.')
    parser.add_argument('--browser',required=True)
    opt=parser.parse_args()
    out=opt.out.resolve()
    (out/'raw').mkdir(parents=True,exist_ok=True)
    seed_path=out/'seed.json'
    if not seed_path.exists():
        seeded=subprocess.run([sys.executable,str(ROOT/'scripts/initialize_demo.py')],check=True,capture_output=True,text=True)
        seed_path.write_text(seeded.stdout,encoding='utf-8')
    film=Film(out,json.loads(seed_path.read_text()))
    failures=[]
    with sync_playwright() as engine:
        browser=engine.chromium.launch(executable_path=opt.browser,slow_mo=180,args=['--enable-unsafe-swiftshader'])
        try:
            for spec in chapters():
                if not opt.chapter or spec['id'] in opt.chapter:
                    try:
                        film.record(browser,spec,opt.replace_chapter)
                    except Exception as failure:
                        if not opt.keep_going:
                            raise
                        failures.append(spec['id'])
                        print(f"{spec['id']}: {failure}",flush=True)
        finally:
            browser.close()
    if failures:
        parser.exit(1,'Chapters to retry: '+', '.join(failures)+'\n')


if __name__=='__main__':
    main()
