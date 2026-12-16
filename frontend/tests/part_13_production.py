"""Repeat the browser acceptance flows on a disposable production ACTOVYN store."""

import argparse
import json
import os
from pathlib import Path
import sys

import httpx

import part_09_browser as workflows
import part_12_browser as responsive
import part_12_media as media

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'test-output' / 'part-13'
PORT = int(os.getenv('ACTOVYN_TEST_PORT','8000'))
BASE = f'http://127.0.0.1:{PORT}'
API = BASE + '/api/v1'


def production_ports(module, evidence):
    module.BASE = BASE
    module.BACKEND = BASE
    module.API = API
    module.OUT = evidence


def check_release():
    with httpx.Client(base_url=BASE, trust_env=False, timeout=10) as client:
        assert client.get('/release/status').raise_for_status().json()['frontend'] == 'production'
        assert client.get('/api/v1/health').raise_for_status().json()['status'] == 'ok'
        assert client.get('/api/v1/missing').status_code == 404
        assert client.get('/assets/missing.js').status_code == 404
        assert client.get('/workspace/meeting-flow').headers['content-type'].startswith('text/html')
        assert client.get('/fonts/inter.ttf').content[:4] == b'\x00\x01\x00\x00'
        assert client.get('/api/v1/health', headers={'Host': 'foreign.invalid'}).status_code == 400


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('suite', choices=('responsive', 'workflows', 'media'))
    selection = parser.parse_args().suite
    check_release()
    OUT.mkdir(parents=True,exist_ok=True)
    production_ports(workflows, OUT / 'production-workflows')
    if selection == 'responsive':
        sys.path.insert(0, str(ROOT / 'benchmarks' / 'part12'))
        from assisted import fixture

        with httpx.Client(base_url=API, trust_env=False, timeout=15) as client:
            bindings = fixture(client)
        (OUT / 'matched-fixture.json').write_text(json.dumps(bindings, indent=2), encoding='utf-8')
        production_ports(responsive, OUT)
        responsive.main()
    elif selection == 'workflows':
        if not os.getenv('ACTOVYN_TEST_GIT_BUNDLE'):
            sys.path.insert(0,str(ROOT/'demo'))
            from make_git_bundle import generate
            bundle = OUT / 'synthetic-history.bundle'
            if not bundle.is_file():
                generate(bundle)
            os.environ['ACTOVYN_TEST_GIT_BUNDLE'] = str(bundle)
        workflows.run()
    else:
        production_ports(media, OUT)
        media.main()


if __name__ == '__main__':
    main()
