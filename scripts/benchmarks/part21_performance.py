"""Measure local native speech and a pinned Qwen synthetic request."""
import json
from pathlib import Path
from time import perf_counter
import httpx


def main():
    out=Path('../../part-21')
    report={}
    with httpx.Client(base_url='http://127.0.0.1:8021/api/v1',trust_env=False,timeout=100) as api:
        collection=api.post('/collections',json={'name':'Part 21 speech performance'}).raise_for_status().json()['id']
        audio=Path('../../part-05/fixtures/english.wav').read_bytes()
        uploaded=api.post('/meetings/audio',params={'collection':collection,'title':'Synthetic invoice','language':'en'},headers={'Content-Type':'audio/wav'},content=audio).raise_for_status().json()
        start=perf_counter();reply=api.post('/meetings/'+uploaded['id']+'/transcribe',params={'collection':collection,'language':'en'});reply.raise_for_status()
        elapsed=perf_counter()-start
        detail=api.get('/meetings/'+uploaded['id'],params={'collection':collection}).raise_for_status().json()
        report['whisper']={'seconds':elapsed,'segments':len(detail['segments']),'audioBytes':len(audio),'durationMs':uploaded.get('duration_ms'),'containsExpectedInvoice':any('invoice' in row['text'].lower() for row in detail['segments'])}
    with httpx.Client(base_url='http://127.0.0.1:11435',trust_env=False,timeout=90) as api:
        name='qwen3:1.7b';digest='8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7';models=api.get('/api/tags').raise_for_status().json()['models']
        if not any(row['name']==name and row['digest']==digest for row in models):raise RuntimeError('Pinned model is not available')
        t=perf_counter();response=api.post('/api/chat',json={'model':name,'messages':[{'role':'user','content':'Reply with exactly one word: READY'}],'stream':False,'think':False,'keep_alive':'10s','options':{'num_thread':4,'num_gpu':0,'num_ctx':2048,'num_predict':8,'temperature':0}}).raise_for_status().json()
        report['qwen']={'wallSeconds':perf_counter()-t,'loadSeconds':response.get('load_duration',0)/1e9,'promptEvaluationSeconds':response.get('prompt_eval_duration',0)/1e9,'generationSeconds':response.get('eval_duration',0)/1e9,'outputTokens':response.get('eval_count'),'response':response['message']['content'],'device':'CPU, four threads'}
    (out/'provider-performance.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(report)


if __name__=='__main__':main()
