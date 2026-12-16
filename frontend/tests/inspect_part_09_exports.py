"""Reopen the actual Chromium downloads and record structural and content checks."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

from docx import Document
from openpyxl import load_workbook
from pptx import Presentation
from pypdf import PdfReader
from pypdfium2 import PdfDocument


OUT = Path(__file__).resolve().parents[2] / 'test-output/part-09'


def inspect(path, kind):
    visual = 'NOT RUN'
    if kind == 'pdf':
        reader = PdfReader(path)
        parts = [page.extract_text() for page in reader.pages]
        with PdfDocument(path) as pdf, closing(pdf[0]) as page, closing(page.render()) as bitmap:
            assert bitmap.width > 100 and bitmap.height > 100
        structure = {'pages':len(parts)}
        visual = 'First page rendered locally and captured in Chromium'
    elif kind == 'docx':
        document = Document(path)
        parts = [paragraph.text for paragraph in document.paragraphs]
        assert document.tables[0].cell(1,0).text=='Verify Wednesday handoff'
        assert document.tables[0].cell(1,1).text=='Pending'
        structure = {'paragraphs':len(parts),'tables':len(document.tables)}
    elif kind == 'pptx':
        slides = Presentation(path).slides
        parts = [shape.text for slide in slides for shape in slide.shapes if shape.has_text_frame]
        structure = {'slides':len(slides),'editable_text_objects':len(parts)}
    elif kind == 'xlsx':
        with closing(load_workbook(path,read_only=True,data_only=False)) as document:
            cells = [cell for sheet in document for row in sheet.iter_rows() for cell in row if cell.value is not None]
            formulas = sum(cell.data_type=='f' for cell in cells)
            assert formulas==0
            assert any(cell.value=='=1+2' and cell.data_type=='s' for cell in cells)
            assert any(cell.value=='Pending' for cell in cells)
            parts = [str(cell.value) for cell in cells]
            structure = {'sheets':document.sheetnames,'populated_cells':len(cells),'formulas':formulas}
    else:
        contents = path.read_text(encoding='utf-8')
        parts = contents.splitlines()
        if kind=='md':
            assert contents.startswith('# ') and '\n## ' in contents
        structure = {'encoding':'UTF-8','lines':len(parts)}
    assert parts
    combined = '\n'.join(parts)
    for expected in ('Document evidence brief','Wednesday','release-notes.txt'):
        assert expected in combined,(kind,expected)
    return {'structure':structure,'structural_validation':'PASSED','content_validation':'PASSED','visual_validation':visual}


if __name__=='__main__':
    records = []
    flows = json.loads((OUT/'browser-results.json').read_text(encoding='utf-8'))['flows']
    for kind in ('pdf','docx','pptx','xlsx','md','txt'):
        metadata = flows[f'export {kind}']
        path = OUT/'artifacts'/metadata['filename']
        content = path.read_bytes()
        assert len(content)==metadata['bytes'] and sha256(content).hexdigest()==metadata['sha256']
        records.append(metadata | inspect(path,kind))
    (OUT/'export-validation.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
