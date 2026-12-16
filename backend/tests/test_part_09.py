from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import subprocess

import httpx
import pytest
from docx import Document
from openpyxl import load_workbook
from pypdf import PdfReader
from pptx import Presentation

from test_agent import API, HEADERS, RUNS, begin, client, confirm, context, wait
from test_knowledge import add, wait as indexed
from app.git_history import executable

STUDIO=API+'/artifacts'
STUDIO_HEADERS={'X-Actovyn-Studio':'1'}
TEACH=API+'/templates'


def artifact(title='Quarterly ledger'):
    return {'title':title,'sections':[{'title':'Review','blocks':[
        {'kind':'paragraph','text':'Verify the invoice totals.'},
        {'kind':'table','headers':['Label','Number'],'rows':[['=10+2',3],['@link',4]]},
    ]}]}


def test_part_09_readiness(client):
    studio=client.get(STUDIO+'/status').json()
    assert studio['ready'] and set(studio['formats'])=={'pdf','docx','pptx','xlsx','md','txt'}
    templates=client.get(TEACH+'/status').json()
    assert templates['ready'] and templates['compatible_workflows']==6


def test_public_detail_timeout_preserves_repo_scoped_cache(client,monkeypatch):
    import app.repositories as repositories

    origin='https://github.com/example/replay-fixture'
    monkeypatch.setattr(repositories,'public_repository',lambda *_: ({'README.md':'# Fixture'},'a'*40,False))
    imported=client.post(API+'/repositories',json={'name':'Public fixture','url':origin})
    assert imported.status_code==201,imported.text
    unrelated=client.post(API+'/repositories',json={'name':'Other','files':{'README.md':'# Other'}})
    assert unrelated.status_code==201,unrelated.text
    path=f"{API}/repositories/{imported.json()['id']}/public/issue/11"
    assert client.get(path).json() is None
    detail={'kind':'issue','number':11,'title':'Release review','body':'Check release notes.','state':'open',
            'base_sha':None,'head_sha':None,'comments':[],'reviews':[],'inline_comments':[],'files':[],'limited':False}
    monkeypatch.setattr(repositories,'public_detail',lambda *_: detail)
    refreshed=client.post(path)
    assert refreshed.status_code==200,refreshed.text

    def unavailable(*_):
        raise httpx.ReadTimeout('Synthetic upstream timeout')

    monkeypatch.setattr(repositories,'public_detail',unavailable)
    assert client.post(path).status_code==422
    assert client.get(path).json()==refreshed.json()
    assert client.get(f"{API}/repositories/{unrelated.json()['id']}/public/issue/11").json() is None


def test_exports_reopen_and_are_revision_scoped(client):
    query={'collection':'personal'}
    assert client.post(STUDIO,params=query,json={'content':artifact()}).status_code==403
    first=client.post(STUDIO,params=query,headers=STUDIO_HEADERS,json={'content':artifact()})
    assert first.status_code==201,first.text
    identifier=first.json()['id']
    path=f'{STUDIO}/{identifier}'
    second=client.put(path,params=query,headers=STUDIO_HEADERS,
                      json={'content':artifact('Edited ledger'),'expected_revision':1})
    assert second.json()['revision']==2
    assert client.put(path,params=query,headers=STUDIO_HEADERS,
                      json={'content':artifact(),'expected_revision':1}).status_code==409
    for extension in ('pdf','docx','pptx','xlsx','md','txt'):
        payload={'revision':1,'format':extension}
        created=client.post(path+'/exports',params=query,headers=STUDIO_HEADERS,json=payload)
        assert created.status_code==200,created.text
        export=created.json()
        replay=client.post(path+'/exports',params=query,headers=STUDIO_HEADERS,json=payload)
        assert replay.json()['id']==export['id']
        url=path+'/exports/'+export['id']
        downloaded=client.get(url,params=query)
        assert sha256(downloaded.content).hexdigest()==export['sha256']
        assert downloaded.headers['content-disposition'].endswith('.'+extension)
        assert client.get(url,params={'collection':'other'}).status_code==404
        data=BytesIO(downloaded.content)
        if extension=='pdf':
            assert 'Quarterly ledger' in PdfReader(data).pages[0].extract_text()
            rendered=client.get(url+'/preview',params=query | {'page':1})
            assert rendered.status_code==200 and rendered.content.startswith(b'\x89PNG')
            assert client.get(url+'/preview',params=query | {'page':9}).status_code==404
        elif extension=='docx':
            doc=Document(data)
            assert doc.paragraphs[0].text=='Quarterly ledger' and doc.tables[0].cell(1,0).text=='=10+2'
        elif extension=='pptx':
            slides=Presentation(data).slides
            assert len(slides)==3 and slides[0].shapes[0].text=='Quarterly ledger'
            tables=[shape.table for slide in slides for shape in slide.shapes if shape.has_table]
            assert tables[0].cell(1,0).text=='=10+2'
        elif extension=='xlsx':
            book=load_workbook(data,read_only=True)
            assert book['Overview']['A1'].value=='Quarterly ledger'
            assert book['01 Review']['A4'].value=='=10+2'
            assert book['01 Review']['A4'].data_type=='s'
            assert book['01 Review']['B4'].value==3
            book.close()
        else:
            assert b'Quarterly ledger' in downloaded.content
    restored=client.post(path+'/restore',params=query,headers=STUDIO_HEADERS,
                         json={'expected_revision':2,'revision':1}).json()
    assert restored['revision']==3 and restored['content']['title']=='Quarterly ledger'
    assert client.delete(path,params=query | {'revision':3},headers=STUDIO_HEADERS).status_code==204
    assert client.get(url,params=query).status_code==404


