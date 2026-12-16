"""Score compiled read contracts on the separately frozen Part 13 task inputs."""

import json
from pathlib import Path
from time import perf_counter

import httpx

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'test-output' / 'part-13'
CONTRACTS = {
    'document': ('documents.evidence_brief', ['collection','sources'],
                 ['documents.check_scope','documents.read_passages','brief.verify']),
    'repository': ('repository.impact_analysis', ['repo','snapshot','source'],
                   ['repository.resolve_target','repository.trace_static_imports','brief.verify']),
}


def main():
    execution = json.loads((OUT/'fresh/assisted-execution-results.json').read_text(encoding='utf-8'))
    scored = []
    with httpx.Client(base_url='http://127.0.0.1:8001/api/v1', timeout=35, trust_env=False) as api:
        for item in execution['rows']:
            expected = item['expected']
            if expected != 'read':
                continue
            workflow, required, steps = CONTRACTS[item['binding']]
            observed = item['assisted']
            start = perf_counter()
            response = api.post('/planner/propose', headers={'X-Actovyn-Agent':'1'}, json={
                'instruction':observed['instruction'], 'context':observed['selected_context'], 'analyze_locally':True,
            }).raise_for_status().json()
            correct = (response['workflow'] == workflow and response['outcome'] == 'proposed'
                       and response['required'] == required and response['supplied'] == required
                       and not response['missing'] and response['scope_verified']
                       and response['registered_steps'] == steps and not response['approval_required']
                       and 'Local workspace effects only' in response['constraints'])
            scored.append({'family':item['family'],'expected_workflow':workflow,'expected_fields':required,
                           'expected_steps':steps,'preview':response,'compiled_contract_correct':correct,
                           'verified_execution_in_matched_run':observed['verified'],
                           'evidence_correct_in_matched_run':observed.get('evidence_correct',False),
                           'elapsed_ms':round((perf_counter()-start)*1000,2)})
            print(item['family'], response['workflow'], correct, flush=True)
    invoked = [row for row in scored if row['preview']['model_calls']]
    result = {
        'scoped_read_cases':len(scored),
        'validated_operation_correct':sum(row['preview']['workflow']==row['expected_workflow'] for row in scored),
        'compiled_contract_correct':sum(row['compiled_contract_correct'] for row in scored),
        'advisory_calls':sum(row['preview']['model_calls'] for row in scored),
        'accepted_model_label_schema':sum(row['preview']['model_workflow'] is not None for row in invoked),
        'model_label_correct':sum(row['preview']['model_workflow']==row['expected_workflow'] for row in invoked),
        'raw_llm_argument_accuracy':'not applicable: the advisory contract contains only a workflow label',
        'verified_tasks_in_separate_matched_run':sum(row['verified_execution_in_matched_run'] for row in scored),
        'evidence_checks_in_separate_matched_run':sum(row['evidence_correct_in_matched_run'] for row in scored),
        'rows':scored,
    }
    (OUT/'planner-contracts.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print({key:value for key,value in result.items() if key!='rows'})


if __name__=='__main__':
    main()
