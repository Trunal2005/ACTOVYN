"""Verify the actual browser downloads and the isolated write ledger."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from docx import Document
from openpyxl import load_workbook
from pptx import Presentation
from pypdf import PdfReader
from pypdfium2 import PdfDocument

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'test-output/part-10'


def verify():
    flows=json.loads((OUT/'browser-results.json').read_text(encoding='utf-8'))['flows']
    evaluation=json.loads((ROOT/'ml/registry/evaluation-v1.json').read_text(encoding='utf-8'))
    manifest=evaluation['manifest']
    expected=evaluation['comparison']['models'][manifest['candidate']]['test']
    records=[]
    for fmt in ('pdf','docx','pptx','xlsx','md','txt'):
        record=flows[f'export {fmt}']
        path=OUT/'artifacts'/record['filename']
        content=path.read_bytes()
        assert len(content)==record['bytes'] and sha256(content).hexdigest()==record['sha256']
        parts=[]
        visual='NOT RUN'
        if fmt=='pdf':
            reader=PdfReader(path)
            parts=[page.extract_text() for page in reader.pages]
            assert len(parts)>=2 and all(f'Page {index}' in text for index,text in enumerate(parts,1))
            with PdfDocument(path) as document:
                for index in range(len(document)):
                    with closing(document[index]) as page, closing(page.render(scale=1.3)) as bitmap:
                        bitmap.to_pil().save(OUT/'screenshots'/f'pdf-render-{index+1}.png')
            details={'pages':len(reader.pages)}
            visual='All pages rasterized with PDFium; first page also previewed in Chromium'
        elif fmt=='docx':
            doc=Document(path)
            parts=[p.text for p in doc.paragraphs]+[cell.text for table in doc.tables for row in table.rows for cell in row.cells]
            assert len(doc.tables)>=4 and len(doc.tables[0].rows)>=8
            details={'editable_tables':len(doc.tables),'paragraphs':len(doc.paragraphs)}
        elif fmt=='pptx':
            deck=Presentation(path)
            tables=[shape.table for slide in deck.slides for shape in slide.shapes if shape.has_table]
            charts=[shape.chart for slide in deck.slides for shape in slide.shapes if shape.has_chart]
            parts=[shape.text for slide in deck.slides for shape in slide.shapes if shape.has_text_frame]
            parts.extend(cell.text for table in tables for row in table.rows for cell in row.cells)
            assert len(tables)>=4 and len(charts)==1
            assert round(expected['accuracy'],4) in charts[0].series[0].values
            assert all(shape.top+shape.height<=deck.slide_height+1000 and shape.left+shape.width<=deck.slide_width+1000
                       for slide in deck.slides for shape in slide.shapes)
            details={'slides':len(deck.slides),'editable_tables':len(tables),'editable_charts':len(charts)}
        elif fmt=='xlsx':
            with closing(load_workbook(path,data_only=False)) as book:
                parts=[str(cell.value) for sheet in book for row in sheet for cell in row if cell.value is not None]
                cells=[cell for sheet in book for row in sheet for cell in row if cell.value is not None]
                assert not any(cell.data_type=='f' for cell in cells)
                frozen=book['01 Frozen evaluation']
                assert any(cell.value==round(expected['accuracy'],4) for cell in cells)
                assert len(frozen.tables)==1 and len(frozen._charts)==1
                details={'sheets':book.sheetnames,'native_table':True,'native_chart':True,'formula_cells':0}
        else:
            parts=path.read_text(encoding='utf-8').splitlines()
            details={'encoding':'UTF-8','lines':len(parts)}
        normalized=''.join(''.join(parts).split())
        for token in (manifest['dataset_sha256'],manifest['sha256'],str(round(expected['accuracy'],4)),str(round(expected['macro_f1'],4))):
            assert token in normalized,(fmt,token)
        records.append(record | {'structure':details,'structural_validation':'PASSED',
                                 'content_validation':'PASSED','visual_validation':visual})
    (OUT/'export-validation.json').write_text(json.dumps(records,indent=2),encoding='utf-8')

    replay=flows['template_fresh_approval']
    scope=flows['shadow_scoped_read']
    state=(OUT/'isolated-knowledge/knowledge.sqlite3').resolve().as_uri()
    with closing(sqlite3.connect(state+'?mode=ro',uri=True)) as database:
        count=lambda identifier: database.execute('SELECT count(*) FROM agent_approvals WHERE run_id=? AND consumed_at IS NOT NULL',
                                                  (identifier,)).fetchone()[0]
        rows=database.execute('SELECT result,status FROM agent_runs WHERE id=?',(replay['run'],)).fetchone()
        approved=json.loads(rows[0])
        assert rows[1]=='completed' and len(approved['drafts'])==1 and count(replay['run'])==1
        assert count(replay['seed'])==1 and count(scope['run'])==0 and replay['retry_returns_same_result']
        ledger={'scope':'isolated Chromium read and Teach Once replay with duplicate confirmation retry',
                'unauthorized_writes':0,'authorized_replay_writes':len(approved['drafts']),
                'duplicate_writes':count(replay['run'])-len(approved['drafts']),'stale_approval_rejected':replay['old_approval_rejected'],
                'source_run_writes_excluded':count(replay['seed']),'model_calls':replay['model_calls']}
        (OUT/'write-ledger.json').write_text(json.dumps(ledger,indent=2),encoding='utf-8')


if __name__=='__main__':
    verify()