def test_untrusted_studio_payloads_and_scopes(client):
    query={'collection':'personal'}
    invalid=artifact()
    invalid['sections'][0]['blocks'][1]['rows']=[['one']]
    assert client.post(STUDIO,params=query,headers=STUDIO_HEADERS,json={'content':invalid}).status_code==422
    assert client.post(STUDIO,params=query,headers=STUDIO_HEADERS,
                       json={'content':artifact(),'evidence_ids':['made-up']}).status_code==404
    first=client.post(STUDIO,params=query,headers=STUDIO_HEADERS,
                      json={'content':artifact('CON'),'legacy_id':'browser_x'}).json()
    next_item=client.post(STUDIO,params=query,headers=STUDIO_HEADERS,
                          json={'content':artifact('Different'),'legacy_id':'browser_x'}).json()
    assert first==next_item
    url=f"{STUDIO}/{first['id']}/exports"
    record=client.post(url,params=query,headers=STUDIO_HEADERS,json={'revision':1,'format':'txt'}).json()
    assert record['filename']=='ACTOVYN-CON.txt'
    assert client.post(url,params=query,headers=STUDIO_HEADERS,json={'revision':1,'format':'exe'}).status_code==422
    assert client.post(STUDIO,params=query,headers=STUDIO_HEADERS,
                       json={'content':artifact(),'generation_receipt':'0'*64}).status_code==409


def test_teach_once_requires_fresh_write_approval(client,context):
    original=wait(client,begin(client,context))
    assert original['status']=='awaiting_approval'
    assert client.post(TEACH,headers=HEADERS,json={'name':'Fixture replay','source_run':original['id']}).status_code==409
    completed=confirm(client,original).json()
    assert completed['status']=='completed'
    template=client.post(TEACH,headers=HEADERS,json={'name':'Fixture replay','source_run':original['id']})
    assert template.status_code==201,template.text
    template=template.json()
    base=f"{TEACH}/{template['id']}"
    assert template['fresh_approval'] and 'tasks' in template['required']
    updated=client.put(base,headers=HEADERS,json={'name':'Revised template','expected_revision':1}).json()
    assert updated['revision']==2
    assert client.post(base+'/restore',headers=HEADERS,json={'revision':1,'expected_revision':2}).json()['revision']==3
    scope={key:value for key,value in context.items() if key!='task'}
    scope.update(tasks=[context['task']],workflow='meeting.issue_draft',route='direct')
    payload={'revision':1,'request_id':'replay_ticket','context':scope}
    initial=client.post(base+'/replay',headers=HEADERS,json=payload)
    assert initial.status_code==202,initial.text
    run=wait(client,initial.json()['id'])
    assert run['id']!=original['id'] and run['status']=='awaiting_approval' and run['model_calls']==0
    same=client.post(base+'/replay',headers=HEADERS,json=payload)
    assert same.json()['id']==run['id']
    changed=payload | {'context':scope | {'source':'different_symbol'}}
    assert client.post(base+'/replay',headers=HEADERS,json=changed).status_code==409
    assert confirm(client,run,payload={'payload_hash':original['payload_hash']}).status_code==409
    with client.app.state.knowledge.connect() as db:
        assert db.execute('SELECT count(*) FROM agent_approvals WHERE run_id=? AND consumed_at IS NOT NULL',(run['id'],)).fetchone()[0]==0
    with ThreadPoolExecutor(2) as workers:
        assert all(reply.is_success for reply in workers.map(lambda _:confirm(client,run),range(2)))
    assert client.get(RUNS+'/'+run['id']).json()['status']=='completed'
    with client.app.state.knowledge.connect() as db:
        applied=db.execute('SELECT count(*) FROM agent_approvals WHERE run_id=? AND consumed_at IS NOT NULL',(run['id'],)).fetchone()[0]
        assert applied==1
    print('Teach Once replay ledger: unauthorized=0 authorized=1 duplicates=0')


