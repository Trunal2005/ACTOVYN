"""Export an actual completed approved issue draft to PDF and XLSX in the isolated UI."""
from hashlib import sha256
from contextlib import closing
import json
from pathlib import Path
from time import perf_counter
from playwright.sync_api import expect,sync_playwright
from pypdf import PdfReader
from openpyxl import load_workbook


def main():
    base='http://127.0.0.1:8021';out=Path('../../part-21/approved-artifacts');out.mkdir(exist_ok=True)
    run=json.loads((out.parent/'browser-documents-meeting.json').read_text())['meeting']['run']
    report={}
    with sync_playwright() as play:
        browser=play.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe')
        context=browser.new_context(accept_downloads=True,viewport={'width':1440,'height':900},reduced_motion='reduce')
        context.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base+'/') else route.abort())
        page=context.new_page()
        verified=context.request.get(base+'/api/v1/agent/runs/'+run).json()
        assert verified['status']=='completed'
        draft=verified['result']['drafts'][0]['preview']['description']
        page.goto(base+'/workspace/action-agent?run='+run)
        page.get_by_role('link',name='Open result in Artifact Studio').click()
        page.get_by_role('button',name='Prepare verified agent result').click()
        expect(page.get_by_label('Paragraph',exact=True)).to_have_value(draft)
        page.get_by_label('Title',exact=True).fill('Verified invoice issue draft')
        page.get_by_role('button',name='Save artifact revision').click();expect(page.get_by_text('Saved artifact revision 1.')).to_be_visible()
        for fmt in ('pdf','xlsx'):
            page.get_by_label('Export format').select_option(fmt)
            started=perf_counter()
            with page.expect_response(lambda reply:'/exports?' in reply.url and reply.request.method=='POST') as response:
                page.get_by_role('button',name='Export saved revision').click()
            assert response.value.ok;receipt=response.value.json();elapsed=perf_counter()-started
            with page.expect_download() as download:
                page.get_by_role('link',name='Download '+receipt['filename'],exact=True).click()
            path=out/receipt['filename'];download.value.save_as(path)
            content=path.read_bytes();assert sha256(content).hexdigest()==receipt['sha256'] and len(content)==receipt['bytes']
            if fmt=='pdf':
                text=' '.join(page.extract_text() or '' for page in PdfReader(path).pages)
            else:
                with closing(load_workbook(path,read_only=True,data_only=False)) as workbook:
                    text=' '.join(str(cell.value) for sheet in workbook for row in sheet.iter_rows() for cell in row if cell.value is not None)
            assert 'invoice' in text.casefold();report[fmt]={'seconds':elapsed,'bytes':len(content),'digestVerified':True,'invoiceText':True}
        browser.close()
    report['approvedRun']=run;report['draftContentMatched']=True
    (out/'result.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(report)


if __name__=='__main__':main()
