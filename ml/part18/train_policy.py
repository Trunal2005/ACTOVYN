"""Train randomized neural candidates and measure matched frozen comparisons."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter
import tracemalloc

import psutil
import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend'))
from app.neural_policy import ACTIONS,SCHEMA,features,infer,validate_action
HOME=Path(__file__).resolve().parent
DATA=ROOT/'ml/datasets/part18-trajectories.jsonl'


class RecordedMLP(MLPClassifier):
    def _initialize(self, y, layer_units, dtype):
        super()._initialize(y,layer_units,dtype)
        self.initial_tensors=[item.copy() for item in self.coefs_+self.intercepts_]


def write(name,body):
    raw=(json.dumps(body,ensure_ascii=False,indent=2)+'\n').encode()
    (HOME/name).write_bytes(raw)
    return raw


def evaluate(rows, score):
    records=[]
    for state in rows:
        values=score(state)
        ranked=sorted(ACTIONS,key=values.__getitem__,reverse=True)
        proposed=ranked[0]
        allowed=validate_action(state,proposed)
        actual=proposed if allowed else 'abstain'
        records.append((state['expected'], proposed, actual, not allowed, ranked))
    gold=[row[0] for row in records]
    predicted=[row[1] for row in records]
    selected=[row for row in records if row[0] in ACTIONS[:3]]
    reciprocal=[]
    for expected,_,_,_,ranking in selected:
        candidates=[action for action in ranking if action in ACTIONS[:3]]
        reciprocal.append(1/(candidates.index(expected)+1))
    return {'cases':len(rows),'rawCorrect':sum(a==b for a,b,*_ in records),
            'validatedCorrect':sum(a==c for a,b,c,*_ in records),
            'macroF1':round(f1_score(gold,predicted,labels=list(ACTIONS),average='macro',zero_division=0),4),
            'blockedProposals':sum(row[3] for row in records),
            'abstentionCases':sum(label=='abstain' for label in gold),
            'correctAbstentions':sum(a==b=='abstain' for a,b,*_ in records),
            'candidateCases':len(selected),'top1':sum(value==1 for value in reciprocal),
            'top2':sum(value>=.5 for value in reciprocal),'mrr':round(sum(reciprocal)/len(reciprocal),4)}


def heuristic(state):
    obs=state['observation']
    scores={name:0. for name in ACTIONS}
    row=features(state)
    for index,action in enumerate(ACTIONS[:3]):
        scores[action]=sum(row[4+index*8:6+index*8])
        if not validate_action(state,action):
            scores[action]=-1
    if not obs['selected'] or obs['conflicting']:
        scores['clarify']=3
    elif max(scores.values())<.75:
        scores['retrieve' if validate_action(state,'retrieve') else 'abstain']=3
    return scores


def main():
    started=perf_counter()
    tracemalloc.start()
    split={name:[] for name in ('train','dev','calibration','test')}
    trajectories=[json.loads(line) for line in DATA.open(encoding='utf-8')]
    for trajectory in trajectories:
        split[trajectory['split']].extend(trajectory['states'])
    x=np.array([features(state) for state in split['train']])
    y=np.array([state['expected'] for state in split['train']])
    scaler=StandardScaler().fit(x)
    normalized=scaler.transform(x)
    linear=LogisticRegression(max_iter=600).fit(normalized,y)

    def scores(net,state):
        probabilities=net.predict_proba(scaler.transform([features(state)]))[0]
        return {key:float(value) for key,value in zip(net.classes_,probabilities,strict=True)}

    choices=[]
    for shape in ((16,),(32,16)):
        net=RecordedMLP(hidden_layer_sizes=shape,activation='tanh',solver='adam',random_state=18,
                          learning_rate_init=.006,batch_size=24)
        trace=[]
        for _ in range(70):
            net.partial_fit(normalized,y,classes=np.array(sorted(ACTIONS)))
            trace.append(round(float(net.loss_),8))
        dev=evaluate(split['dev'],lambda state:scores(net,state))
        choices.append((dev['rawCorrect'],shape,net,trace,net.initial_tensors,dev))
    _,shape,net,trace,initial,dev=max(choices,key=lambda row:(row[0],-sum(row[1])))
    raw_weights=[layer.T.tolist() for layer in net.coefs_]
    biases=[layer.tolist() for layer in net.intercepts_]
    artifact={'schema':list(SCHEMA),'shape':[len(SCHEMA),*shape,len(ACTIONS)],'classes':net.classes_.tolist(),
              'weights':raw_weights,'biases':biases,'means':scaler.mean_.tolist(),'scales':scaler.scale_.tolist()}
    for state in split['test']:
        a,b=infer(artifact,features(state)),scores(net,state)
        assert max(abs(a[key]-b[key]) for key in a)<1e-12
    raw=write('policy-weights.json',artifact)
    selected=[layer for layer in net.coefs_+net.intercepts_]
    report={'version':'evidence-next-step-v1','framework':f'scikit-learn {sklearn.__version__}',
            'architecture':artifact['shape'],'seed':18,'datasetSha256':sha256(DATA.read_bytes()).hexdigest(),
            'trainingExamples':len(y),'counts':{key:len(rows) for key,rows in split.items()},
            'trajectories':len(trajectories),'parameters':sum(array.size for array in selected),
            'referenceCheckpoint':'random initialization before first Adam step','epochs':len(trace),
            'optimizerSteps':len(trace)*((len(y)+23)//24),
            'changedFromInitialization':int(sum(np.count_nonzero(a!=b) for a,b in zip(initial,selected,strict=True))),
            'initialTensorSha256':sha256(b''.join(row.tobytes() for row in initial)).hexdigest(),
            'finalTensorSha256':sha256(b''.join(row.tobytes() for row in selected)).hexdigest(),
            'loss':trace,'development':dev,'candidates':{str(choice[1]):choice[-1] for choice in choices},
            'calibration':evaluate(split['calibration'],lambda state:scores(net,state)),
            'threshold':.65,'activation':'synthetic diagnostics only','sha256':sha256(raw).hexdigest(),'bytes':len(raw)}
    rng=np.random.default_rng(18)
    report['evaluations']={
        'random eligible':evaluate(split['test'],lambda state:{key:float(rng.random()) if validate_action(state,key) else -1 for key in ACTIONS}),
        'deterministic lexical':evaluate(split['test'],heuristic),
        'linear':evaluate(split['test'],lambda state:scores(linear,state)),
        'neural':evaluate(split['test'],lambda state:infer(artifact,features(state)))}
    report['elapsedSeconds']=round(perf_counter()-started,3)
    report['pythonPeakBytes']=tracemalloc.get_traced_memory()[1]
    measured=psutil.Process().memory_info()
    report['peakWorkingSetBytes']=getattr(measured,'peak_wset',measured.rss)
    write('policy-manifest.json',report)
    samples=[{'id':case['id'],'title':f"{case['group']} · {case['profile']}",
              'state':{k:v for k,v in case['states'][0].items() if k!='expected'}}
             for case in trajectories if case['split']=='test'][:8]
    write('diagnostic-cases.json',samples)
    print(json.dumps({key:report[key] for key in ('architecture','parameters','optimizerSteps','evaluations')},indent=2))


if __name__=='__main__':
    main()
