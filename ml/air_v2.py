"""Fit and assess AIR v2 without modifying Part 10 data or model artifacts."""
from collections import Counter
from hashlib import sha256
import json
from statistics import median
from time import perf_counter_ns
import unicodedata

import numpy as np
from scipy.special import softmax
from sklearn.base import clone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import classification_report,confusion_matrix,log_loss
from sklearn.pipeline import FeatureUnion
from threadpoolctl import threadpool_limits

from dataset import CLASSES, RAW, ROOT, records
from train import ANALYZERS,CANDIDATES,TEMPERATURES,intervals,labels,lexical,measure_ms,model_scores,numerical_payload,reliability,score,selective,text
from app.intent_features import normalized
from app.intent_model import infer,load
from app.intent_routing import route_instruction

OUT=ROOT/'test-output/part-11'
REGISTRY=ROOT/'ml/registry'
SOURCE=ROOT/'ml/datasets/intent-v2.txt'
READ_ONLY={'documents.evidence_brief','repository.impact_analysis','workspace.project_brief'}


def dump(name,obj):
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def jsonl(name,rows):
    (OUT/name).write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in rows),encoding='utf-8')


def canonical_prompt(text):
    folded=normalized(text)
    return ' '.join(''.join(' ' if unicodedata.category(char)[0] in {'P','S'} else char for char in folded).split())


def corpus():
    fresh=records(SOURCE,'11')
    historical=records()
    v1=[row for row in historical if row['split']=='train']
    partitions={split:[row for row in fresh if row['split']==split] for split in ('train','dev','cal','test')}
    partitions['train']=v1+partitions['train']
    groups={key:{row['family'] for row in rows} for key,rows in partitions.items()}
    assert len(set.union(*groups.values()))==sum(map(len,groups.values()))
    verify=fresh+historical
    canonical=[canonical_prompt(row['instruction']) for row in verify]
    assert len(canonical)==len(set(canonical))
    signatures={row['id']:set(value.split()) for row,value in zip(verify,canonical)}
    warnings=[]
    for i,left in enumerate(verify):
        for right in verify[i+1:]:
            if left['split']==right['split'] and left['id'][:2]==right['id'][:2]:
                continue
            a,b=signatures[left['id']],signatures[right['id']]
            similarity=len(a&b)/max(1,len(a|b))
            if similarity>=.85:
                warnings.append({'ids':[left['id'],right['id']],'token_jaccard':similarity})
    reports={key:{'rows':len(rows),'families':len(groups[key]),'languages':Counter(row['language'] for row in rows),
                  'classes':Counter(labels(rows))} for key,rows in partitions.items()}
    fingerprint=sha256(SOURCE.read_bytes()+RAW.read_bytes()).hexdigest()
    dump('dataset-v2-summary.json',{'splits':reports,'new_prompts':len(fresh),'reused_v1_train':len(v1),
         'new_languages':Counter(row['language'] for row in fresh),'sha256':fingerprint,'annotation':'author-provisional'})
    dump('dataset-leakage-checks.json',{'exact_normalized_duplicates':0,'cross_partition_family_overlap':0,
         'v1_test_used_for_training':False,'similarity_measure':'NFKC/case-folded punctuation-stripped token Jaccard',
         'similarity_threshold':.85,'perfect_or_near_overlap_flags':warnings,'independent_review':False})
    for split,rows in partitions.items():
        jsonl(f'dataset-{split}-v2.jsonl',rows)
    return partitions,reports,fingerprint


