"""Verify live ranking through the built app and capture its actual output."""
import argparse
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from part_18_model_lab import capture


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', required=True)
    parser.add_argument('--base', default='http://127.0.0.1:8000')
    parser.add_argument('--screenshot', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    with sync_playwright() as play:
        browser = play.chromium.launch(executable_path=args.browser)
        page = browser.new_page(viewport={'width': 1440, 'height': 1050}, reduced_motion='reduce')
        errors, outside = [], []

        def local_only(route):
            if route.request.url.startswith(args.base + '/'):
                route.continue_()
            else:
                outside.append(route.request.url)
                route.abort()

        page.route('**/*', local_only)
        page.on('pageerror', lambda error: errors.append(str(error)))
        verified = []
        for path in ('/workspace', '/workspace/action-agent', '/workspace/smart-engine', '/workspace/smart-engine?view=model-lab'):
            reply = page.goto(args.base + path, wait_until='domcontentloaded')
            assert reply and reply.ok
            verified.append(page.url)
        panel = page.get_by_test_id('part19-evidence-lab')
        panel.locator('summary').click()
        expect(panel.get_by_role('heading', name='Recorded SmolLM2 planning fit')).to_be_visible()
        with page.expect_response(lambda reply: reply.url.endswith('/api/v1/evidence-experiment/rank')) as live:
            panel.get_by_role('button', name='Rank synthetic passages').click()
        assert live.value.ok
        first = live.value.json()
        expect(panel.get_by_text('live synthetic ranking', exact=False)).to_be_visible()
        panel.get_by_label('Candidate passages', exact=False).fill(
            'Handoff | The rinse cycle was logged.\nReference | The spare battery is at 12 volts.\n'
            'Final check | The rinse cycle was completed in 15 minutes.')
        with page.expect_response(lambda reply: reply.url.endswith('/api/v1/evidence-experiment/rank')) as next_run:
            panel.get_by_role('button', name='Rank synthetic passages').click()
        second = next_run.value.json()
        assert next_run.value.ok and len(first['rankings']) == 2 and len(second['rankings']) == 3
        expect(panel.get_by_role('row')).to_have_count(4)
        page.evaluate('document.fonts.ready')
        capture(panel, args.screenshot)
        assert not errors and not outside, (errors, outside)
        args.report.write_text(json.dumps({'urls': verified, 'endpoint': next_run.value.url,
                                         'first': first, 'second': second, 'pageErrors': errors,
                                         'externalRequests': outside}, indent=2) + '\n', encoding='utf-8', newline='\n')
        browser.close()


if __name__ == '__main__':
    main()
