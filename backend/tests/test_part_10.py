"""Research diagnostics remain read-only, scoped and numerically reproducible."""
import shutil
from io import BytesIO

import pytest
from openpyxl import load_workbook
from pptx import Presentation
from pypdf import PdfReader

from app.artifact_content import Content, Provenance, ResearchReference
from app.artifact_export import export
from app.intent_model import REGISTRY, infer, load
from app.agent_workflows import WORKFLOWS
from app.intent_features import WORKFLOWS as model_workflows
from test_agent import API, HEADERS, RUNS, client

ML=API+'/intent-model'
ARTIFACT=API+'/artifacts'
STUDIO_HEADERS={'X-Actovyn-Studio':'1'}


def test_registry_rejects_modified_artifact(tmp_path):
    assert set(WORKFLOWS)==set(model_workflows)
    manifest,model,_=load(REGISTRY)
    prediction=infer(model,'Summarize these PDF documents and cite the evidence.')
    assert prediction.version==manifest.version and prediction.intent=='documents.evidence_brief'
    assert sum(prediction.scores.values())==pytest.approx(1)
    assert infer(model,'🟢🟢🟢').abstained
    shutil.copy(REGISTRY/'evaluation-v1.json',tmp_path)
    altered=(REGISTRY/manifest.artifact).read_bytes().replace(b'"temperature":0.2',b'"temperature":0.3')
    if altered==(REGISTRY/manifest.artifact).read_bytes():
        altered+=b' '
    (tmp_path/manifest.artifact).write_bytes(altered)
    with pytest.raises(ValueError,match='digest'):
        load(tmp_path)


def test_diagnostics_and_shadow_do_not_enqueue(client):
    before=client.get(RUNS).json()
    prompt={'instruction':'Publish this draft on GitHub.'}
    assert client.post(ML+'/predict',json=prompt).status_code==403
    result=client.post(ML+'/predict',headers={'X-Actovyn-ML':'1'},json=prompt)
    assert result.status_code==200 and result.json()['latency_ms']>=0
    base=client.post(API+'/agent/route',headers=HEADERS,json=prompt).json()
    shadow=client.post(API+'/agent/route',headers=HEADERS,json=prompt | {'routing_mode':'shadow'}).json()
    assert shadow.pop('shadow')['scores']
    assert base.pop('shadow') is None
    assert base==shadow and base['outcome']=='unsupported' and base['workflow'] is None
    invalid=client.post(API+'/agent/route',headers=HEADERS,json=prompt | {'routing_mode':'assisted'})
    assert invalid.status_code==422
    assert client.get(RUNS).json()==before


@pytest.mark.parametrize('broken',['missing','manifest','digest'])
def test_degraded_registry_leaves_hybrid_available(client,monkeypatch,tmp_path,broken):
    import app.intent_model as model

    if broken=='manifest':
        (tmp_path/'evaluation-v1.json').write_text('{"manifest":{"schema":2}}',encoding='utf-8')
    if broken=='digest':
        shutil.copy(REGISTRY/'evaluation-v1.json',tmp_path)
        (tmp_path/'intent-v1.json').write_bytes(b'{}')
    monkeypatch.setattr(model,'REGISTRY',tmp_path)
    model.registered.cache_clear()
    try:
        assert client.get(ML+'/status').json()=={'ready':False,'default_route':'hybrid','manifest':None}
        prompt={'instruction':'Summarize the selected documents with citations.'}
        assert client.post(ML+'/predict',headers={'X-Actovyn-ML':'1'},json=prompt).status_code==503
        response=client.post(API+'/agent/route',headers=HEADERS,json=prompt | {'routing_mode':'shadow'})
        assert response.status_code==200 and response.json()['workflow']=='documents.evidence_brief'
        assert response.json()['shadow'] is None
    finally:
        model.registered.cache_clear()


def test_experiment_draft_persists_verified_registry_provenance(client):
    query={'collection':'personal'}
    draft=client.post(ARTIFACT+'/research-draft',params=query,headers=STUDIO_HEADERS)
    assert draft.status_code==200,draft.text
    data=draft.json()
    payload={'content':data['content'],'research_receipt':data['research_receipt']}
    assert client.post(ARTIFACT,params=query,headers=STUDIO_HEADERS,
                       json=payload | {'research_receipt':'0'*64}).status_code==409
    created=client.post(ARTIFACT,params=query,headers=STUDIO_HEADERS,json=payload)
    assert created.status_code==201,created.text
    item=created.json()
    manifest=client.get(ML+'/status').json()['manifest']
    assert item['provenance']['research']['dataset_sha256']==manifest['dataset_sha256']
    endpoint=f"{ARTIFACT}/{item['id']}/exports"
    exported=client.post(endpoint,params=query,headers=STUDIO_HEADERS,json={'revision':1,'format':'txt'}).json()
    downloaded=client.get(f"{endpoint}/{exported['id']}",params=query).text
    assert manifest['dataset_sha256'] in downloaded
    assert client.get(f"{endpoint}/{exported['id']}",params={'collection':'other'}).status_code==404


def test_formatted_tables_paginate_and_chart_actual_benchmarks():
    benchmark={'kind':'table','headers':['Candidate','Accuracy','Macro F1'],'rows':[['word',.82,.8],['char',.91,.9]]}
    log={'kind':'table','headers':['Check ID','Description'],
         'rows':[[f'case_{index:03}',f'Synthetic long observation {index} ' + 'notes '*13] for index in range(66)]}
    content=Content.model_validate({'title':'Measurements','sections':[
        {'title':'Frozen evaluation','blocks':[benchmark]},{'title':'Detailed cases','blocks':[log]},
    ]})
    reference=ResearchReference(version='1.0.0',dataset_sha256='a'*64,model_sha256='b'*64,evaluation_sha256='c'*64)
    provenance=Provenance(route='research',research=reference)
    pdf=PdfReader(BytesIO(export(content,provenance,'pdf')))
    pages=[page.extract_text() for page in pdf.pages]
    assert len(pages)>=3 and sum('Check ID' in page for page in pages)>=2
    assert 'Page 1' in pages[0] and 'case_065' in '\n'.join(pages)
    slides=Presentation(BytesIO(export(content,provenance,'pptx')))
    charts=[shape.chart for slide in slides.slides for shape in slide.shapes if shape.has_chart]
    assert len(charts)==1 and charts[0].series[0].values==(.82,.91)
    workbook=load_workbook(BytesIO(export(content,provenance,'xlsx')))
    try:
        sheet=workbook['01 Frozen evaluation']
        assert sheet['B3'].value==.82 and sheet['B3'].number_format=='0.0%'
        assert len(sheet.tables)==1 and len(sheet._charts)==1 and sheet.freeze_panes=='A3'
    finally:
        workbook.close()

