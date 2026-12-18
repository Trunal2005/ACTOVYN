"""Reproducible local evidence verification from external QA and authored cases."""
import json
import hashlib
import random
import sys
from pathlib import Path
from time import perf_counter
from collections import Counter

import numpy as np
import psutil
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, log_loss
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend'))
from app.ave import FEATURES,LABELS,vector,deterministic,probabilities,load_model
from app.evidence_policy import supports


def write(path, data):
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8',newline='\n')


def external(path, rng, source, limit):
    articles=json.loads(path.read_text(encoding='utf-8'))['data']
    result=[]
    for article in articles:
        group=article['title']
        items=[]
        for paragraph in article['paragraphs']:
            text=paragraph['context']
            answers=[a['text'] for q in paragraph['qas'] for a in q.get('answers',[]) if a['text']]
            for q in paragraph['qas']:
                variants=[]
                if q.get('answers'):
                    answer=q['answers'][0]['text']
                    variants.append((answer,'supported','gold span'))
                    wrong=[a for a in answers if a.casefold() not in {v['text'].casefold() for v in q['answers']} and a.casefold() not in answer.casefold()]
                    if wrong: variants.append((rng.choice(wrong),'insufficient','same paragraph alternative, provisional'))
                elif q.get('plausible_answers'):
                    variants.append((q['plausible_answers'][0]['text'],'insufficient','human unanswerable plausible span'))
                for a,label,kind in variants:
                    items.append(dict(id=q['id']+'-'+kind.split()[0],group=group,question=q['question'],answer=a,passage=text,label=label,kind=kind,cohort=source))
        rng.shuffle(items)
        result.extend(items[:limit])
    return result


def synthetic():
    units=('minutes','volts','kilograms','litres')
    families={'train':('pump','valve','crate','furnace','conveyor','tank','motor','press','filter','boiler'),
              'dev':('switch','hopper','fan'),'cal':('chamber','plate','cart'),'test':('winch','sump','lift','rack','vat')}
    for split,names in families.items():
        for index,name in enumerate(names):
            unit=units[index%4]
            for i in range(8):
                number=17+i*3+index
                q=f'What is the actual {name} reading in {unit}?'
                actual=f'{number} {unit}'
                alternate=f'{number+7} {unit}'
                context=f'The {name} reading was recorded. It registered {actual}.' if split=='test' else f'The {name} reading was {actual}.'
                cases=[(q,actual,context,'supported'),(q,alternate,context,'contradicted'),
                       (q,alternate,f'During rehearsal the {name} reading was {alternate}. Actual reading remains unknown.','insufficient'),
                       (q,alternate,f'The {name} reading was not {alternate}.','contradicted'),
                       (f'What is the permitted {name} limit?',actual,f'The maximum permitted {name} limit is {actual}. Actual reading was {alternate}.','supported'),
                       (f'What is the permitted {name} limit?',alternate,f'The maximum permitted {name} limit is {actual}. Actual reading was {alternate}.','contradicted'),
                       (q,actual,f'The {name} reading is unconfirmed. The separate test logged {actual}.','insufficient')]
                for j,(question,answer,passage,label) in enumerate(cases):
                    yield dict(id=f'{name}-{i}-{j}',group=name,question=question,answer=answer,passage=passage,label=label,cohort='actovyn',split=split,kind=str(j))


def matrix(rows):
    return np.asarray([vector(r['question'],r['answer'],r['passage']) for r in rows]),np.asarray([r['label'] for r in rows])


def scores(y,pred):
    report=classification_report(y,pred,labels=list(LABELS),zero_division=0,output_dict=True)
    return {'cases':len(y),'accuracy':float(accuracy_score(y,pred)),
            'macroF1':report['macro avg']['f1-score'],'perClass':{name:report[name] for name in LABELS},
            'confusion':confusion_matrix(y,pred,labels=list(LABELS)).tolist(),
            'falseSupport':int(sum((pred=='supported') & (y!='supported'))),
            'incorrectRefusal':int(sum((pred!='supported') & (y=='supported')))}


class Recorded(MLPClassifier):
    def _initialize(self,y,layer_units,dtype):
        super()._initialize(y,layer_units,dtype)
        self.initial=[v.copy() for v in (*self.coefs_,*self.intercepts_)]


