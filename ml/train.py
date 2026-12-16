"""Train local sparse-text classifiers and freeze numerical artifacts, never executable objects."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys
from time import perf_counter_ns

import numpy as np
import sklearn
from scipy.special import softmax
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, log_loss
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import FeatureUnion
from sklearn.svm import LinearSVC
from threadpoolctl import threadpool_limits

from dataset import CLASSES, OUTPUT, RAW, ROOT, records, validate, emit
from app.intent_features import characters, words
from app.intent_routing import route_instruction

SEED = 260916
REGISTRY = ROOT/'ml/registry'
GATE = {'min_macro_f1':.85, 'minimum_group_accuracy':.70,
        'allowed_operational_accuracy_loss':0, 'minimum_model_call_reduction':1,
        'maximum_new_unsupported_routes':0, 'approval_ledger_required':True}
TEMPERATURES = (.2,.3,.45,.65,.85,1.,1.25,1.6,2.,3.)
CANDIDATES = {
    'majority': None,
    'lexical': None,
    'nb-word': (MultinomialNB(alpha=.35),('word',)),
    'lr-word': (LogisticRegression(C=4,random_state=SEED,max_iter=500),('word',)),
    'lr-char': (LogisticRegression(C=4,random_state=SEED,max_iter=500),('char',)),
    'lr-combined': (LogisticRegression(C=4,random_state=SEED,max_iter=500),('word','char')),
    'svm-combined': (LinearSVC(C=1.,random_state=SEED,max_iter=5000),('word','char')),
}
ANALYZERS = {'word':words,'char':characters}


def text(rows):
    return [row['instruction'] for row in rows]


def labels(rows):
    return [row['intent'] for row in rows]


def score(actual, predicted):
    return {'accuracy':float(accuracy_score(actual,predicted)),
            'macro_f1':float(f1_score(actual,predicted,labels=CLASSES,average='macro',zero_division=0))}


def lexical(raw):
    decision=route_instruction(raw)
    if decision.outcome=='supported':
        return decision.workflow
    if decision.outcome in {'denied','unsupported'}:
        return 'unsupported_operation'
    return 'clarification_required'


def model_scores(model, matrix):
    if isinstance(model,MultinomialNB):
        return matrix @ model.feature_log_prob_.T + model.class_log_prior_
    return model.decision_function(matrix)


def measure_ms(start):
    return (perf_counter_ns()-start)/1_000_000


def intervals(rows, predicted):
    groups = {}
    for index,row in enumerate(rows):
        groups.setdefault(row['family'],[]).append(index)
    grouped = list(groups.values())
    target, pred = np.asarray(labels(rows)), np.asarray(predicted)
    generator = np.random.default_rng(SEED)
    samples = []
    for sample in generator.integers(len(grouped),size=(600,len(grouped))):
        indexes = [index for group in sample for index in grouped[group]]
        samples.append([accuracy_score(target[indexes],pred[indexes]),
                        f1_score(target[indexes],pred[indexes],labels=CLASSES,average='macro',zero_division=0)])
    values=np.percentile(samples,[2.5,97.5],axis=0).T
    return dict(zip(('accuracy','macro_f1'),values.tolist()))


def reliability(y, probs):
    confidence=probs.max(axis=1)
    predicted=np.asarray(CLASSES)[probs.argmax(axis=1)]
    correct=predicted==np.asarray(y)
    bins=[]
    for bottom in np.arange(0,1,.2):
        mask=(confidence>=bottom)&(confidence<(bottom+.2) if bottom<.79 else confidence<=1)
        if mask.any():
            bins.append({'start':float(bottom),'count':int(mask.sum()),'confidence':float(confidence[mask].mean()),
                         'accuracy':float(correct[mask].mean())})
    one_hot=(np.asarray(y)[:,None]==np.asarray(CLASSES))
    return {'log_loss':float(log_loss(y,probs,labels=CLASSES)),
            'multiclass_brier':float(np.mean(np.sum((probs-one_hot)**2,axis=1))),
            'ece':sum(row['count']*abs(row['accuracy']-row['confidence']) for row in bins)/len(y),'bins':bins}


def selective(y,probs,threshold,margin=.30):
    ordered=np.sort(probs,axis=1)
    accepted=(ordered[:,-1]>=threshold)&((ordered[:,-1]-ordered[:,-2])>=margin)
    predicted=np.asarray(CLASSES)[probs.argmax(axis=1)]
    return {'threshold':threshold,'minimum_margin':margin,'accepted':int(accepted.sum()),'coverage':float(accepted.mean()),
            'error':float(np.mean(predicted[accepted]!=np.asarray(y)[accepted])) if accepted.any() else None}


def numerical_payload(model,vectors,temperature,threshold,margin=.30):
    coef = model.feature_log_prob_ if isinstance(model,MultinomialNB) else model.coef_
    intercept = model.class_log_prior_ if isinstance(model,MultinomialNB) else model.intercept_
    features, offset = {}, 0
    for key,transformer in vectors.transformer_list:
        extracted={}
        for word,index in transformer.vocabulary_.items():
            extracted[word]=[float(transformer.idf_[index]), *(float(value) for value in coef[:,offset+index])]
        features[key]=extracted
        offset+=len(extracted)
    assert offset==coef.shape[1]
    return {'schema':1,'classes':list(CLASSES),'intercept':intercept.tolist(),
            'temperature':temperature,'threshold':threshold,'margin':margin,'features':features}


def save_model(name, model, vectors, temperature, threshold):
    payload=numerical_payload(model,vectors,temperature,threshold)
    blob=json.dumps(payload,ensure_ascii=False,separators=(',',':'),sort_keys=True,allow_nan=False).encode()
    assert 0<len(blob)<4_000_000
    destination=REGISTRY/'intent-v1.json'
    destination.write_bytes(blob)
    return {'schema':1,'version':'1.0.0','candidate':name,'artifact':'intent-v1.json','size_bytes':len(blob),
            'sha256':sha256(blob).hexdigest(),'dataset_sha256':sha256(RAW.read_bytes()).hexdigest(),
            'dataset_rows':len(records()),'training_library':f'scikit-learn {sklearn.__version__}',
            'calibration':'temperature scaling','approval_authority':False,'activation':'shadow-only'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--validate-only',action='store_true')
    args=parser.parse_args()
    rows=records()
    split_summary=validate(rows)
    if args.validate_only:
        return
    train,dev,cal,test=([r for r in rows if r['split']==split] for split in ('train','dev','cal','test'))
    emit('training-config.json', {'seed':SEED,'threads':1,'candidates':list(CANDIDATES),
         'model_selection':'maximum dev macro F1 then dev accuracy, declared order breaks ties',
         'threshold_selection':'separate calibration set, minimum 0.85 score and 0.30 top-two margin, zero observed accepted errors',
         'activation_gate':GATE,'python':platform.python_version(),'sklearn':sklearn.__version__})
    comparison={}
    fitted={}
    with threadpool_limits(limits=1):
        majority=Counter(labels(train)).most_common(1)[0][0]
        for name,predict in [('majority',lambda group:[majority]*len(group)),
                             ('lexical',lambda group:[lexical(value) for value in text(group)])]:
            comparison[name]={'dev':score(labels(dev),predict(dev)),'test':score(labels(test),predict(test))}
        for name,pair in CANDIDATES.items():
            if pair is None:
                continue
            model,feature_names=pair
            start=perf_counter_ns()
            vectors=FeatureUnion([(kind,TfidfVectorizer(analyzer=ANALYZERS[kind],min_df=1)) for kind in feature_names])
            model.fit(vectors.fit_transform(text(train)),labels(train))
            elapsed=measure_ms(start)
            assert tuple(model.classes_)==CLASSES
            fitted[name]=(model,vectors)
            comparison[name]={'fit_ms':elapsed,'features':
                              sum(len(part.vocabulary_) for _,part in vectors.transformer_list),
                              'dev':score(labels(dev),model.predict(vectors.transform(text(dev))))}
        chosen=max(fitted,key=lambda name:(comparison[name]['dev']['macro_f1'],comparison[name]['dev']['accuracy']))
        selected,vectors=fitted[chosen]
        cal_logits=model_scores(selected,vectors.transform(text(cal)))
        temperature=min(TEMPERATURES,key=lambda value:log_loss(labels(cal),softmax(cal_logits/value,axis=1),labels=CLASSES))
        calibrated=softmax(cal_logits/temperature,axis=1)
        eligible=[value for value in (.85,.90,.95,.98) if selective(labels(cal),calibrated,value)['error']==0]
        threshold=min(eligible,default=1.0)
        start=perf_counter_ns()
        manifest=save_model(chosen,selected,vectors,temperature,threshold)
        manifest['serialize_ms']=measure_ms(start)
        results={}
        for name,(model,features) in fitted.items():
            predictions=model.predict(features.transform(text(test)))
            comparison[name]['test']=score(labels(test),predictions)
            results[name]=predictions
        prediction=results[chosen]
        logits=model_scores(selected,vectors.transform(text(test)))
        probabilities=softmax(logits/temperature,axis=1)
        ordinary=softmax(logits,axis=1)
        actual=labels(test)
        classifier=classification_report(actual,prediction,labels=CLASSES,zero_division=0,output_dict=True)
        groups={}
        for language in ('en','mix','hi'):
            indexes=[index for index,item in enumerate(test) if item['language']==language]
            groups[language]=score([actual[i] for i in indexes],prediction[indexes]) | {'count':len(indexes)}
        matrix=confusion_matrix(actual,prediction,labels=CLASSES).tolist()
        comparison_result={'selected':chosen,'test_rows':len(test),'models':comparison,'languages':groups,
                           'group_bootstrap_95':intervals(test,prediction)}
        calibration={'temperature':temperature,'chosen_threshold':threshold,'calibration_rows':len(cal),
                     'test_uncalibrated':reliability(actual,ordinary),'test_calibrated':reliability(actual,probabilities),
                     'selected_threshold_metrics':selective(actual,probabilities,threshold),
                     'risk_coverage':[selective(actual,probabilities,t) for t in (.3,.5,.65,.75,.85,.90,.95,.98,1.)]}
        emit('model-comparison.json',comparison_result)
        emit('classification-report.json',classifier)
        emit('confusion-matrix.json',{'labels':CLASSES,'counts':matrix})
        emit('calibration-results.json',calibration)
        emit('ablation-results.json',{name:comparison[name] for name in ('lr-word','lr-char','lr-combined')})
        emit('model-manifest.json',manifest)
        with (OUTPUT/'frozen-predictions.jsonl').open('w',encoding='utf-8') as stream:
            for index,row in enumerate(test):
                stream.write(json.dumps({'id':row['id'],'intent':row['intent'],'language':row['language'],'family':row['family'],
                    'prediction':str(prediction[index]),'confidence':float(probabilities[index].max()),
                    'scores':dict(zip(CLASSES,probabilities[index].tolist()))},ensure_ascii=False)+'\n')
        laboratory={'manifest':manifest,'splits':split_summary,'comparison':comparison_result,'calibration':calibration,
                    'confusion':{'labels':CLASSES,'counts':matrix},'per_class':{label:classifier[label] for label in CLASSES}}
        (REGISTRY/'evaluation-v1.json').write_text(json.dumps(laboratory,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'selected':chosen,'frozen':comparison[chosen]['test'],'threshold':threshold,'size':manifest['size_bytes']}))


if __name__=='__main__':
    main()

