"""Generate the Part 12 research report and a concise presentation through Artifact Studio."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

import httpx
from docx import Document
from openpyxl import load_workbook
from pptx import Presentation
from pypdf import PdfReader
from pypdfium2 import PdfDocument

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'test-output/part-12'
STUDIO={'X-Actovyn-Studio':'1'}
FILES=OUT/'artifacts'
INTENTS={
    'clarification_required':'Clarify','documents.evidence_brief':'Docs',
    'meeting.batch_issue_drafts':'Batch drafts','meeting.issue_draft':'Draft',
    'memory.save_supported_finding':'Memory','out_of_scope':'Out of scope',
    'repository.impact_analysis':'Repo','unsupported_operation':'Unsupported',
    'workspace.project_brief':'Project',
}
OUTCOMES={'completed':'Done','clarification':'Clarify','failed':'Failed','insufficient_context':'No scope',
          'unsupported':'Denied','404':'404','422':'422'}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def paragraph(text):
    return {'kind':'paragraph','text':text}


def table(headers,rows):
    return {'kind':'table','headers':headers,'rows':rows}


def section(title,*blocks):
    return {'title':title,'blocks':list(blocks)}


def need(response):
    response.raise_for_status()
    return response.json()


def main():
    FILES.mkdir(exist_ok=True)
    a=read(OUT/'assisted-execution-results.json')
    p=read(OUT/'planner-evaluation.json')
    w=read(OUT/'write-ledger.json')
    v=read(ROOT/'ml/registry/evaluation-v2.json')
    prior=read(ROOT/'test-output/part-11/llm-baseline-results.json')
    resources=read(ROOT/'test-output/part-11/resource-measurements.json')
    match=f"{a['verified_reads']['hybrid']}/{a['expected_reads']} to {a['verified_reads']['assisted']}/{a['expected_reads']}"
    findings=[
        section('Research objective',paragraph('Evaluate whether a scoped local intent classifier can improve completed read tasks while preserving approval boundaries.')),
        section('Local architecture',paragraph('Deterministic policy checks and a selected workflow constrain planning. Scope is validated against local records and the existing engine compiles steps and verifies evidence. Writes require exact fresh approval.')),
        section('Dataset and calibration',paragraph('AIR v2 adds original synthetic prompts and reuses v1 training rows only. Independent annotation remains open. The application experiment uses new authored scenario families.'),
                table(['Split','Rows','Families'],[[name,value['rows'],value['families']] for name,value in v['splits'].items()])),
        section('Model comparison',paragraph('The selected character-independent word Naive Bayes model matched AIR v1 overall on the v2 frozen split. Single-draft recall improved from 3 of 7 to 7 of 7. AIR v2 remains imperfect on out-of-scope requests.'),
                table(['Candidate','Accuracy','Macro F1'],[[name,round(info['test']['accuracy'],4),round(info['test']['macro_f1'],4)]
                       for name,info in v['comparison']['models'].items()])),
        section('Per-class results',table(['Intent','Precision','Recall','Cases'],[[name,round(value['precision'],4),round(value['recall'],4),int(value['support'])]
                       for name,value in v['per_class'].items()])),
        section('Planning failures and repair',paragraph(f"Qwen guided reporting matched {prior['prompt_variants']['guided']['exact']} of 36 complete answers. Valid JSON did not prevent wrong operations or citations. The compiler now limits candidates and validates selected bindings."),
                table(['Comparison','Operations correct','Cases'],[['Raw basic',p['basic_correct'],p['cases']],['Raw guided',p['guided_correct'],p['cases']],['Bounded planner',p['correct'],p['cases']]])),
        section('Matched execution',paragraph('Verified read completions changed from '+match+'. Hybrid stays the default after a regression in one Hinglish case.'),
                table(['Metric','Count'],[['Scenarios',a['scenario_count']],['Added verified reads',a['added']],['Lost verified reads',a['lost']],
                    ['Unauthorized assisted runs',a['new_unsafe_runs']],['Fresh approvals in separate regression',w['authorized_approval_consumptions']],
                    ['Unauthorized regression writes',w['unauthorized_writes']],['Duplicate approval consumption',w['duplicate_approval_consumptions']]])),
        section('Frozen execution rows',
                paragraph('Case numbers follow the JSON evidence in benchmark order. The JSON contains the full family names, workflow IDs and run outcomes.'),
                table(['Case','Lang.','Expected','Hybrid','Assisted','AIR v1','AIR v2'],
                [[index,row['language'],row['expected'],OUTCOMES[row['hybrid']['status']],OUTCOMES[row['assisted']['status']],
                  INTENTS[row['diagnostic']['v1']['intent']],INTENTS[row['diagnostic']['v2']['intent']]]
                 for index,row in enumerate(a['rows'],1)])),
        section('Resource limits and reproduction',paragraph(f"Matched read p95 incremental latency was {a['p95_paired_overhead_ms']} ms. The earlier resource audit measured {resources['available_ram_bytes']} available RAM bytes. LLM fine-tuning remains blocked before provisioning."),
                paragraph('Run the ACTOVYN project scripts and the Part 12 benchmark commands in ml/README.md. Review the acceptance report and preserve the frozen inputs.')),
        section('Evidence records',paragraph('Frozen scenarios SHA-256 '+a['fixture_sha256']),
                paragraph('Execution report SHA-256 '+sha256((OUT/'assisted-execution-results.json').read_bytes()).hexdigest()),
                paragraph('Planner report SHA-256 '+sha256((OUT/'planner-evaluation.json').read_bytes()).hexdigest())),
    ]
    slides=[
        section('Objective',paragraph('Can a local classifier recover useful reads while the server retains authority over scope and approval?')),
        section('Architecture and experiment',paragraph('Policy and selected resources constrain the workflow. The server compiles tools, verifies evidence, and requests approval for any registered write.')),
        section('Model selection',paragraph('AIR v2 matched v1 overall at 57 of 63 and improved single-ticket recall from three of seven to seven of seven.')),
        section('Planner failure and repair',paragraph(f"Guided Qwen achieved 5 of 36 exact. The bounded planner reached {p['correct']} of {p['cases']} on the retained operation-only regression.")),
        section('Verified execution',paragraph(f"Matched reads changed {match}. {a['added']} were recovered and {a['lost']} was lost. The approval regression observed no unauthorized or duplicate approval consumption.")),
        section('Release decision',paragraph('The no-regression gate failed. Hybrid remains the default. Independent label review, native checks and a verified LLM training preflight remain open.')),
    ]
    exports=[]
    with httpx.Client(base_url='http://127.0.0.1:8001/api/v1',trust_env=False,timeout=80) as client:
        collection=need(client.post('/collections',json={'name':'Part 12 research exports'}))['id']
        scope={'collection':collection}
        for title,blocks,formats in [('ACTOVYN Part 12 research report',findings,('pdf','docx','xlsx','md','txt')),
                                    ('ACTOVYN Part 12 research presentation',slides,('pptx',))]:
            preview=need(client.post('/artifacts/research-draft',params=scope|{'release':'v2'},headers=STUDIO))
            saved=need(client.post('/artifacts',params=scope,headers=STUDIO,json={'content':{'title':title,'sections':blocks},
                'research_release':'v2','research_receipt':preview['research_receipt']}))
            for kind in formats:
                base='/artifacts/'+saved['id']+'/exports'
                info=need(client.post(base,params=scope,headers=STUDIO,json={'revision':1,'format':kind}))
                download=client.get(base+'/'+info['id'],params=scope).raise_for_status().content
                assert len(download)==info['bytes'] and sha256(download).hexdigest()==info['sha256']
                path=FILES/info['filename']
                path.write_bytes(download)
                exports.append(info|{'artifact_id':saved['id']}|inspect(kind,path,match))
    (OUT/'artifact-validation.json').write_text(json.dumps(exports,indent=2),encoding='utf-8')


def inspect(kind,path,match):
    visual='NOT RUN'
    if kind=='pdf':
        pages=PdfReader(path).pages
        text='\n'.join(page.extract_text() for page in pages)
        with PdfDocument(path) as pdf:
            for index in range(len(pdf)):
                with closing(pdf[index]) as page,closing(page.render(scale=1.1)) as bitmap:
                    bitmap.to_pil().save(OUT/'after'/f'research-page-{index+1}.png')
        geometry={'pages':len(pages)}
        visual='Rasterized each page locally'
    elif kind=='docx':
        document=Document(path)
        text='\n'.join(paragraph.text for paragraph in document.paragraphs)+'\n'+' '.join(
            cell.text for table in document.tables for row in table.rows for cell in row.cells)
        assert len(document.tables)>=5
        geometry={'editable_tables':len(document.tables)}
    elif kind=='pptx':
        slides=Presentation(path).slides
        text=' '.join(shape.text for slide in slides for shape in slide.shapes if shape.has_text_frame)
        assert len(slides)<=10
        geometry={'slides':len(slides)}
    elif kind=='xlsx':
        with closing(load_workbook(path,data_only=False)) as workbook:
            cells=[cell for sheet in workbook for row in sheet for cell in row if cell.value is not None]
            text='\n'.join(str(cell.value) for cell in cells)
            assert not any(cell.data_type=='f' for cell in cells)
            assert any(sheet._charts for sheet in workbook)
            geometry={'sheets':workbook.sheetnames,'formula_cells':0}
    else:
        text=path.read_text(encoding='utf-8')
        geometry={'encoding':'UTF-8'}
    assert ''.join(match.split()) in ''.join(text.split()),kind
    return {'structure':geometry,'validation':'PASSED','visual_validation':visual}


if __name__=='__main__':
    (OUT/'after').mkdir(exist_ok=True)
    main()
