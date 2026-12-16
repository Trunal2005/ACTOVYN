"""Compare transcript-grounded extraction on untouched text and measured ASR output."""
import json
from pathlib import Path
from time import perf_counter

import httpx

ROOT=Path(__file__).resolve().parents[2]/'test-output'/'part-05'
FROZEN=[
    ('studio materials','Please label the archive envelopes. The team approved the second layout.',
     [('action','label the archive envelopes',None,None),('decision','approved the second layout',None,None)]),
    ('inventory commitment','Leena Ortiz will audit the equipment list by Thursday.',
     [('action','audit the equipment list','Leena Ortiz','Thursday')]),
    ('venue proposal','I suggest using the west entrance. The delivery lane is blocked.',
     [('proposal','using the west entrance',None,None),('blocker','delivery lane is blocked',None,None)]),
]


def main():
    report=[]
    with httpx.Client(base_url='http://127.0.0.1:8000/api/v1',trust_env=False,timeout=190) as client:
        collection=client.post('/collections',json={'name':'Part 05 evaluation'}).json()['id']
        try:
            cases=[('frozen',*case) for case in FROZEN]
            speech=json.loads((ROOT/'speech-comparison.json').read_text(encoding='utf-8'))
            comparison=next(row for row in speech if row['case']=='english-development' and 'small' in row['model'])
            expected=[('action','send the updated invoice',None,None),('action','check the ledger','Maya Patel','Friday')]
            cases.extend([('development','English reference',comparison['reference'],expected),('development','English ASR',comparison['output'],expected)])
            for split,name,text,checks in cases:
                created=client.post('/meetings/transcript',params={'collection':collection},json={'title':name,'text':text})
                created.raise_for_status()
                path=f"/meetings/{created.json()['id']}"
                begin=perf_counter()
                response=client.post(path+'/analyze',params={'collection':collection})
                findings=client.get(path,params={'collection':collection}).json()['findings']
                scores=[any(item['kind']==kind and wording in item['quote'].casefold() and item['owner']==owner and item['deadline']==deadline for item in findings)
                        for kind,wording,owner,deadline in checks]
                report.append({'split':split,'case':name,'http':response.status_code,'elapsed_s':round(perf_counter()-begin,3),
                               'passed':sum(scores),'checks':len(scores),'findings':findings})
                (ROOT/'meeting-analysis-frozen-v2.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
                print(split,name,sum(scores),len(scores),flush=True)
        finally:
            client.delete(f'/collections/{collection}',params={'confirm':collection}).raise_for_status()


if __name__=='__main__':
    main()
