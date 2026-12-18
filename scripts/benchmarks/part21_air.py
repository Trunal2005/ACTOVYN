"""Fresh prediction replay of frozen intent cases, with matched hybrid subset."""
import json
from pathlib import Path
import sys
from time import perf_counter
from collections import Counter
from math import sqrt
from statistics import median

import httpx

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'ml'))
from dataset import records,CLASSES
from app.intent_model import load,infer


def measure(rows):
    n=len(rows);correct=sum(r['expected']==r['predicted'] for r in rows);p=correct/n
    z=1.96;denom=1+z*z/n;centre=(p+z*z/(2*n))/denom;half=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/denom
    classes={}
    for label in sorted(CLASSES):
        tp=sum(r['expected']==label==r['predicted'] for r in rows)
        support=sum(r['expected']==label for r in rows);predicted=sum(r['predicted']==label for r in rows)
        precision=tp/max(1,predicted);recall=tp/max(1,support)
        classes[label]={'support':support,'precision':precision,'recall':recall,'f1':2*precision*recall/(precision+recall) if precision+recall else 0}
    return {'cases':n,'correct':correct,'accuracy':p,'wilson95':[centre-half,centre+half],'macroF1':sum(row['f1'] for row in classes.values())/len(classes),'medianMs':median(row['ms'] for row in rows),'perClass':classes,'rows':rows}


def main():
    cohort=[row for row in records(ROOT/'ml/datasets/intent-v2.txt','11') if row['split']=='test']
    groups=Counter();subset=[]
    for row in cohort:
        if groups[row['intent']]<2:subset.append(row);groups[row['intent']]+=1
    report={};predictions={}
    for release in ('v1','v2'):
        manifest,model,_=load(ROOT/'ml/registry',release)
        rows=[]
        for item in cohort:
            started=perf_counter();prediction=infer(model,item['instruction'],manifest.version)
            rows.append({'id':item['id'],'expected':item['intent'],'predicted':prediction.intent,'ms':(perf_counter()-started)*1000})
        predictions[release]=rows;report[release]=measure(rows)
    report['matched63']={'v1OnlyCorrect':sum(a['predicted']==a['expected'] and b['predicted']!=b['expected'] for a,b in zip(predictions['v1'],predictions['v2'],strict=True)), 'v2OnlyCorrect':sum(b['predicted']==b['expected'] and a['predicted']!=a['expected'] for a,b in zip(predictions['v1'],predictions['v2'],strict=True))}
    with httpx.Client(base_url='http://127.0.0.1:8021/api/v1',trust_env=False,timeout=45) as api:
        rows=[]
        for item in subset:
            started=perf_counter();reply=api.post('/agent/route',headers={'X-Actovyn-Agent':'1'},json={'instruction':item['instruction'],'routing_mode':'hybrid'})
            body=reply.json() if reply.is_success else {}
            predicted=body.get('workflow') if body.get('outcome')=='supported' else 'unsupported_operation' if body.get('outcome') in ('unsupported','denied') else 'clarification_required' if reply.is_success else 'unavailable'
            rows.append({'id':item['id'],'expected':item['intent'],'predicted':predicted,'outcome':body.get('outcome'),'calls':body.get('model_calls'),'ms':(perf_counter()-started)*1000})
        report['hybridSubset']=measure(rows)
    ids={item['id'] for item in subset}
    report['matchedSubset']={release:measure([row for row in values if row['id'] in ids]) for release,values in predictions.items()}
    out=Path('../../part-21/air-replay.json');out.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print({k:(r['correct'],r['cases']) for k,r in report.items() if isinstance(r,dict) and 'correct' in r})


if __name__=='__main__':main()
