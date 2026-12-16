"""Serve only explicitly provisioned public demonstration videos."""
import os
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, JSONResponse

router = APIRouter(prefix='/demo-media', include_in_schema=False)
ROOT = Path(__file__).resolve().parents[2]
VIDEOS = {
    'full': 'ACTOVYN-full-walkthrough.mp4',
    'short': 'ACTOVYN-product-showcase.mp4',
}


def location(name):
    root = Path(os.environ.get('ACTOVYN_DEMO_MEDIA_DIR') or ROOT/'data/demo-media')
    file = root / VIDEOS[name]
    return file if file.is_file() and not file.is_symlink() and file.stat().st_size else None


@router.get('/status')
def status():
    return JSONResponse({name: location(name) is not None for name in VIDEOS},
                        headers={'Cache-Control': 'no-store'})


@router.get('/{name}.mp4')
def video(name: Literal['full','short']):
    file = location(name)
    if file is None:
        raise HTTPException(404, 'Provision the public demonstration video first.')
    return FileResponse(file, media_type='video/mp4')
