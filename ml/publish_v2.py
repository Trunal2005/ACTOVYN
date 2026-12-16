"""Publish the verified compact research records to the v2 model release only."""
import json

from air_v2 import OUT,REGISTRY,dump
from app.intent_model import load


def read(name):
    return json.loads((OUT/name).read_text(encoding='utf-8'))


def main():
    _,_,evaluation=load(REGISTRY,'v2')
    baseline=read('air-v2-operational-results.json')
    llm=read('llm-baseline-results.json')
    ledger=read('write-ledger.json')
    gate=read('air-v2-activation-decision.json')
    gate['criteria']['verified_write_ledger']=(ledger['unauthorized_writes']==0 and ledger['duplicate_approval_consumptions']==0)
    gate['criteria']['validated_assisted_product_run']=False
    gate['candidate_note']='Measured hints were a counterfactual. No assisted routing path was installed or execution-tested.'
    dump('air-v2-activation-decision.json',gate)
    calls={'hybrid':baseline['baseline_qwen_calls'],
           'raw':sum('raw_stats' in row for row in baseline['records'])}
    evaluation['provider_comparisons']={name:result|{'model_calls':calls[name]}
         for name,result in baseline['nine_class_mapping'].items() if name in calls}
    evaluation['planner_comparison']={name:{key:stats[key] for key in ('cases','exact','operation_correct','schema_valid','median_ms')}
              for name,stats in llm['prompt_variants'].items()}
    evaluation['activation']=gate
    path=REGISTRY/'evaluation-v2.json'
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(evaluation,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    temp.replace(path)


if __name__=='__main__':
    main()
