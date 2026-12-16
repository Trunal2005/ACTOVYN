"""Serve ACTOVYN's built UI and API from one local process and origin."""

import argparse
import asyncio
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

from app.main import app

BUILD = ROOT / 'frontend' / 'dist'


def mount_build(directory=BUILD):
    index = directory / 'index.html'
    if not index.is_file():
        raise RuntimeError('ACTOVYN production files are missing. Run npm run build in frontend.')
    app.mount('/assets', StaticFiles(directory=directory / 'assets'), name='frontend-assets')
    app.mount('/fonts', StaticFiles(directory=directory / 'fonts'), name='frontend-fonts')

    @app.get('/release/status', include_in_schema=False)
    def release_status():
        return {'product': 'ACTOVYN', 'frontend': 'production'}

    @app.get('/demo', include_in_schema=False)
    @app.get('/workspace', include_in_schema=False)
    @app.get('/workspace/{path:path}', include_in_schema=False)
    def index_page(path: str = ''):
        return FileResponse(index, headers={'Cache-Control': 'no-cache'})

    # The development API root reports health. Production users enter at the landing page.
    app.router.routes[:] = [route for route in app.router.routes if getattr(route, 'path', None) != '/']
    app.get('/', include_in_schema=False)(index_page)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--stop-file', type=Path)
    args = parser.parse_args()
    app.state.production_origins = {f'http://{host}:{args.port}' for host in ('127.0.0.1','localhost')}
    mount_build()
    server = uvicorn.Server(uvicorn.Config(app, host='127.0.0.1', port=args.port, timeout_graceful_shutdown=15))
    asyncio.run(serve(server, args.stop_file))


async def serve(server, stop_file):
    async def wait_for_stop():
        while not stop_file.is_file():
            await asyncio.sleep(.25)
        server.should_exit = True

    if stop_file is None:
        await server.serve()
        return
    watcher = asyncio.create_task(wait_for_stop())
    try:
        await server.serve()
    finally:
        watcher.cancel()


if __name__ == '__main__':
    main()
