"""Compare installed Tesseract profiles on versioned, synthetic local fixtures."""
import argparse
from collections import defaultdict
from io import BytesIO
from random import Random

from measure import (
    DATA, ROOT, OUT as PREVIOUS, Image, ImageChops, ImageDraw, ImageFilter, ImageFont,
    PdfReader, PdfWriter, digital, distance, extract, image_pixels, iou, json, normalize,
    perf_counter, psutil, recognize, sha256, statistics, threading,
)

OUT = ROOT/'test-output/part-07b'
ENGLISH = (
    'ModuleNotFoundError: report_queue', 'Nina Patel reviews build #482.',
    'Depot 43    Bin C18    Qty 209', 'Connection timeout after 8 seconds.',
    'The status badge reads Pending.', 'Requested pickup begins at 07:35.',
    'Save changes before closing the editor.', 'Storage volume D: 87% used.',
    'Review ledger_transaction.py for details.',
)
VARIANTS = ('clean','dark','small','soft-jpeg','noisy-low-contrast')


def render(reference):
    image = Image.new('L',(850,180),255)
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf',30)
    ImageDraw.Draw(image).text((40,62),reference,fill=0,font=font)
    return image


def variant(image,name,seed):
    if name=='dark':
        return ImageChops.invert(image).point(lambda value: 23+value*205//255)
    if name=='small':
        return image.resize((image.width//2,image.height//2),Image.Resampling.LANCZOS)
    if name=='soft-jpeg':
        return image.filter(ImageFilter.GaussianBlur(1.3))
    if name=='noisy-low-contrast':
        noise=Random(seed)
        image=image.point(lambda value: 155+value*33//255)
        image.putdata([max(0,min(255,value+noise.randint(-19,19))) for value in image.get_flattened_data()])
    return image


def fixtures():
    data = [(f'en-{index+1:02}','eng',value,render(value)) for index,value in enumerate(ENGLISH)]
    for case in json.loads(DATA.read_text(encoding='utf-8')):
        if case.get('browser'):
            with Image.open(PREVIOUS/'fixtures'/f'{case["id"]}.png') as picture:
                data.append((case['id'],case['language'],case['reference'],picture.convert('L')))
    directory = OUT/'ocr-fixtures'
    directory.mkdir(parents=True,exist_ok=True)
    for index,(identifier,language,reference,image) in enumerate(data):
        ink=ImageChops.difference(image,Image.new('L',image.size,255)).getbbox() if language=='eng' else None
        for name in VARIANTS:
            transformed=variant(image.copy(),name,index)
            path=directory/f'{identifier}-{name}.png'
            if name=='soft-jpeg':
                with BytesIO() as buffer:
                    transformed.save(buffer,format='JPEG',quality=14)
                    buffer.seek(0)
                    with Image.open(buffer) as compressed:
                        compressed.save(path)
            else:
                transformed.save(path)
            yield {'id':path.stem,'base':identifier,'quality':name,'language':language,
                   'reference':reference,'sha256':sha256(path.read_bytes()).hexdigest(),'file':path.name,
                   'ink':ink if name in ('clean','dark') else None}


def summarize(rows):
    groups=defaultdict(list)
    for row in rows:
        for group in ('all',row['language'],row['quality']):
            groups[group].append(row)
    return {key:{'n':len(items),'cer':sum(item['char_edits'] for item in items)/sum(item['chars'] for item in items),
                 'wer':sum(item['word_edits'] for item in items)/sum(item['words'] for item in items),
                 'exact':sum(item['char_edits']==0 for item in items),
                 'median_ms':statistics.median(item['ms'] for item in items),
                 'p95_ms':sorted(item['ms'] for item in items)[(95*len(items)+99)//100-1],
                 'median_preprocess_ms':statistics.median(item['preprocess_ms'] for item in items),
                 'empty':sum(not item['actual'] for item in items)}
            for key,items in groups.items()}


def pdf_matrix(directory):
    mixed=directory/'page-outcomes.pdf'
    writer=PdfWriter()
    digital(writer)
    for name,image in (
        ('clean',render('Gate 72 reopens at 09:45 on Tuesday.')),
        ('blank',Image.new('L',(850,180),255)),
        ('rotation',render('Inspect dispatch panel before 17:30.').rotate(90,expand=True)),
    ):
        path=directory/f'pdf-{name}.pdf'
        image.convert('RGB').save(path,resolution=120)
        page=PdfReader(path).pages[0]
        writer.add_page(page)
        if name=='clean':
            writer.add_page(page)
    writer.write(mixed)
    protected=directory/'pdf-protected.pdf'
    writer.encrypt('local-fixture')
    writer.write(protected)
    invalid=directory/'pdf-malformed.pdf'
    invalid.write_bytes(b'%PDF-1.4\nMalformed synthetic input.')
    larger=directory/'pdf-multilingual-and-budget.pdf'
    writer=PdfWriter()
    shapes=[]
    for filename in ('hindi-review-clean.png','mixed-notice-soft-jpeg.png','en-04-noisy-low-contrast.png'):
        with Image.open(directory/filename) as image:
            shapes.append(image.copy())
    shapes.extend(render(f'Printed batch {number:02}: review every detail.') for number in range(7))
    for number,image in enumerate(shapes):
        path=directory/f'pdf-multi-{number}.pdf'
        image.convert('RGB').save(path,resolution=120)
        writer.add_page(PdfReader(path).pages[0])
    writer.write(larger)
    reports=[]
    for path in (mixed,larger,protected,invalid):
        started=perf_counter()
        result={'file':path.name}
        try:
            data=extract(path,'pdf')
            result.update(outcomes=data.get('page_report',[]),blocks=data['blocks'],warnings=data['warnings'])
        except Exception as error:
            result['error']=str(error)
        reports.append(dict(result,ms=round((perf_counter()-started)*1000)))
    return reports


def edge_cases(directory):
    blank=Image.new('L',(760,240),255)
    columns=Image.new('L',(900,550),255)
    draw=ImageDraw.Draw(columns)
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
    for offset in range(8):
        draw.text((25,28+offset*49),f'North column record {100+offset}',fill=0,font=font)
        draw.text((495,28+offset*49),f'South column record {200+offset}',fill=0,font=font)
    rotated=render('Inspect dispatch panel before 17:30.').rotate(90,expand=True)
    rows=[]
    for name,image in (('blank',blank),('columns',columns),('rotated',rotated)):
        path=directory/f'edge-{name}.png'
        image.save(path)
        for profile in ('original','contrast'):
            frame=recognize(path.read_bytes(),'eng',profile=profile,rotation=270 if name=='rotated' else 0)
            rows.append({'name':name,'profile':profile,'elapsed_ms':frame.elapsed_ms,'regions':len(frame.regions),
                         'text':[item.text for item in frame.regions]})
    return rows


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--primary',nargs='+',default=['original','contrast'])
    args=parser.parse_args()
    manifest=list(fixtures())
    directory=OUT/'ocr-fixtures'
    (OUT/'ocr-manifest-v1.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    rows=defaultdict(list)
    peak=0
    stopped=threading.Event()

    def observe():
        nonlocal peak
        process=psutil.Process()
        while not stopped.wait(.02):
            try:
                for child in process.children():
                    peak=max(peak,child.memory_info().rss)
            except (psutil.NoSuchProcess,psutil.AccessDenied):
                pass

    monitor=threading.Thread(target=observe,daemon=True)
    monitor.start()
    try:
        for profile in (*args.primary,'gray','threshold','denoise','upscale'):
            selected=manifest if profile in args.primary else [item for item in manifest if item['base'] in
                                                               ('en-01','hindi-review','mixed-notice')]
            for item in selected:
                image=(directory/item['file']).read_bytes()
                expected=normalize(item['reference'])
                started=perf_counter()
                image_pixels(image,profile)
                preprocess=round((perf_counter()-started)*1000,2)
                frame=recognize(image,item['language'],profile=profile)
                actual=normalize(' '.join(region.text for region in frame.regions))
                rows[profile].append(dict(item,actual=actual,ms=frame.elapsed_ms,preprocess_ms=preprocess,
                    char_edits=distance(expected,actual),chars=len(expected),
                    word_edits=distance(expected.split(),actual.split()),words=len(expected.split()),
                    max_iou=max((iou(item['ink'],region) for region in frame.regions),default=0) if item['ink'] else None))
            print(profile,len(selected),flush=True)
        pdf=pdf_matrix(directory)
        edges=edge_cases(directory)
    finally:
        stopped.set()
        monitor.join()
    data={'version':1,'fixtures':len(manifest),'base_references':len({item['base'] for item in manifest}),
          'peak_sampled_child_rss_bytes':peak,
          'profiles':{profile:summarize(items) for profile,items in rows.items()},
          'pdf':pdf,'edges':edges,'results':rows}
    (OUT/'ocr-results.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')


if __name__=='__main__':
    main()