def main(data_dir):
    out=ROOT/'ml/part20'
    rng=random.Random(2020)
    train_file=data_dir/'train-v2.0.json'; dev_file=data_dir/'dev-v2.0.json'
    rows=[]
    for row in external(train_file,rng,'squad',24):
        bucket=int(hashlib.sha256(row['group'].encode()).hexdigest(),16)%10
        row['split']='train' if bucket<7 else 'dev' if bucket<9 else 'cal'
        rows.append(row)
    for row in external(dev_file,rng,'squad',24):
        row['split']='test'
        rows.append(row)
    rows.extend(synthetic())
    partitions={s:[r for r in rows if r['split']==s] for s in ('train','dev','cal','test')}
    group_sets=[{(r['cohort'],r['group']) for r in part} for part in partitions.values()]
    assert sum(map(len,group_sets))==len(set.union(*group_sets))
    write(data_dir/'dataset.json',rows)
    write(out/'dataset-manifest.json',{'files':{p.name:{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in (train_file,dev_file)},'derivedSha256':hashlib.sha256((data_dir/'dataset.json').read_bytes()).hexdigest(),'counts':{s:dict(Counter(r['cohort'] for r in v)) for s,v in partitions.items()},'samples':{s:[r['id'] for r in v if r['cohort']=='squad'] for s,v in partitions.items()}})
    x,y=matrix(partitions['train']); devx,devy=matrix(partitions['dev'])
    start=perf_counter()
    linear=LogisticRegression(max_iter=500, class_weight='balanced',random_state=2020).fit(x,y)
    neural=Recorded(hidden_layer_sizes=(16,),activation='tanh',random_state=2020,batch_size=64,learning_rate_init=.004,max_iter=1)
    losses=[]
    for epoch in range(30):
        neural.partial_fit(x,y,classes=list(LABELS))
        losses.append({'train':float(neural.loss_), 'dev':float(log_loss(devy,neural.predict_proba(devx),labels=list(LABELS)))})
    elapsed=perf_counter()-start
    models={'linear':linear,'neural':neural}
    development={key:float(model.score(devx,devy)) for key,model in models.items()}
    winner=max(development,key=development.get); selected=models[winner]
    weights=[selected.coef_.T] if winner=='linear' else selected.coefs_
    biases=[selected.intercept_] if winner=='linear' else selected.intercepts_
    exported={'features':list(FEATURES),'classes':list(LABELS),'hidden':[] if winner=='linear' else [16], 'layers':[{'weights':w.tolist(),'bias':b.tolist()} for w,b in zip(weights,biases,strict=True)]}
    write(out/'weights.json',exported)
    final=(*neural.coefs_,*neural.intercepts_)
    checksum=lambda tensors:hashlib.sha256(b''.join(v.tobytes() for v in tensors)).hexdigest()
    calx,caly=matrix(partitions['cal']); cp=selected.predict_proba(calx)
    thresholds=[]
    for threshold in (.5,.6,.7,.8,.9,.95):
        mask=cp.max(axis=1)>=threshold
        thresholds.append({'threshold':threshold,'coverage':float(mask.mean()),'error':float((selected.classes_[cp.argmax(axis=1)][mask]!=caly[mask]).mean()) if mask.any() else None})
    manifest={'selected':winner,'developmentAccuracy':development,'parameters':sum(v.size for v in final),'changedParameters':sum(int(np.count_nonzero(a!=b)) for a,b in zip(neural.initial,final,strict=True)),'updates':30*((len(x)+63)//64),'seconds':elapsed,'peakBytes':getattr(psutil.Process().memory_info(),'peak_wset',psutil.Process().memory_info().rss),'initialTensorSha256':checksum(neural.initial),'finalTensorSha256':checksum(final),'loss':losses,'calibration':thresholds,'weightsSha256':hashlib.sha256((out/'weights.json').read_bytes()).hexdigest(),'activation':'research only'}
    write(out/'manifest.json',manifest)
    stored,_=load_model(out)
    assert np.allclose(selected.predict_proba(devx[:50]),[probabilities(stored,v) for v in devx[:50]])
    result={}
    for cohort in ('squad','actovyn'):
        test=[r for r in partitions['test'] if r['cohort']==cohort]; tx,ty=matrix(test)
        result[cohort]={key:scores(ty,model.predict(tx)) for key,model in models.items()}
        result[cohort]['deterministic']=scores(ty,np.asarray([deterministic(r['question'],r['answer'],r['passage']) for r in test]))
        result[cohort]['production filter']=scores(ty,np.asarray(['supported' if supports(r['question'],r['passage'],strict=True) else 'insufficient' for r in test]))
        result[cohort]['keyword']=scores(ty,np.asarray(['supported' if v[1]>=.9 and v[0]>=.3 else 'insufficient' for v in tx]))
    write(out/'evaluation.json',result)
    review=sorted((r for r in synthetic() if r['split']=='test'),key=lambda row:hashlib.sha256(row['id'].encode()).hexdigest())[:56]
    blind=[{'id':f'R{i+1:03d}',**{k:row[k] for k in ('question','answer','passage')}} for i,row in enumerate(review)]
    write(out/'blind-review.json',blind)
    write(out/'review-key.json',{entry['id']:row['label'] for entry,row in zip(blind,review,strict=True)})
    print(json.dumps(result))


if __name__=='__main__':
    main(Path(sys.argv[1]))
