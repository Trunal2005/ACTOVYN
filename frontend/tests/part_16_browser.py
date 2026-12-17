"""Exercise the supported workflow on a running isolated synthetic demo."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
from time import monotonic
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/demo_video'))
from record import BASE, Film, checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', required=True)
    parser.add_argument('--audio', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    source = ROOT/'.actovyn-run/demo-knowledge'
    seed = json.loads((source/'fixture-receipt.json').read_text(encoding='utf-8'))
    narration = args.out/'narration'
    narration.mkdir(exist_ok=True)
    (narration/'dispatch-audio.wav').write_bytes(args.audio.read_bytes())
    flow = Film(args.out, seed)
    film_results = {}
    external = []
    errors = []

    def route(request):
        url = urlsplit(request.request.url)
        if url.scheme in ('http', 'https') and (url.hostname, url.port) != ('127.0.0.1', 8013):
            external.append(url.hostname)
            request.abort()
        else:
            request.continue_()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.browser, args=['--enable-unsafe-swiftshader'])
        context = browser.new_context(viewport={'width':1440,'height':900}, reduced_motion='reduce', accept_downloads=True)
        context.route('**/*', route)
        flow.page = context.new_page()
        flow.page.set_default_timeout(25000)
        flow.page.on('pageerror', lambda error: errors.append(str(error)))
        profile = checks.require(context.request.get(BASE+'/release/status'))
        assert profile.get('synthetic_demo') is True

        flow.open('/workspace')
        expect(flow.page.get_by_role('status', name='', exact=True).filter(has_text='Synthetic demonstration')).to_be_visible()
        guide = flow.page.get_by_role('region', name='Get started')
        expect(guide.get_by_role('link', name='Watch the walkthrough')).to_have_attribute('href','/demo')
        guide.get_by_role('button', name='Dismiss getting started').click()
        flow.page.reload()
        expect(guide).to_have_count(0)
        film_results['first-run dismissal'] = True

        for key in ('workspace', 'documents', 'meeting', 'repository', 'agent'):
            start = monotonic()
            getattr(flow, key)()
            film_results[key] = round(monotonic()-start, 2)
            print(f'Passed {key}', flush=True)

        flow.open('/workspace/action-agent?run='+flow.state['approved_run'])
        link = flow.page.get_by_role('link', name='Open result in Artifact Studio')
        link.click()
        flow.click('Prepare verified agent result')
        expect(flow.page.get_by_label('Paragraph', exact=True)).to_have_value(
            checks.wait_run(flow.page.request, flow.state['approved_run'])['result']['drafts'][0]['preview']['description'])
        flow.type('Title', 'Verified dispatch draft')
        artifact = flow.response('/artifacts?', lambda: flow.click('Save artifact revision'), 'POST')
        flow.click('Export saved revision')
        with flow.page.expect_download() as download:
            flow.page.get_by_role('link', name='Download Verified dispatch draft.pdf').click()
        pdf = args.out/'verified-issue-draft.pdf'
        download.value.save_as(pdf)
        from pypdf import PdfReader
        assert 'dispatch' in ''.join(page.extract_text() for page in PdfReader(pdf).pages).lower()
        film_results['approved draft artifact'] = artifact['id']

        for key in ('reuse', 'screen', 'artifact', 'engine'):
            start = monotonic()
            getattr(flow, key)()
            film_results[key] = round(monotonic()-start, 2)
            print(f'Passed {key}', flush=True)

        samples = ('/workspace', '/workspace/documents', '/workspace/meeting-flow', '/workspace/action-agent', '/workspace/artifact-studio', '/demo')
        for path in samples:
            flow.page.set_viewport_size({'width':320,'height':720})
            flow.open(path)
            assert flow.page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), path
        film_results['320px reflow'] = list(samples)
        flow.open('/workspace')
        flow.page.keyboard.press('Control+k')
        dialog = flow.page.get_by_role('dialog', name='Search workspace')
        expect(dialog).to_be_visible()
        assert dialog.evaluate('node => node.contains(document.activeElement)')
        flow.page.keyboard.press('Escape')
        expect(dialog).to_have_count(0)
        assert not external and not errors, (external, errors)
        browser.close()

    with closing(sqlite3.connect((source/'knowledge.sqlite3').as_uri()+'?mode=ro', uri=True)) as db:
        run = flow.state['approved_run']
        actual = db.execute('SELECT result,status FROM agent_runs WHERE id=?', (run,)).fetchone()
        approval = db.execute('SELECT consumed_at FROM agent_approvals WHERE run_id=?', (run,)).fetchone()
        saved, = json.loads(actual[0])['drafts']
        draft = db.execute('SELECT draft FROM meeting_findings WHERE id=? AND meeting=? AND version=?',
                           (saved['draft_id'],saved['meeting'],saved['transcript_version'])).fetchone()[0]
        assert actual[1] == 'completed' and approval[0]
        assert draft == saved['preview']['title']+'\n\n'+saved['preview']['description']
        exports = db.execute('SELECT COUNT(*) FROM artifact_exports WHERE artifact_id=?',(artifact['id'],)).fetchone()[0]
        assert exports >= 1
        film_results['verified effect'] = {'run':run,'draft':saved['draft_id'],'artifact':artifact['id'],
                                           'storedExports':exports, 'approvalConsumed':True}
    (args.out/'acceptance.json').write_text(json.dumps(film_results,indent=2),encoding='utf-8')
    print(json.dumps(film_results,indent=2))


if __name__ == '__main__':
    main()
