"""Explicitly provision the reviewed Apache-2.0 SmolLM2 checkpoint for local experiments."""
import argparse
from hashlib import sha1, sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen

REVISION = '12fd25f77366fa6b3b4b768ec3050bf629380bac'
BASE = f'https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/resolve/{REVISION}/'
FILES = {
    'config.json': (861,'36293b6099200eb8aeb55ae2c01bca2ba46d80d0'),
    'generation_config.json': (132,'da6c4d71a43aa7e6f785bdbb28ea5025438a73fa'),
    'model.safetensors': (269060552,'5af571cbf074e6d21a03528d2330792e532ca608f24ac70a143f6b369968ab8c'),
    'special_tokens_map.json': (655,'44719d2e365acac0637fd25a3acf46494ca45940'),
    'tokenizer.json': (2104556,'f922b1797f0c88e71addc8393787831f2477a4bd'),
    'tokenizer_config.json': (3764,'8c7b22013909450429303ed10be4398bd63f5457'),
}


def verify(path, limit, expected):
    if not path.is_file() or path.stat().st_size != limit:
        raise ValueError(f'Byte count differs for {path.name}')
    hasher=sha256() if len(expected)==64 else sha1(f'blob {limit}\0'.encode(),usedforsecurity=False)
    with path.open('rb') as file:
        while chunk:=file.read(1024**2):
            hasher.update(chunk)
    if hasher.hexdigest()!=expected:
        raise ValueError(f'Pinned hash differs for {path.name}')


def provision(directory,check):
    if not check:
        directory.mkdir(parents=True,exist_ok=True)
    for name,(size,expected) in FILES.items():
        path=directory/name
        if check or path.exists():
            verify(path,size,expected)
        else:
            with NamedTemporaryFile(dir=directory,prefix='.download-',delete=False) as staging:
                target=Path(staging.name)
                try:
                    with urlopen(Request(BASE+name,headers={'User-Agent':'ACTOVYN local research provisioning'}),timeout=40) as response:
                        consumed=0
                        while chunk:=response.read(1024**2):
                            consumed+=len(chunk)
                            if consumed>size:
                                raise ValueError(f'Unexpected byte count for {name}')
                            staging.write(chunk)
                    staging.close()
                    verify(target,size,expected)
                    target.rename(path)
                finally:
                    staging.close()
                    target.unlink(missing_ok=True)
        print(f'{name} verified {size:,} bytes')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    provision(args.directory,args.check)