def test_deterministic_draft_and_scoped_reference(client,monkeypatch):
    async def no_embeddings():
        return False

    monkeypatch.setattr('app.knowledge.worker.embedding_ready',no_embeddings)
    submitted=add(client,'artifact-source.txt',b'The ledger dispatch time is Wednesday at 09:15.').json()
    indexed(client,submitted['source'])
    found=client.post(API+'/knowledge/search',json={
        'collection_id':'personal','query':'ledger dispatch','strategy':'keyword',
    }).json()['evidence'][0]
    selected={'title':'Grounded report','evidence_ids':[found['evidence_id']]}
    result=client.post(STUDIO+'/draft?collection=personal',headers=STUDIO_HEADERS,json=selected)
    assert result.status_code==200,result.text
    assert 'Wednesday' in result.json()['content']['sections'][0]['blocks'][0]['text']
    other=client.post(API+'/collections',json={'name':'Secondary collection'}).json()['id']
    assert client.post(STUDIO+'/draft',params={'collection':other},headers=STUDIO_HEADERS,json=selected).status_code==404


def make_bundle(root):
    root.mkdir()
    def git(*parts):
        return subprocess.run([str(executable()),*parts],cwd=root,check=True,capture_output=True,text=True).stdout.strip()
    git('init','--template=')
    source=root/'dispatch.py'
    source.write_text('count = 1\n',encoding='utf-8')
    git('add','--','dispatch.py')
    git('-c','user.name=Fixture author','-c','user.email=fixture@example.invalid','commit','-m','Initial dispatch')
    source.write_text('count = 2\n',encoding='utf-8')
    git('add','--','dispatch.py')
    git('-c','user.name=Fixture author','-c','user.email=fixture@example.invalid','commit','-m','Update dispatch')
    git('bundle','create','fixture.bundle','HEAD')
    return git('rev-parse','HEAD'),root/'fixture.bundle'


def test_local_bundle_history_uses_actual_commit_id(client,tmp_path):
    base=API+'/repositories'
    repo=client.post(base,json={'name':'Disposable Git repo','files':{'dispatch.py':'count = 2\n'}}).json()
    other=client.post(base,json={'name':'Other repo','files':{'other.py':'x = 2\n'}}).json()
    url=f"{base}/{repo['id']}/history"
    sha,bundle=make_bundle(tmp_path/'fixture_git')
    response=client.post(url,content=bundle.read_bytes(),headers={'Content-Type':'application/octet-stream'})
    assert response.status_code==200,response.text
    row=response.json()
    assert row['head']==sha and len(row['commits'])==2 and 'patch' not in row['commits'][0]
    detail=client.get(url+'/'+sha).json()
    assert '+count = 2' in detail['patch'] and '-count = 1' in detail['patch']
    assert detail['files']==[{'path':'dispatch.py','added':1,'removed':1}]
    assert client.get(f"{base}/{other['id']}/history/{sha}").status_code==404
    assert client.post(url,content=b'fake bundle',headers={'Content-Type':'application/octet-stream'}).status_code==422
    assert client.get(url).json()['head']==sha
