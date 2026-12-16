"""Benchmark original rendered fixtures, with independent source text and ink boxes."""
import io
import json
import statistics
import sys
import threading
import unicodedata
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import psutil
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend'))
from app.knowledge.extract import extract
from app.ocr import image_pixels, recognize

DATA = Path(__file__).parent/'datasets'/'held_out.json'
OUT = ROOT/'test-output/part-07a'


def normalize(text):
    return ' '.join(unicodedata.normalize('NFC',text).split())


def distance(expected,actual):
    previous = list(range(len(actual)+1))
    for i,left in enumerate(expected,1):
        current = [i]
        for j,right in enumerate(actual,1):
            current.append(min(current[-1]+1,previous[j]+1,previous[j-1]+(left!=right)))
        previous = current
    return previous[-1]


def iou(expected,actual):
    x,y,w,h = actual.x,actual.y,actual.width,actual.height
    left,top,right,bottom = expected
    intersection = max(0,min(right,x+w)-max(left,x))*max(0,min(bottom,y+h)-max(top,y))
    return intersection/((right-left)*(bottom-top)+w*h-intersection)


def fixture(case):
    if case.get('browser'):
        return (OUT/'fixtures'/f'{case["id"]}.png').read_bytes(),None
    background = case['background']
    image = Image.new('RGB',(850,240),background)
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf',case['size'])
    ImageDraw.Draw(image).text((case.get('x',55),case.get('y',72)),case['reference'],font=font,fill=case['foreground'])
    ink = ImageChops.difference(image,Image.new('RGB',image.size,background)).getbbox()
    if case.get('blur'):
        image = image.filter(ImageFilter.GaussianBlur(case['blur']))
    output = io.BytesIO()
    image.save(output,format='PNG')
    return output.getvalue(),ink


def digital(writer):
    page=writer.add_blank_page(600,600)
    font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),
                           NameObject('/BaseFont'):NameObject('/Helvetica')})
    page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):font})})
    content=DecodedStreamObject()
    content.set_data(b'BT /F1 20 Tf 35 500 Td (Digital source serial B92.) Tj ET')
    page[NameObject('/Contents')]=writer._add_object(content)


def pdf_results():
    directory=OUT/'fixtures'
    mixed=directory/'mixed-dispatch.pdf'
    writer=PdfWriter()
    digital(writer)
    writer.add_page(PdfReader(directory/'scanned-dispatch.pdf').pages[0])
    with mixed.open('wb') as handle:
        writer.write(handle)
    invalid=directory/'invalid.pdf'
    invalid.write_bytes(b'%PDF-1.4\nThis fixture intentionally has no valid page tree.')
    output=[]
    for path in (directory/'scanned-dispatch.pdf',mixed,invalid):
        start=perf_counter()
        try:
            result=extract(path,'pdf')
            methods={location['page']:location.get('method','pypdf') for location,_ in result['blocks']}
            output.append({'file':path.name,'pages':methods,'warnings':result['warnings'],
                           'elapsed_ms':round((perf_counter()-start)*1000)})
        except Exception as exc:
            output.append({'file':path.name,'error_type':type(exc).__name__})
    return output


def main():
    cases=json.loads(DATA.read_text(encoding='utf-8'))
    results=[]
    stop=threading.Event()
    rss=[]
    def observe():
        process=psutil.Process()
        while not stop.wait(.02):
            try:
                rss.extend(child.memory_info().rss for child in process.children())
            except (psutil.NoSuchProcess,psutil.AccessDenied):
                pass
    monitor=threading.Thread(target=observe,daemon=True)
    monitor.start()
    try:
        for case in cases:
            data,ink=fixture(case)
            started=perf_counter()
            image_pixels(data)
            preprocess=round((perf_counter()-started)*1000)
            frame=recognize(data,case['language'])
            expected=normalize(case['reference'])
            actual=normalize(' '.join(item.text for item in frame.regions))
            metric={'id':case['id'],'language':case['language'],'reference':expected,'actual':actual,
                    'char_edits':distance(expected,actual),'chars':len(expected),
                    'word_edits':distance(expected.split(),actual.split()),'words':len(expected.split()),
                    'regions':len(frame.regions),'preprocess_ms':preprocess,'analysis_ms':frame.elapsed_ms,
                    'ink_iou':max((iou(ink,item) for item in frame.regions),default=0) if ink else None}
            results.append(metric)
            print(case['id'],json.dumps(actual,ensure_ascii=True),flush=True)
        pdf=pdf_results()
    finally:
        stop.set()
        monitor.join()
    (OUT/'ocr-benchmark.json').write_text(json.dumps({
        'dataset_sha256':sha256(DATA.read_bytes()).hexdigest(),'peak_sampled_child_rss_bytes':max(rss,default=None),
        'median_analysis_ms':statistics.median(item['analysis_ms'] for item in results),
        'images':results,'pdf':pdf,
    },ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
