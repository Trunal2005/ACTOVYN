"""Check ACTOVYN locally without downloading or starting providers."""
import argparse
import asyncio
from hashlib import file_digest
from importlib.metadata import PackageNotFoundError, version
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BASE = 'http://127.0.0.1:8000'
SPEECH_DIGEST = 'ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb'
VAD_DIGEST = '2aa269b785eeb53a82983a20501ddf7c1d9c48e33ab63a41391ac6c9f7fb6987'


def mismatches():
    result = []
    for line in (ROOT/'backend/requirements.lock').read_text().splitlines():
        if not line or line.startswith('#'):
            continue
        package, expected = line.split('==', 1)
        try:
            actual = version(package)
        except PackageNotFoundError:
            actual = 'missing'
        if actual != expected:
            result.append(f'{package} ({actual}; expected {expected})')
    return result


def fingerprint(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def read_endpoint(client, url):
    from httpx import HTTPError
    try:
        payload = client.get(url).raise_for_status().json()
        return payload if isinstance(payload, dict) else {}
    except (HTTPError, ValueError):
        return {}


def launch_probe(command):
    try:
        process = subprocess.run(command, capture_output=True, text=True, errors='replace',
                                 timeout=7, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        return process.returncode, process.stdout + process.stderr
    except (OSError, subprocess.TimeoutExpired):
        return None, ''


async def local_models():
    from app.inference import eligible_models
    from app.knowledge.indexing import embedding_ready
    return await asyncio.gather(eligible_models(), embedding_ready())


def readiness(build):
    import httpx
    from app import intent_model, ocr, speech
    from app.inference import MODEL_DIGESTS, OLLAMA
    from app.knowledge.indexing import EMBED_DIGEST, EMBED_MODEL

    with httpx.Client(timeout=3, trust_env=False) as client:
        site = read_endpoint(client, BASE+'/release/status')
        health = read_endpoint(client, BASE+'/api/v1/health') if site.get('product') == 'ACTOVYN' else {}
        loaded = {row.get('digest') for row in read_endpoint(client, OLLAMA+'/api/ps').get('models', []) if isinstance(row, dict)}
    inventory, embedding = asyncio.run(local_models())
    print(f'Python {sys.version.split()[0]} at {sys.executable}')
    print('Backend environment: installed; locked versions verified.')
    print('Frontend production build:', 'available' if build else 'missing; run SETUP_ACTOVYN.cmd.')
    print(f'FastAPI {version("fastapi")}:', 'running and healthy on port 8000' if health.get('status') == 'ok'
          else 'installed; production not running on port 8000')
    print('Ollama (optional):', 'dedicated endpoint reachable' if inventory.reachable else
          'installed, endpoint unavailable' if shutil.which('ollama') else 'not detected')
    available = {item.name for item in inventory.models}
    for name, digest in {**MODEL_DIGESTS, EMBED_MODEL: EMBED_DIGEST}.items():
        ready = embedding if name == EMBED_MODEL else name in available
        state = 'verified and loaded' if ready and digest in loaded else 'verified, ready to load' if ready else 'missing or digest mismatch'
        print(f'{name} (optional): {state}')
    for release in ('v1', 'v2'):
        result = intent_model.predict('What cutoff appears in the selected dispatch notice?', release)
        print(f'AIR {release}:', 'checksum verified and prediction ran' if result else 'unavailable; keep hybrid routing')

    runtime = speech.runtime()
    code = launch_probe([str(runtime[0]), '--help'])[0] if runtime else None
    verified = runtime is not None and fingerprint(runtime[1]) == SPEECH_DIGEST
    print('Whisper Small (optional):', 'CLI responds and model checksum verified; run an audio sample to test transcription'
          if verified and code in (0, 1) else 'unavailable or failed integrity/startup validation')
    vad = speech.vad_path()
    print('Silero VAD (optional):', 'checksum verified' if vad and fingerprint(vad) == VAD_DIGEST else 'unavailable')
    binary, data, languages = ocr.configuration()
    code, output = launch_probe([str(binary), '--tessdata-dir', str(data), '--list-langs']) if binary.is_file() else (None, '')
    active = [language for language in languages if language in output.splitlines()] if code == 0 else []
    print('Tesseract (optional):', 'CLI responds; listed languages ' + ', '.join(active) if active else 'unavailable; see docs/INSTALL.md')
    with sqlite3.connect(':memory:') as db:
        db.execute('CREATE VIRTUAL TABLE probe USING fts5(content)')
        db.execute("INSERT INTO probe VALUES ('ready')")
        assert db.execute("SELECT content FROM probe WHERE probe MATCH 'ready'").fetchone() == ('ready',)
    print(f'SQLite {sqlite3.sqlite_version}: FTS5 write and read passed in memory.')
    assets = json.loads((ROOT/'frontend/public/assets/demo/manifest.json').read_text(encoding='utf-8'))
    directory = Path(os.environ.get('ACTOVYN_DEMO_MEDIA_DIR') or ROOT/'data/demo-media')
    for asset in assets.values():
        path = directory / asset['file']
        verified = path.is_file() and not path.is_symlink() and path.stat().st_size == asset['bytes'] and fingerprint(path) == asset['sha256']
        print(f'{path.name} (optional):', 'verified' if verified else 'absent or changed; see docs/INSTALL.md')
    print('Provider details also appear in Workspace > Settings and Smart AI Engine.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preflight', action='store_true')
    parser.add_argument('--packages-only', action='store_true')
    parser.add_argument('--quiet', action='store_true')
    args = parser.parse_args()
    failed = mismatches()
    if failed:
        if not args.quiet:
            print('Backend dependencies differ from the lock. Run SETUP_ACTOVYN.cmd.')
            print(', '.join(failed))
        return 1
    if args.packages_only:
        return 0
    build = ROOT/'frontend/dist'
    available = (build/'index.html').is_file() and (build/'assets').is_dir() and (build/'fonts').is_dir()
    sys.path.insert(0, str(ROOT/'backend'))
    if args.preflight:
        if not available:
            print('Production build is missing. Run SETUP_ACTOVYN.cmd.')
            return 1
        from app.main import app
        print(f'{app.title} runtime and frontend build found.')
    else:
        readiness(available)
    return 0 if available else 1


if __name__ == '__main__':
    raise SystemExit(main())
