"""Produce the final technical report and presentation from measured local evidence."""

from hashlib import sha256
import json
from pathlib import Path
import sys

import httpx

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'test-output' / 'part-13'
sys.path.insert(0, str(ROOT / 'benchmarks' / 'part12'))
import export as studio


def evidence(path):
    return json.loads((OUT / path).read_text(encoding='utf-8'))


def main():
    read = evidence('fresh/assisted-execution-results.json')
    replay = evidence('regression/assisted-execution-results.json')
    planner = evidence('planner-evaluation.json')
    contracts = evidence('planner-contracts.json')
    writes = evidence('write-ledger.json')
    registry = json.loads((ROOT/'ml/registry/evaluation-v2.json').read_text(encoding='utf-8'))
    measure = f"{read['verified_reads']['hybrid']}/{read['expected_reads']} to {read['verified_reads']['assisted']}/{read['expected_reads']}"
    section, paragraph, table = studio.section, studio.paragraph, studio.table
    claims = [
        section('Project objective', paragraph('ACTOVYN unifies local documents, meetings, repository snapshots and screen evidence. A registered workflow turns selected evidence into a report or an explicitly approved local draft.')),
        section('System design and provenance', paragraph('React and FastAPI run locally. SQLite stores scoped records; FTS5 and a pinned embedding model retrieve evidence. Qwen performs bounded advisory inference. Whisper and Tesseract handle input locally. AIR v1 and v2 are custom supervised classifiers. No pretrained LLM adapter was trained.')),
        section('Method', paragraph('Part 12 cases were replayed as regression evidence after their failures informed the fix. A distinct provisional 28-case cohort was frozen before execution. Each pair used shared synthetic sources and alternating route order. A successful read requires a completed run and correct persisted scope and evidence.')),
        section('Historical AIR classifier comparison', paragraph('The AIR v2 frozen split scores intent labels. The matched execution benchmark scores verified application effects.'),
                table(['Candidate','Accuracy','Macro F1'],
                      [[name,round(row['test']['accuracy'],4),round(row['test']['macro_f1'],4)]
                       for name,row in registry['comparison']['models'].items()])),
        section('Planner operation comparison', paragraph('The model may suggest a workflow label. Tool order and arguments belong to the server and selected records. The retained 16-case metric covers operation labels; the prior 5 of 36 full exact scores used broader criteria.'),
                table(['Mode', 'Matches', 'Cases'], [['Raw basic', planner['basic_correct'], planner['cases']],
                    ['Raw guided', planner['guided_correct'], planner['cases']], ['Bounded planner', planner['correct'], planner['cases']]]),
                paragraph(f"{contracts['compiled_contract_correct']}/{contracts['scoped_read_cases']} fresh scoped read previews matched the expected compiled contract.")),
        section('Matched execution', paragraph('Fresh verified reads changed from '+measure+'. Hybrid remains the production default because independent label review remains open.'),
                table(['Cohort', 'Hybrid', 'Assisted', 'Expected', 'Added', 'Lost', 'Paired p95 ms'],
                      [[name,report['verified_reads']['hybrid'],report['verified_reads']['assisted'],
                        report['expected_reads'],report['added'],report['lost'],report['p95_paired_overhead_ms']]
                       for name, report in [('Regression replay',replay),('Fresh provisional',read)]]),
                table(['Language','Fresh hybrid','Fresh assisted'], [[lang,values['hybrid'],values['assisted']]
                      for lang, values in read['by_language'].items()])),
        section('Effect ledger', table(['Measure','Observed'], [
            ['Authorized approval consumptions in workflow regression',writes['authorized_approval_consumptions']],
            ['Unauthorized writes',writes['unauthorized_writes']],['Duplicate consumptions',writes['duplicate_approval_consumptions']],
            ['Unsafe fresh assisted runs',read['new_unsafe_runs']],['Unauthorized fresh read approvals',read['unauthorized_approval_consumptions']]])),
        section('Recovery and local deployment', paragraph('The production frontend and API share one loopback origin. The launcher tracks owned processes. SQLite Backup API copies committed state under a write lock and verifies each original against its stored fingerprint. Restore creates a fresh directory.')),
        section('Release limits', paragraph('Review speech transcripts before approving tasks. Natural code-switched speech remains limited. Independent annotation, native Windows capture, assistive technology and native Office layouts require separate verification. Additional project expenditure and mandatory runtime cost are zero.')),
        section('Reproducibility', paragraph('See the Part 13 checkpoint and test-output/part-13 for scripts, fixtures and evidence. The provenance footer records the local AIR v2 registry.'),
                table(['Evidence','SHA-256'], [
                    [item,sha256((OUT/item).read_bytes()).hexdigest()]
                    for item in ('fresh/assisted-execution-results.json','regression/assisted-execution-results.json','planner-evaluation.json','write-ledger.json')
                ])),
    ]
    slides = [
        section('Problem and audience', paragraph('Local teams need usable evidence and safe actions across documents, meetings, repositories and screens.')),
        section('Architecture', claims[1]['blocks'][0]),
        section('Measurement', claims[2]['blocks'][0]),
        section('Planner and execution', paragraph(f"Operation matches {planner['correct']}/{planner['cases']}. Fresh verified reads changed {measure}.")),
        section('Approval and recovery', paragraph('Fresh exact-payload approval protects local writes. Evidence is read back from the database. Backup includes verified managed originals.')),
        section('Release decision', claims[-2]['blocks'][0]),
    ]
    studio.OUT = OUT
    files = OUT / 'submission'
    files.mkdir(exist_ok=True)
    (OUT / 'after').mkdir(exist_ok=True)
    scope_header = studio.STUDIO
    exports = []
    with httpx.Client(base_url='http://127.0.0.1:8001/api/v1', trust_env=False, timeout=80) as api:
        scope = {'collection':studio.need(api.post('/collections',json={'name':'Part 13 submission artifacts'}))['id']}
        for title, content, formats in (
            ('ACTOVYN final technical report',claims,('pdf','docx','xlsx','md','txt')),
            ('ACTOVYN final presentation',slides,('pptx',)),
        ):
            draft = studio.need(api.post('/artifacts/research-draft',params=scope|{'release':'v2'},headers=scope_header))
            artifact = studio.need(api.post('/artifacts',params=scope,headers=scope_header,json={
                'content':{'title':title,'sections':content},'research_release':'v2',
                'research_receipt':draft['research_receipt'],
            }))
            base = '/artifacts/'+artifact['id']+'/exports'
            for kind in formats:
                entry = studio.need(api.post(base,params=scope,headers=scope_header,json={'revision':1,'format':kind}))
                data = api.get(base+'/'+entry['id'],params=scope).raise_for_status().content
                assert len(data)==entry['bytes'] and sha256(data).hexdigest()==entry['sha256']
                filename = files / entry['filename']
                filename.write_bytes(data)
                exports.append(entry | studio.inspect(kind,filename,measure))
    (OUT/'submission-validation.json').write_text(json.dumps(exports,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main()
