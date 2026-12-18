"""Test all supported file parsers with a licensed human-authored public passage."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from time import monotonic, perf_counter, sleep
import textwrap

from docx import Document
import httpx
from openpyxl import Workbook
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas


def make_files(out, text):
    (out/'article.txt').write_text(text,encoding='utf-8')
    (out/'article.md').write_text('# Normans\n\n'+text,encoding='utf-8')
    doc=Document();doc.add_heading('Normans',0);doc.add_paragraph(text);doc.save(out/'article.docx')
    pdf=canvas.Canvas(str(out/'article.pdf'))
    y=780
    for line in textwrap.wrap(text,85): pdf.drawString(35,y,line);y-=15
    pdf.save()
    image=Image.new('RGB',(1500,1900),'white');draw=ImageDraw.Draw(image);font=ImageFont.truetype('arial.ttf',28)
    draw.multiline_text((70,80),'\n'.join(textwrap.wrap(text,82)),font=font,fill='black',spacing=10)
    image.save(out/'article-scan.pdf','PDF',resolution=150)
    with (out/'article.csv').open('w',encoding='utf-8',newline='') as file:
        writer=csv.writer(file);writer.writerow(['Article','Excerpt']);writer.writerow(['Normans',text])
    book=Workbook();sheet=book.active;sheet.append(['Article','Excerpt']);sheet.append(['Normans',text]);book.save(out/'article.xlsx')


def main(out, dataset, base):
    out.mkdir(parents=True,exist_ok=True);files=out/'source-files';files.mkdir(exist_ok=True)
    article=json.loads(dataset.read_text(encoding='utf-8'))['data'][0];paragraph=article['paragraphs'][0]
    q=next(row for row in paragraph['qas'] if row['id']=='56ddde6b9a695914005b9628')
    gold=q['answers'][0]['text'];make_files(files,paragraph['context']);rows=[]
    with httpx.Client(base_url=base+'/api/v1',trust_env=False,timeout=100) as api:
        collection=api.post('/collections',json={'name':'Part 21 public SQuAD format test'}).raise_for_status().json()['id']
        for path in sorted(files.iterdir()):
            start=perf_counter();raw=path.read_bytes()
            uploaded=api.post('/documents/upload',params={'collection':collection,'filename':path.name},headers={'Content-Type':'application/octet-stream'},content=raw).raise_for_status().json()
            source=uploaded['source']['id'];deadline=monotonic()+90
            while monotonic()<deadline:
                state=api.get('/documents/'+source,params={'collection':collection}).raise_for_status().json()
                if state.get('chunk_count') or state['status'] in ('failed','cancelled','ready'):break
                sleep(.3)
            indexing=perf_counter()-start
            payload={'collection_id':collection,'source_ids':[source],'query':q['question'],'strategy':'keyword'}
            search=api.post('/knowledge/search',json=payload).raise_for_status().json()
            answer_start=perf_counter();answer=api.post('/knowledge/ask',json=payload).raise_for_status().json();elapsed=perf_counter()-answer_start
            checks=[]
            for citation in answer.get('citations',[]):
                hit=citation['evidence'];stored=api.get('/knowledge/evidence/'+hit['evidence_id'],params={'collection':collection}).raise_for_status().json()
                checks.append(stored==hit and hit['source_id']==source and citation['quote'] in hit['excerpt'])
            row={'format':path.name,'sourceSha256':hashlib.sha256(raw).hexdigest(),'indexSeconds':indexing,'chunks':state.get('chunk_count'),
                 'searchResponded':True,'answerStatus':answer['status'],'answerSeconds':elapsed,'goldSpanInAnswer':gold.casefold() in answer.get('answer','').casefold(),'citationCount':len(answer.get('citations',[]))}
            row['citationIdentityVerified']=bool(checks) and all(checks)
            rows.append(row)
            (out/'document-results.json').write_text(json.dumps({'source':'SQuAD v2.0 dev, Normans','questionId':q['id'],'rows':rows},indent=2),encoding='utf-8')
            print(row,flush=True)
        query={'collection_id':collection,'source_ids':[source],'query':'What is the modern telephone number of Rollo?','strategy':'keyword'}
        answer=api.post('/knowledge/ask',json=query).raise_for_status().json()
        result={'source':'SQuAD v2.0 dev, Normans','questionId':q['id'],'rows':rows,'unanswerableStatus':answer['status'],'unanswerableCitations':len(answer.get('citations',[]))}
        (out/'document-results.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(result['unanswerableStatus'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path);parser.add_argument('dataset',type=Path);parser.add_argument('--base',default='http://127.0.0.1:8021')
    opt=parser.parse_args();main(opt.out,opt.dataset,opt.base)
