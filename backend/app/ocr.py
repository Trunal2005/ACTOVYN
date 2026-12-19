"""Bounded local OCR shared by screenshots and scanned PDF extraction."""

import csv
import io
import os
import subprocess
from contextlib import contextmanager
from pathlib import Path
from time import monotonic, sleep
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel

Language = Literal['eng', 'hin', 'eng+hin']
Profile = Literal['original','gray','contrast','threshold','denoise','upscale','low-contrast']
MAX_BYTES = 12 * 1024**2
MAX_PIXELS = 9_000_000
ROOT = Path(__file__).resolve().parents[2] / 'data' / 'ocr'


class OcrError(ValueError):
    def __init__(self, message, *, category="failed"):
        super().__init__(message)
        self.category = category


class Region(BaseModel):
    id: str
    text: str
    x: int
    y: int
    width: int
    height: int
    confidence: float


class Frame(BaseModel):
    id: str
    width: int
    height: int
    language: Language
    regions: list[Region]
    elapsed_ms: int


class OcrStatus(BaseModel):
    ready: bool
    engine: str
    languages: list[str]
    pdf: bool
    busy: bool


def configuration():
    root = Path(os.environ.get('ACTOVYN_OCR_HOME', ROOT))
    binary = root / 'bin' / ('tesseract.exe' if os.name == 'nt' else 'tesseract')
    data = root / 'tessdata'
    languages = [code for code in ('eng','hin') if (data / f'{code}.traineddata').is_file()]
    return binary, data, languages


@contextmanager
def resource(*, wait=0, stopped=None):
    """Serialize OCR across processes, optionally waiting within a bounded budget."""
    binary, _, _ = configuration()
    path = binary.parent.parent / 'ocr.lock'
    deadline = monotonic() + wait
    with path.open('a+b') as handle:
        while True:
            if stopped and stopped.is_set():
                raise OcrError('OCR was cancelled.', category='cancelled')
            handle.seek(0)
            try:
                if os.name == 'nt':
                    import msvcrt
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError as exc:
                remaining = deadline - monotonic()
                if remaining <= 0:
                    raise OcrError('The local OCR engine is busy. Retry when it is available.', category='busy') from exc
                sleep(min(.1, remaining))
        yield


def readiness():
    from importlib.util import find_spec
    binary, _, languages = configuration()
    ready = binary.is_file() and bool(languages) and find_spec('PIL') is not None
    busy = False
    if ready:
        try:
            with resource():
                pass
        except (OSError, OcrError):
            busy = True
    return OcrStatus(ready=ready,engine='Tesseract',languages=languages if ready else [],
                     pdf=ready and find_spec('pypdfium2') is not None,busy=busy)


def enhance_low_contrast(image):
    """One bounded pass for pale, noisy scans, preserving raster geometry."""
    from PIL import ImageFilter, ImageOps

    gray = ImageOps.grayscale(image).filter(ImageFilter.GaussianBlur(.65))
    histogram = gray.histogram()

    def percentile(fraction, bins):
        target = gray.width * gray.height * fraction
        count = 0
        for level, frequency in enumerate(bins):
            count += frequency
            if count >= target:
                return level
        return 255

    if percentile(.50,histogram)<128:
        gray = ImageOps.invert(gray)
        histogram = histogram[::-1]
    dark,background = percentile(.01,histogram),percentile(.5,histogram)
    spread = background-dark
    if not 12<=spread<=92:
        return image
    cutoff = round(background-max(8,spread*.57))
    return gray.point(lambda value: 0 if value<cutoff else 255)


def image_pixels(data, profile: Profile='original', rotation=0):
    from PIL import Image, ImageFilter, ImageOps, UnidentifiedImageError

    if not data or len(data) > MAX_BYTES:
        raise OcrError('Choose a static image up to 12 MiB.')
    try:
        with Image.open(io.BytesIO(data), formats=['PNG','JPEG','WEBP']) as original:
            width,height = original.size
            if width*height > MAX_PIXELS or max(width,height) > 4800 or min(width,height) < 12:
                raise OcrError('Image dimensions exceed the local pixel budget.')
            if getattr(original,'n_frames',1) != 1:
                raise OcrError('Animated images are unsupported.')
            image = ImageOps.exif_transpose(original).convert('RGBA')
            flat = Image.new('RGB', image.size, '#ffffff')
            flat.paste(image, mask=image.getchannel('A'))
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError) as exc:
        raise OcrError('Unable to decode a static PNG, JPEG or WebP image.') from exc
    width,height = flat.size
    if rotation:
        flat = flat.rotate(rotation,expand=True)
    if profile in ('gray','contrast','threshold','denoise'):
        flat = ImageOps.grayscale(flat)
        if profile in ('contrast','threshold'):
            flat = ImageOps.autocontrast(flat,cutoff=1)
        if profile=='threshold':
            flat = flat.point(lambda value: 255 if value>=155 else 0)
        if profile=='denoise':
            flat = flat.filter(ImageFilter.MedianFilter(3))
    if profile=='low-contrast':
        flat = enhance_low_contrast(flat)
    if profile=='upscale' and flat.width*flat.height*4 <= MAX_PIXELS and max(flat.size)*2 <= 4800:
        flat = flat.resize((flat.width*2,flat.height*2),Image.Resampling.LANCZOS)
    output = io.BytesIO()
    flat.save(output, format='PNG')
    return output.getvalue(),width,height