def main():
    shards,splits,fingerprint=corpus()
    train,dev,cal,test=(shards[name] for name in ('train','dev','cal','test'))
    names=[name for name,value in CANDIDATES.items() if value is not None]
    gate=json.loads((ROOT/'ml/air-v2-gate.json').read_text(encoding='utf-8-sig'))
    dump('air-v2-training-config.json',{'models':names,'min_document_frequency':2,'thread_count':1,
         'selection':'development macro F1, then single-draft recall, then declared order',
         'calibration':'temperature fit by log loss, confidence and margin selected on calibration only',
         'risk_target':.05,'gate':gate})
    with threadpool_limits(limits=1):
        fitted,comparison={},{}
        for name in names:
            estimator,features=CANDIDATES[name]
            start=perf_counter_ns()
            vectorizer=FeatureUnion([(key,TfidfVectorizer(analyzer=ANALYZERS[key],min_df=2)) for key in features])
            model=clone(estimator).fit(vectorizer.fit_transform(text(train)),labels(train))
            fit_ms=measure_ms(start)
            dev_prediction=model.predict(vectorizer.transform(text(dev)))
            single=[index for index,value in enumerate(labels(dev)) if value=='meeting.issue_draft']
            comparison[name]={'fit_ms':fit_ms,'dev':score(labels(dev),dev_prediction),
                'dev_single_recall':float(sum(dev_prediction[i]=='meeting.issue_draft' for i in single)/len(single))}
            fitted[name]=(model,vectorizer)
        chosen=max(names,key=lambda name:(comparison[name]['dev']['macro_f1'],comparison[name]['dev_single_recall']))
        model,vectors=fitted[chosen]
        calibration=model_scores(model,vectors.transform(text(cal)))
        temp=min(TEMPERATURES,key=lambda value:log_loss(labels(cal),softmax(calibration/value,axis=1),labels=CLASSES))
        cal_probs=softmax(calibration/temp,axis=1)
        options=[selective(labels(cal),cal_probs,t,m) for t in (.825,.85,.9,.95,.98) for m in (.25,.30,.40)]
        eligible=[row for row in options if row['error'] is not None and row['error']<=.05]
        rule=max(eligible,key=lambda row:row['coverage'],default={'threshold':1.,'minimum_margin':.4})
        threshold,margin=rule['threshold'],rule['minimum_margin']
        start=perf_counter_ns()
        payload=numerical_payload(model,vectors,temp,threshold,margin)
        blob=json.dumps(payload,ensure_ascii=False,separators=(',',':'),sort_keys=True,allow_nan=False).encode()
        if len(blob)>=8_000_000:
            raise ValueError('AIR v2 exceeded the fixed numerical registry budget')
        (REGISTRY/'intent-v2.json').write_bytes(blob)
        manifest={'schema':1,'version':'2.0.0','candidate':chosen,'artifact':'intent-v2.json','size_bytes':len(blob),
                  'sha256':sha256(blob).hexdigest(),'dataset_sha256':fingerprint,'dataset_rows':sum(len(r) for r in shards.values()),
                  'training_library':'scikit-learn 1.7.2','calibration':'temperature scaling','approval_authority':False,
                  'activation':'shadow-only','serialize_ms':measure_ms(start)}
        X=vectors.transform(text(test))
        y=labels(test)
        logits=model_scores(model,X)
        probs=softmax(logits/temp,axis=1)
        raw=softmax(logits,axis=1)
        pred=model.predict(X)
        for name,(candidate,feature_map) in fitted.items():
            comparison[name]['test']=score(y,candidate.predict(feature_map.transform(text(test))))
        v1=load(REGISTRY)[1]
        v1_pred=[infer(v1,row['instruction']).intent for row in test]
        lexical_pred=[lexical(row['instruction']) for row in test]
        comparison['AIR v1']={'test':score(y,v1_pred)}
        comparison['lexical']={'test':score(y,lexical_pred)}
        report=classification_report(y,pred,labels=CLASSES,zero_division=0,output_dict=True)
        v1_report=classification_report(y,v1_pred,labels=CLASSES,zero_division=0,output_dict=True)
        language={}
        for label in ('en','mix','hi'):
            indexes=[i for i,row in enumerate(test) if row['language']==label]
            language[label]=score([y[i] for i in indexes],pred[indexes]) | {'count':len(indexes)}
        matrix=confusion_matrix(y,pred,labels=CLASSES).tolist()
        comparison_record={'selected':chosen,'test_rows':len(test),'models':comparison,'languages':language,
            'group_bootstrap_95':intervals(test,pred),'v1_single_recall':v1_report['meeting.issue_draft']['recall'],
            'v2_single_recall':report['meeting.issue_draft']['recall']}
        calibrated={'temperature':temp,'chosen_threshold':threshold,'chosen_margin':margin,'calibration_rows':len(cal),
            'test_uncalibrated':reliability(y,raw),'test_calibrated':reliability(y,probs),
            'selected_threshold_metrics':selective(y,probs,threshold,margin),
            'risk_coverage':[selective(y,probs,t,margin) for t in (.4,.6,.75,.825,.85,.90,.95,.98,1.)]}
        lookup={label:i for i,label in enumerate(CLASSES)}
        frozen=[dict(id=row['id'],intent=row['intent'],family=row['family'],language=row['language'],
                     v1=v1_pred[i],v2=str(pred[i]),confidence=float(probs[i,lookup[pred[i]]]),
                     calibrated_scores=dict(zip(CLASSES,probs[i].tolist()))) for i,row in enumerate(test)]
        evaluation={'manifest':manifest,'splits':splits,'comparison':comparison_record,'calibration':calibrated,
                    'confusion':{'labels':CLASSES,'counts':matrix},'per_class':{label:report[label] for label in CLASSES}}
        (REGISTRY/'evaluation-v2.json').write_text(json.dumps(evaluation,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        dump('air-v2-comparison.json',comparison_record)
        dump('air-v2-calibration.json',calibrated)
        dump('air-v2-per-class.json',evaluation['per_class'])
        dump('air-v2-manifest.json',manifest)
        jsonl('air-v2-frozen-predictions.jsonl',frozen)
        reloaded=load(REGISTRY,'v2')
        times=[]
        for row,expected in zip(test,frozen):
            result=infer(reloaded[1],row['instruction'],reloaded[0].version)
            assert result.intent==expected['v2']
            assert max(abs(result.scores[label]-expected['calibrated_scores'][label]) for label in CLASSES)<1e-8
            times.append(result.latency_ms)
        dump('air-v2-runtime-parity.json',{'n':len(times),'probability_tolerance':1e-8,'median_ms':median(times),
             'p95_ms':float(np.percentile(times,95))})
        dump('v1-reproduction.json',reproduce(v1))
    print(chosen,comparison[chosen]['test'],manifest['size_bytes'])


def reproduce(v1):
    test=[row for row in records() if row['split']=='test']
    saved=[json.loads(line) for line in (ROOT/'test-output/part-10/frozen-predictions.jsonl').read_text(encoding='utf-8').splitlines()]
    predictions=[infer(v1,row['instruction']) for row in test]
    assert len(saved)==len(test) and all(row['id']==item['id'] for row,item in zip(test,saved))
    differences=sum(pred.intent!=row['prediction'] for pred,row in zip(predictions,saved))
    error=max(abs(pred.scores[key]-row['scores'][key]) for pred,row in zip(predictions,saved) for key in CLASSES)
    manifest,_,_=load(REGISTRY)
    estimator,features=CANDIDATES[manifest.candidate]
    training=[row for row in records() if row['split']=='train']
    vectorizer=FeatureUnion([(kind,TfidfVectorizer(analyzer=ANALYZERS[kind],min_df=1)) for kind in features])
    model=clone(estimator).fit(vectorizer.fit_transform(text(training)),labels(training))
    rebuilt=numerical_payload(model,vectorizer,v1.temperature,v1.threshold,v1.margin)
    rebuilt_blob=json.dumps(rebuilt,ensure_ascii=False,separators=(',',':'),sort_keys=True,allow_nan=False).encode()
    return score(labels(test),[result.intent for result in predictions]) | {'n':len(test),'prediction_differences':differences,
            'maximum_probability_difference':error,'registry_sha256':manifest.sha256,
            'independent_refit_training_rows':len(training),'refit_numeric_sha256':sha256(rebuilt_blob).hexdigest(),
            'refit_identical_to_original':sha256(rebuilt_blob).hexdigest()==manifest.sha256}


if __name__=='__main__':
    main()

