"""Replay the frozen Part 20 cohort and trace every actual learned refusal."""
from collections import Counter
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'ml/part20'))
from benchmark import scenarios, Store, seed, audit_state, registered
from app import ave_read
from app.ave import FEATURES, LABELS, probabilities


def main(output):
    model,_=registered()
    historical=json.loads((ROOT/'ml/part20/closed-loop.json').read_text(encoding='utf-8'))['methods']
    rows=[]
    with TemporaryDirectory(prefix='actovyn-part21-') as directory:
        store=Store(Path(directory));store.initialize()
        cases=[(case,*seed(store,case)) for case in scenarios()]
        before=audit_state(store)
        for case,query,wanted in cases:
            result={}; trace=[]
            def trace_prediction(weights,features):
                scores=probabilities(weights,features)
                trace.append({'features':dict(zip(FEATURES,features,strict=True)), 'probabilities':dict(zip(LABELS,scores,strict=True)), 'class':LABELS[max(range(len(scores)),key=scores.__getitem__)]})
                return scores
            for name,weights in [('deterministic',None),('ave',model)]:
                start=perf_counter()
                with store.connect() as db:
                    db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
                    with patch.object(ave_read,'probabilities',side_effect=trace_prediction):
                        value=ave_read.read_chain(db,query,case['subject'],case['unit'],fts=store.fts,owner_hop=case['hop'],model=weights)
                cited={hit['source_id'] for hit in value['citations']}
                correct=value['outcome']==case['outcome'] and value['value']==case['value'] and (case['outcome']=='abstain' or wanted<=cited)
                result[name]={'outcome':value['outcome'],'value':value['value'],'correct':correct,'steps':value['steps'],'citations':sorted(cited),'milliseconds':(perf_counter()-start)*1000}
            row={'id':case['id'],'expected':case['outcome'],'expectedValue':case['value'],'routes':result,'scores':trace}
            if result['deterministic']['correct'] and not result['ave']['correct'] and case['outcome']=='answer':
                row['refusalCause']='classification rejected a deterministically extracted measurement' if trace and all(t['class']!='supported' for t in trace) else 'unresolved'
            rows.append(row)
        assert before==audit_state(store)
    totals={name:sum(row['routes'][name]['correct'] for row in rows) for name in ('deterministic','ave')}
    assert all(totals[name]==historical['improved' if name=='deterministic' else 'ave']['correct'] for name in totals)
    failures=[row for row in rows if 'refusalCause' in row]
    output.write_text(json.dumps({'cases':len(rows),'correct':totals, 'refusals':failures,'causeCounts':dict(Counter(row['refusalCause'] for row in failures)),'ledgerUnchanged':True,'rows':rows}, indent=2)+'\n',encoding='utf-8',newline='\n')
    print(totals,len(failures),Counter(row['refusalCause'] for row in failures))


if __name__=='__main__':main(Path(sys.argv[1]))