def parse_tsv(output, width, height):
    lines = {}
    for row in csv.DictReader(io.StringIO(output),delimiter='\t',quoting=csv.QUOTE_NONE):
        try:
            text = (row['text'] or '').strip()
            confidence = float(row['conf'])
            x,y,w,h = (int(row[key]) for key in ('left','top','width','height'))
            if not text or not 0 <= confidence <= 100 or min(x,y)<0 or min(w,h)<1 or x+w>width or y+h>height:
                continue
            address = tuple(row[key] for key in ('page_num','block_num','par_num','line_num'))
        except (KeyError, TypeError, ValueError):
            continue
        if address not in lines and len(lines) >= 150:
            continue
        line = lines.setdefault(address,[])
        if len(line)<40:
            line.append((text[:160],x,y,w,h,confidence))
    regions = []
    for line in lines.values():
        x = min(word[1] for word in line)
        y = min(word[2] for word in line)
        end_x = max(word[1]+word[3] for word in line)
        end_y = max(word[2]+word[4] for word in line)
        regions.append(Region(id=f'R{len(regions)+1}',text=' '.join(word[0] for word in line)[:600],
                              x=x,y=y,width=end_x-x,height=end_y-y,
                              confidence=round(sum(word[5] for word in line)/len(line),1)))
    return regions


def recognize(data, language: Language, stopped=None, *, page=False, maximum=12,
              profile: Profile='original', rotation=0):
    started = monotonic()
    binary,tessdata,languages = configuration()
    if not binary.is_file() or language not in ('eng','hin','eng+hin') or not set(language.split('+')) <= set(languages):
        raise OcrError('The selected local OCR language is unavailable.', category='unavailable')
    with resource(wait=min(2, max(0, maximum / 2)) if page else 0, stopped=stopped):
        pixels,width,height = image_pixels(data,profile,rotation)
        raster_width,raster_height = (height,width) if rotation else (width,height)
        scale = 2 if profile=='upscale' and raster_width*raster_height*4<=MAX_PIXELS and max(raster_width,raster_height)*2<=4800 else 1
        arguments = [str(binary),'stdin','stdout','--tessdata-dir',str(tessdata),
                     '-l',language,'--oem','1','--psm','3' if page else '11','-c','tessedit_create_tsv=1']
        with subprocess.Popen(arguments,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              cwd=binary.parent,env={**os.environ,'OMP_THREAD_LIMIT':'2'},
                              creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as worker:
            pending = pixels
            try:
                while True:
                    if stopped and stopped.is_set():
                        raise OcrError('OCR was cancelled.', category='cancelled')
                    if monotonic()-started >= maximum:
                        raise OcrError('The local OCR time budget expired.', category='timeout')
                    try:
                        result,_ = worker.communicate(pending,timeout=.2)
                        break
                    except subprocess.TimeoutExpired:
                        pending = None
            finally:
                if worker.poll() is None:
                    worker.kill()
                    worker.communicate()
        if worker.returncode or len(result)>2_000_000:
            raise OcrError('The local OCR engine could not process this image.')
    regions = parse_tsv(result.decode('utf-8',errors='replace'),raster_width*scale,raster_height*scale)
    for region in regions:
        x,y = region.x//scale,region.y//scale
        w,h = (region.x+region.width+scale-1)//scale-x,(region.y+region.height+scale-1)//scale-y
        if rotation==90:
            x,y,w,h = width-y-h,x,h,w
        elif rotation==270:
            x,y,w,h = y,height-x-w,h,w
        region.x,region.y,region.width,region.height = x,y,w,h
    return Frame(id=uuid4().hex,width=width,height=height,language=language,
                 regions=regions,
                 elapsed_ms=round((monotonic()-started)*1000))
