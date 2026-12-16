"""Explicitly download and verify public demonstration assets for offline playback."""
import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[2]
RELEASE='https://github.com/Trunal2005/ACTOVYN/releases/download/v0.1.0-rc.1/'
FILENAMES={'full':'ACTOVYN-full-walkthrough.mp4','short':'ACTOVYN-product-showcase.mp4'}


def provision(destination,selection):
    metadata=json.loads((ROOT/'frontend/public/assets/demo/manifest.json').read_text(encoding='utf-8'))
    destination.mkdir(parents=True,exist_ok=True)
    for key in selection:
        item=metadata[key]
        filename=FILENAMES[key]
        if item['file']!=filename or not 0<item['bytes']<200_000_000:
            raise ValueError('Unexpected demo media manifest.')
        target=destination/filename
        if target.exists():
            with target.open('rb') as current:
                if file_digest(current,'sha256').hexdigest()!=item['sha256']:
                    raise ValueError(f'Existing file differs from the release manifest: {target}')
            print(f'Already verified {filename}')
            continue
        digest=sha256()
        size=0
        with NamedTemporaryFile(dir=destination,suffix='.part',delete=False) as staging:
            try:
                with urlopen(RELEASE+filename,timeout=35) as response:
                    while chunk:=response.read(1024*1024):
                        size+=len(chunk)
                        if size>item['bytes']:
                            raise ValueError('Release asset exceeds its expected size.')
                        digest.update(chunk)
                        staging.write(chunk)
                if size!=item['bytes'] or digest.hexdigest()!=item['sha256']:
                    raise ValueError('Release asset fingerprint did not match.')
                staging.close()
                Path(staging.name).rename(target)
            finally:
                staging.close()
                Path(staging.name).unlink(missing_ok=True)
        print(f'Verified {filename}')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--media-dir',type=Path,default=ROOT/'data/demo-media')
    parser.add_argument('--cut',choices=tuple(FILENAMES))
    args=parser.parse_args()
    provision(args.media_dir, (args.cut,) if args.cut else FILENAMES)
