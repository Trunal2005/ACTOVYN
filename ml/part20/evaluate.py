"""Independent report on the saved model, human-only cases, and selectivity."""
import json
import math
import re
from collections import Counter
from pathlib import Path
import sys

import numpy as np
from train import ROOT, matrix, scores, write
from app.ave import load_model, probabilities, LABELS
from app.evidence_policy import keywords


def main(data):
    rows=json.loads(data.read_text(encoding='utf-8'))
    model,_=load_model()
    training={r['passage'] for r in rows if r['split']=='train'}
    tokens=lambda text: re.findall(r'[^\W_]+',text.casefold())
    frequencies=Counter(word for text in training for word in set(tokens(text)))
    avg=sum(len(tokens(text)) for text in training)/len(training)
    def bm25(row):
        text=tokens(row['passage']);counts=Counter(text)
        s=0
        for word in keywords(row['question']+' '+row['answer']):
            tf=counts[word]
            if tf:
                idf=math.log(1+(len(training)-frequencies[word]+.5)/(frequencies[word]+.5))
                s+=idf*tf*2.2/(tf+1.2*(.25+.75*len(text)/avg))
        return s
    dev=[r for r in rows if r['split']=='dev']; dy=np.array([r['label'] for r in dev]); ds=np.array([bm25(r) for r in dev])
    threshold=max(range(1,30),key=lambda t:float(np.mean(np.where(ds>=t,'supported','insufficient')==dy)))
    cohorts={'squad_all':[r for r in rows if r['split']=='test' and r['cohort']=='squad'],
             'squad_human_span_only':[r for r in rows if r['split']=='test' and r['cohort']=='squad' and r['kind']!='same paragraph alternative, provisional'],
             'actovyn':[r for r in rows if r['split']=='test' and r['cohort']=='actovyn']}
    result={}
    for name,part in cohorts.items():
        x,y=matrix(part); p=np.array([probabilities(model,v) for v in x]); predicted=np.array(LABELS)[p.argmax(axis=1)]
        target=np.array([LABELS.index(v) for v in y]); onehot=np.eye(3)[target]
        curve=[]
        for t in (.5,.6,.7,.8,.9,.95):
            accept=p.max(axis=1)>=t
            curve.append({'threshold':t,'coverage':float(accept.mean()),'risk':float((predicted[accept]!=y[accept]).mean()) if accept.any() else None,'falseSupport':int(sum(accept&(predicted=='supported')&(y!='supported'))),'incorrectRefusal':int(sum((~accept | (predicted!='supported'))&(y=='supported')))})
        result[name]={'neural':scores(y,predicted),'majorityInsufficient':scores(y,np.repeat('insufficient',len(y))), 'bm25':scores(y,np.where(np.array([bm25(r) for r in part])>=threshold,'supported','insufficient')),'brier':float(np.mean(np.sum((p-onehot)**2,axis=1))),'riskCoverage':curve}
    result['bm25ThresholdFromDev']=threshold
    write(ROOT/'ml/part20/selectivity.json',result)
    print({k:v['neural']['accuracy'] for k,v in result.items() if isinstance(v,dict)})


if __name__=='__main__': main(Path(sys.argv[1]))
