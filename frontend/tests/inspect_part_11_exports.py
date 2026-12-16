"""Reopen actual Part 11 browser downloads and check the registered measurements."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from docx import Document
from openpyxl import load_workbook
from pptx import Presentation
from pypdf import PdfReader
from pypdfium2 import PdfDocument

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'test-output/part-11'


def main():
    frozen=json.loads((ROOT/'ml/registry/evaluation-v2.json').read_text(encoding='utf-8'))
    manifest=frozen['manifest']
    winner=frozen['comparison']['models'][manifest['candidate']]['test']
    browser=json.loads((OUT/'browser-results.json').read_text(encoding='utf-8'))
    assert not browser.get('failure') and not browser['outside'] and not browser['errors']
    results=[]
    for format in ('pdf','docx','pptx','xlsx','md','txt'):
        metadata=browser['flows']['export '+format]
        path=OUT/'artifacts'/metadata['filename']
        content=path.read_bytes()
        assert len(content)==metadata['bytes'] and sha256(content).hexdigest()==metadata['sha256']
        visual='NOT RUN'
        if format=='pdf':
            pages=PdfReader(path).pages
            parts=[page.extract_text() for page in pages]
            assert len(parts)>=2 and all(f'Page {index}' in page for index,page in enumerate(parts,1))
            with PdfDocument(path) as document:
                for index in range(len(document)):
                    with closing(document[index]) as page,closing(page.render(scale=1.25)) as bitmap:
                        bitmap.to_pil().save(OUT/'screenshots'/f'research-pdf-{index+1}.png')
            structure={'pages':len(parts)}
            visual='All pages rasterized for inspection'
        elif format=='docx':
            document=Document(path)
            parts=[paragraph.text for paragraph in document.paragraphs]
            parts.extend(cell.text for table in document.tables for row in table.rows for cell in row.cells)
            assert len(document.tables)>=6
            structure={'editable_tables':len(document.tables)}
        elif format=='pptx':
            deck=Presentation(path)
            parts=[shape.text for slide in deck.slides for shape in slide.shapes if shape.has_text_frame]
            tables=[shape.table for slide in deck.slides for shape in slide.shapes if shape.has_table]
            parts.extend(cell.text for table in tables for row in table.rows for cell in row.cells)
            charts=[shape.chart for slide in deck.slides for shape in slide.shapes if shape.has_chart]
            assert len(tables)>=6 and len(charts)==1 and round(winner['accuracy'],4) in charts[0].series[0].values
            assert all(shape.left+shape.width<=deck.slide_width+1000 and shape.top+shape.height<=deck.slide_height+1000
                       for slide in deck.slides for shape in slide.shapes)
            structure={'slides':len(deck.slides),'native_tables':len(tables),'native_charts':len(charts)}
        elif format=='xlsx':
            with closing(load_workbook(path,data_only=False)) as book:
                cells=[cell for sheet in book for row in sheet for cell in row if cell.value is not None]
                parts=[str(cell.value) for cell in cells]
                assert not any(cell.data_type=='f' for cell in cells)
                sheet=book['01 Frozen evaluation']
                assert len(sheet.tables)==len(sheet._charts)==1
                structure={'sheets':book.sheetnames,'native_table':True,'native_chart':True,'formula_cells':0}
        else:
            parts=content.decode('utf-8').splitlines()
            structure={'lines':len(parts),'encoding':'UTF-8'}
        text=''.join(''.join(parts).split())
        for token in (manifest['dataset_sha256'],manifest['sha256'],str(round(winner['accuracy'],4)),
                      str(round(winner['macro_f1'],4)),'guided'):
            assert token in text,(format,token)
        results.append(metadata|{'structural_validation':'PASSED','content_validation':'PASSED',
                                'visual_validation':visual,'structure':structure})
    (OUT/'artifact-validation.json').write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding='utf-8')


if __name__=='__main__':
    main()
