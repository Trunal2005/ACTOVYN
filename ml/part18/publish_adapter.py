"""Publish verified small numerical adapter tensors and measured research receipts."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from safetensors.torch import load_file, save_file
import torch

HOME=Path(__file__).resolve().parent


def write(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')


def restore(path, output):
    if path.stat().st_size>3_000_000:
        raise ValueError('Adapter interchange file exceeds local budget')
    records=json.loads(path.read_text(encoding='utf-8'))
    weights={}
    if len(records)!=16:
        raise ValueError('Incorrect tensor count')
    for key,entry in records.items():
        shape=entry['shape']
        values=entry['values']
        if (len(shape)!=2 or any(type(n) is not int or not 1<=n<=1024 for n in shape)
                or 4 not in shape or shape[0]*shape[1]!=len(values)):
            raise ValueError('Incompatible adapter tensor size')
        tensor=torch.tensor(values,dtype=torch.float32).reshape(shape)
        if not torch.isfinite(tensor).all():
            raise ValueError('Nonfinite adapter parameters')
        weights[key]=tensor
    save_file(weights,output)


def publish(directory):
    training=json.loads((directory/'training.json').read_text(encoding='utf-8'))
    evaluation=json.loads((directory/'evaluation.json').read_text(encoding='utf-8'))
    path=directory/'smollm2-actovyn-lora.safetensors'
    if (not training['reloadVerified'] or not training['disableRestoresBase']
            or training['experiment']!='pilot' or sha256(path.read_bytes()).hexdigest()!=training['sha256']):
        raise ValueError('Missing genuine pilot evidence or adapter hash mismatch')
    tensors=load_file(path,device='cpu')
    exported={key:{'shape':list(value.shape),'values':value.flatten().tolist()} for key,value in tensors.items()}
    artifact=HOME/'smollm2-lora-weights.json'
    artifact.write_text(json.dumps(exported,separators=(',',':'))+'\n',encoding='utf-8',newline='\n')
    with TemporaryDirectory() as output:
        restored_path=Path(output)/'restored.safetensors'
        restore(artifact,restored_path)
        reconstructed=load_file(restored_path,device='cpu')
        assert all(torch.equal(tensors[key],reconstructed[key]) for key in tensors)
    training['publicArtifact']={'name':artifact.name,'bytes':artifact.stat().st_size,
                                 'sha256':sha256(artifact.read_bytes()).hexdigest(),'float32RoundTripVerified':True}
    write(HOME/'adapter-training.json',training)
    write(HOME/'adapter-evaluation.json',evaluation)
    summary={key:training[key] for key in ('base','revision','rank','trainableParameters','optimizerSteps','trainSeconds',
                                           'peakWorkingSetBytes','parametersChanged','validationBefore','validationAfter',
                                           'publicArtifact','activation')}
    summary['metrics']={name:{'cases':record['count'],**record['metrics']} for name,record in evaluation.items()}
    pairs=[]
    for index in range(min(6,len(evaluation['adapter']['rows']))):
        learned=evaluation['adapter']['rows'][index]
        base=evaluation['base_structured']['rows'][index]
        pairs.append({'id':learned['case'],'base':base['raw'],'adapter':learned['raw']})
    summary['examples']=pairs
    write(HOME/'adapter-summary.json',summary)
    print('Published numerical adapter with an exact float32 tensor round-trip.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path',type=Path)
    parser.add_argument('--restore',type=Path)
    args=parser.parse_args()
    if args.restore:
        restore(args.path,args.restore)
    else:
        publish(args.path)
