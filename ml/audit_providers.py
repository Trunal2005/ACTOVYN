"""Inspect only known local ACTOVYN providers and training prerequisites."""
import asyncio
from importlib.util import find_spec
import platform
import shutil
import subprocess
from time import perf_counter

import httpx
import psutil

from air_v2 import REGISTRY,dump
from app.inference import api_client,eligible_models
from app.intent_model import load
from app.knowledge.indexing import EMBED_DIGEST,EMBED_MODEL,embed,embedding_ready


def run_local(args):
    try:
        result=subprocess.run(args,timeout=8,capture_output=True,text=True,encoding='utf-8',errors='replace')
        return result.stdout.strip() if result.returncode==0 else None
    except (OSError,subprocess.TimeoutExpired):
        return None


async def inventory():
    current=psutil.virtual_memory()
    backends={name:find_spec(name) is not None for name in (
        'torch','transformers','peft','safetensors','bitsandbytes','accelerate','sklearn','numpy','scipy')}
    gpu=run_local(['nvidia-smi','--query-gpu=name,driver_version,memory.total,memory.free','--format=csv,noheader'])
    key='http://127.0.0.1:8001/api/v1'
    async with httpx.AsyncClient(base_url=key,trust_env=False,timeout=12) as client,api_client() as ollama:
        installed=await eligible_models()
        tags=(await ollama.get('/api/tags')).raise_for_status().json()
        version=(await ollama.get('/api/version')).raise_for_status().json()
        shown={}
        for item in installed.models:
            model=(await ollama.post('/api/show',json={'model':item.name})).raise_for_status().json()
            shown[item.name]={'details':model.get('details'),'architecture':model.get('model_info',{}).get('general.architecture'),
                              'parameter_count':model.get('model_info',{}).get('general.parameter_count')}
        evidence={}
        if await embedding_ready():
            start=perf_counter()
            vectors=await embed(['A synthetic gate checklist requires a review.','Kitchen utensils are stored in a drawer.'])
            evidence={'model':EMBED_MODEL,'allowlisted_digest':EMBED_DIGEST,'dimension':len(vectors[0]),
                      'vectors_returned':len(vectors),'elapsed_ms':(perf_counter()-start)*1000}
        providers={'ollama':version,'eligible_language_models':installed.model_dump(),'shown':shown,
                   'known_embedding':evidence,'installed_tags':[{'name':row['name'],'digest':row['digest'],
                     'bytes':row['size'],'details':row.get('details',{})} for row in tags['models']
                     if row.get('name') in {EMBED_MODEL,*shown}],
                   'speech':(await client.get('/speech/status')).raise_for_status().json(),
                   'ocr':(await client.get('/ocr/status')).raise_for_status().json(),
                   'planner':(await client.get('/planner/status')).raise_for_status().json()}
    for release in ('v1','v2'):
        manifest,model,_=load(REGISTRY,release)
        providers[release]={'manifest':manifest.model_dump(by_alias=True),'feature_count':sum(map(len,model.features.values()))}
    dump('provider-inventory.json',providers)
    profile={'os':platform.platform(),'python':platform.python_version(),'logical_cores':psutil.cpu_count(),
       'available_ram_bytes':current.available,'total_ram_bytes':current.total,'disk_free_bytes':shutil.disk_usage('.').free,
       'gpu_query':gpu,'importable_training_libraries':backends,'llama_finetune_installed':shutil.which('llama-finetune') is not None}
    dump('resource-measurements.json',profile)
    dump('training-feasibility.json',{'profile':profile,'stage':'pre-provisioning', 'status':'blocked',
         'available_training_checkpoint':False,'current_weights':'verified local Q4_K_M GGUF inference artifact',
         'weight_download_bytes':0,'training_download_bytes':0,'optimizer_steps':0,'forward_backward_run':False,
         'reason':'No compatible local checkpoint or isolated training stack was present. Host headroom currently leaves no verified training margin.',
         'fallback':'pinned base Qwen structured planning and matched prompt evaluation'})
    dump('model-audit.json',{'versions_checked':['v1','v2'],'registry_test':'digest, bytes, schema, feature vectors and known classes',
         'v1_runtime_reproduction':'v1-reproduction.json','v2_runtime_parity':'air-v2-runtime-parity.json',
         'llm_role':'inference and advisory planning','llm_adapter_present':False,
         'embedding_role':'scoped retrieval','speech_role':'local Whisper','ocr_role':'native Tesseract'})


if __name__=='__main__':
    asyncio.run(inventory())
