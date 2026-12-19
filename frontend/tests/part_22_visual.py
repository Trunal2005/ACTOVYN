"""Capture the built synthetic demo at six viewport sizes and record local metrics."""

import argparse
import gzip
import json
from pathlib import Path
from time import perf_counter
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROUTES = {
    'landing': '/',
    'workspace': '/workspace',
    **{f'workspace-{name}': f'/workspace/{name}' for name in (
        'action-agent', 'meeting-flow', 'screen-coach', 'documents', 'memory',
        'github', 'architecture', 'smart-engine', 'teach-once', 'artifact-studio', 'settings',
    )},
    'workspace-smart-engine-model-lab': '/workspace/smart-engine?view=model-lab',
    'demo': '/demo',
}
SIZES = ((1440, 900), (1920, 1080), (1280, 800), (1024, 768), (768, 1024), (390, 844), (320, 720))


def capture(base, out, executable):
    out.mkdir(exist_ok=True, parents=True)
    report = {'routes': {}, 'errors': [], 'external': []}
    with sync_playwright() as play:
        browser = play.chromium.launch(
            executable_path=executable, args=['--enable-unsafe-swiftshader'],
        )
        page = browser.new_page(
            viewport={'width': 1440, 'height': 900}, reduced_motion='reduce',
        )
        page.on('pageerror', lambda error: report['errors'].append(str(error)))

        def local_only(route):
            if urlsplit(route.request.url).netloc == urlsplit(base).netloc:
                route.continue_()
            else:
                report['external'].append(urlsplit(route.request.url).netloc)
                route.abort()

        page.route('**/*', local_only)
        for name, path in ROUTES.items():
            page.set_viewport_size({'width': 1440, 'height': 900})
            start = perf_counter()
            response = page.goto(base + path, wait_until='domcontentloaded')
            assert response and response.ok
            page.locator('h1').first.wait_for()
            page.evaluate('document.fonts.ready')
            entry = {
                'status': response.status,
                'readyMs': round((perf_counter() - start) * 1000),
                'sizes': {},
            }
            page.wait_for_timeout(350)
            for width, height in SIZES:
                page.set_viewport_size({'width': width, 'height': height})
                page.wait_for_timeout(120)
                entry['sizes'][str(width)] = page.evaluate(
                    '({width:document.documentElement.scrollWidth,canvas:document.querySelectorAll("canvas").length})',
                )
                page.screenshot(path=str(out / f'{name}-{width}.png'), animations='disabled')
            if name == 'landing':
                page.set_viewport_size({'width': 1440, 'height': 900})
                page.screenshot(path=str(out / 'landing-full.png'), full_page=True, animations='disabled')
            report['routes'][name] = entry
            print(name, flush=True)
        browser.close()

    assets = Path(__file__).resolve().parents[1] / 'dist/assets'
    report['bundle'] = {}
    for extension in ('.js', '.css'):
        files = list(assets.glob(f'*{extension}'))
        report['bundle'][extension] = {
            'bytes': sum(file.stat().st_size for file in files),
            'gzip': sum(len(gzip.compress(file.read_bytes())) for file in files),
        }
    (out / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    assert not report['errors'] and not report['external']
    for route in report['routes'].values():
        for width, measurements in route['sizes'].items():
            assert measurements['width'] <= int(width) + 1
            assert measurements['canvas'] <= 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('base', nargs='?', default='http://127.0.0.1:8013')
    parser.add_argument('--browser', default=r'C:\Program Files\Google\Chrome\Application\chrome.exe')
    args = parser.parse_args()
    capture(args.base, args.out, args.browser)
