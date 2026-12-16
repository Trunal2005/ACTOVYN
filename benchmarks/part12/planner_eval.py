"""Regression comparison on the retained Part 11 workflow and refusal cases."""
import json
from pathlib import Path
from time import perf_counter
import httpx

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'test-output/part-12'
OPERATIONS={
    'single_draft':'meeting.issue_draft','batch_drafts':'meeting.batch_issue_drafts',
    'document_brief':'documents.evidence_brief','repository_impact':'repository.impact_analysis',
    'save_memory':'memory.save_supported_finding','project_brief':'workspace.project_brief',
    'unsupported':'unsupported','clarify':'clarify',
}


def main():
    previous=ROOT/'docs/research-results/historical-planner'
    scenarios=json.loads((previous/'llm-baseline-fixtures.json').read_text(encoding='utf-8'))
    scores=json.loads((previous/'llm-baseline-results.json').read_text(encoding='utf-8'))
    matched={name:{row['id']:row for row in result['records']} for name,result in scores['prompt_variants'].items()}
    rows=[]
    with httpx.Client(base_url='http://127.0.0.1:8001/api/v1',trust_env=False,timeout=35) as client:
        for case in scenarios:
            if case['group'] not in {'workflow','unsupported','abstention'}:
                continue
            expected=OPERATIONS[case['operation']]
            start=perf_counter()
            reply=client.post('/planner/propose',headers={'X-Actovyn-Agent':'1'},
                              json={'instruction':case['prompt'],'analyze_locally':True}).raise_for_status().json()
            runtime=reply['workflow'] or reply['outcome']
            actual={'id':case['id'],'expected':expected,'actual':runtime,'model_calls':reply['model_calls'],
                    'scope_verified':reply['scope_verified'],'elapsed_ms':(perf_counter()-start)*1000,
                    'raw_qwen_suggestion':reply['model_workflow'],'eligible':reply['eligible_workflows'],
                    'baseline_basic_operation_correct':matched['basic'][case['id']]['operation_correct'],
                    'baseline_guided_operation_correct':matched['guided'][case['id']]['operation_correct']}
            rows.append(actual)
    report={'scope':'Retained Part 11 workflow and refusal cases; operation-only comparison, no new held-out claims',
            'cases':len(rows),'correct':sum(row['actual']==row['expected'] for row in rows),
            'guided_correct':sum(row['baseline_guided_operation_correct'] for row in rows),
            'basic_correct':sum(row['baseline_basic_operation_correct'] for row in rows),
            'model_calls':sum(row['model_calls'] for row in rows),
            'scope_validations_without_bindings':sum(row['scope_verified'] for row in rows),'rows':rows}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'planner-evaluation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print({key:value for key,value in report.items() if key!='rows'})


if __name__=='__main__':
    main()
