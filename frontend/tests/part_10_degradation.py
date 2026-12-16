"""Isolated Windows Chromium degraded-model smoke checks."""
import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic,sleep
from urllib.parse import urlsplit

from playwright.sync_api import Error,expect,sync_playwright

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'test-output/part-10/degraded'
SOURCE=ROOT/'ml/registry'
PORT=8011
BACKEND=f'http://127.0.0.1:{PORT}'
FRONTEND='http://localhost:5173'
WORKER=(
    'from pathlib import Path; import sys,uvicorn; from app import intent_model; '
    'intent_model.REGISTRY=Path(sys.argv[1]); uvicorn.run("app.main:app",host="127.0.0.1",port=int(sys.argv[2]))'
)


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    outcomes={}
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ['ACTOVYN_CHROMIUM'],args=['--enable-unsafe-swiftshader'])
        for case in ('missing','incompatible','corrupt'):
            directory=OUT/case
            directory.mkdir(exist_ok=True)
            if case=='incompatible':
                (directory/'evaluation-v1.json').write_text('{"manifest":{"schema":2}}',encoding='utf-8')
            if case=='corrupt':
                (directory/'evaluation-v1.json').write_bytes((SOURCE/'evaluation-v1.json').read_bytes())
                (directory/'intent-v1.json').write_bytes(b'{}')
            system=os.environ | {'ACTOVYN_KNOWLEDGE_DIR':str(directory/'knowledge'),
                'PYTHONPATH':os.pathsep.join([str(ROOT/'backend'),str(ROOT/'backend/.venv/Lib/site-packages')])}
            with (directory/'server.log').open('w',encoding='utf-8') as log:
                worker=subprocess.Popen([sys.executable,'-c',WORKER,str(directory),str(PORT)],env=system,
                                        stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
                context=browser.new_context(reduced_motion='reduce')
                outside=[]
                def intercept(route):
                    url=urlsplit(route.request.url)
                    if url.scheme in ('https','http') and url.hostname not in ('127.0.0.1','localhost'):
                        outside.append(url.hostname)
                        route.abort()
                    elif url.path.startswith('/api/'):
                        path=url.path+('?' + url.query if url.query else '')
                        route.fulfill(response=route.fetch(url=BACKEND+path,max_redirects=0))
                    else:
                        route.continue_()
                context.route('**/*',intercept)
                try:
                    client=context.request
                    deadline=monotonic()+14
                    while monotonic()<deadline:
                        if worker.poll() is not None:
                            raise RuntimeError(f'Degraded test server stopped for {case}.')
                        try:
                            if client.get(BACKEND+'/api/v1/health',timeout=700).ok:
                                break
                        except Error:
                            sleep(.25)
                    else:
                        raise AssertionError('Degraded local backend not ready.')
                    page=context.new_page()
                    page.goto(FRONTEND+'/workspace/smart-engine?view=model-lab')
                    expect(page.get_by_role('alert')).to_contain_text('trained local registry is unavailable')
                    status=client.get(BACKEND+'/api/v1/intent-model/status').json()
                    assert status=={'ready':False,'default_route':'hybrid','manifest':None}
                    page.goto(FRONTEND+'/workspace/action-agent')
                    page.get_by_label('Instruction',exact=True).fill('Summarize the selected documents with evidence citations.')
                    page.get_by_role('checkbox',name='Compare local classifier in shadow mode').check()
                    page.get_by_role('button',name='Find workflow and context').click()
                    direct=page.get_by_role('button',name='Use Document evidence brief directly')
                    expect(direct).to_be_visible()
                    direct.click()
                    expect(page.get_by_label('Execution route')).to_have_value('direct')
                    page.wait_for_load_state('networkidle')
                    assert not outside
                    outcomes[case]={'readiness':status,'hybrid_discovery':True,'direct_route_available':True}
                finally:
                    context.unroute_all(behavior='wait')
                    context.close()
                    worker.terminate()
                    worker.wait(timeout=12)
        browser.close()
    (OUT/'browser-results.json').write_text(json.dumps(outcomes,indent=2),encoding='utf-8')


if __name__=='__main__':
    run()
