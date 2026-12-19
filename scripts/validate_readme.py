"""Validate the root README references and its required public media."""
from collections import Counter
from pathlib import Path, PurePosixPath
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
GALLERY = {'part23-landing-full', 'part23-landing-mobile', 'part23-landing', 'part23-workspace',
           'part23-action-agent', 'document-intelligence', 'part23-model-lab',
           'part23-meeting-flow', 'part23-screen-coach', 'part23-artifact-studio'}
PRIVATE = {'data', 'test-output', '.actovyn-run', '.git', 'agent look', 'ui', 'backups', 'models'}
MEDIA_ROOT = 'https://github.com/Trunal2005/ACTOVYN/releases/download/v0.1.0-rc.1/'
CURRENT_MEDIA_ROOT = 'https://github.com/Trunal2005/ACTOVYN/releases/download/v0.1.0-rc.3/'
VIDEOS = {'ACTOVYN-full-walkthrough.mp4', 'ACTOVYN-product-showcase.mp4', 'ACTOVYN-Part-23-showcase.mp4'}
LINK = re.compile(r'\]\(([^()\s]+)\)')
DRIVE_PATH = re.compile(r'(?i)(?:\b[a-z]:[/\\]|file://)')


def headings(path):
    counters = Counter()
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        found = re.match(r'^#{1,6}\s+(.+)$', line)
        if found:
            heading = re.sub(r'[^\w\- ]', '', found[1].lower()).replace(' ', '-')
            suffix = counters[heading]
            yield heading if not suffix else f'{heading}-{suffix}'
            counters[heading] += 1


def exact_target(base, parts):
    current = base
    for part in parts:
        if part not in {item.name for item in current.iterdir()}:
            raise ValueError(f'Missing or differently cased path {part} in {current.relative_to(ROOT)}')
        current /= part
    return current


def main():
    readme = ROOT/'README.md'
    markdown = readme.read_text(encoding='utf-8-sig')
    assert not DRIVE_PATH.search(markdown), 'Absolute workstation path'
    counts = Counter()
    gallery = set()
    videos = set()
    errors = []
    for target in LINK.findall(markdown):
        parts = urlsplit(target)
        if parts.scheme:
            if parts.scheme == 'http' and parts.hostname in {'localhost','127.0.0.1'}:
                counts['loopback'] += 1
            elif parts.scheme == 'https':
                counts['public'] += 1
                if parts.path.endswith('.mp4'):
                    if not target.startswith((MEDIA_ROOT, CURRENT_MEDIA_ROOT)):
                        errors.append(f'Unrecognized video URL {target}')
                    videos.add(PurePosixPath(parts.path).name)
            else:
                errors.append(f'Unsupported scheme {target}')
            continue
        counts['relative'] += 1
        path = PurePosixPath(unquote(parts.path))
        if path.is_absolute() or '..' in path.parts or PRIVATE.intersection(path.parts):
            errors.append(f'Private or invalid path {target}')
            continue
        try:
            resolved = exact_target(ROOT,path.parts) if path.parts else readme
            if parts.fragment and (not resolved.is_file() or parts.fragment not in set(headings(resolved))):
                errors.append(f'Missing anchor {target}')
            if path.parent.as_posix()=='docs/screenshots' and path.suffix=='.webp':
                gallery.add(path.stem)
                data=resolved.read_bytes()
                if len(data)<1000 or len(data)>1_000_000 or data[:4]!=b'RIFF' or data[8:12]!=b'WEBP':
                    errors.append(f'Invalid or oversized capture {target}')
        except (FileNotFoundError, NotADirectoryError, ValueError) as exc:
            errors.append(str(exc))
    if not GALLERY <= gallery:
        errors.append(f'Missing gallery files {sorted(GALLERY-gallery)}')
    if videos!=VIDEOS:
        errors.append(f'Missing verified video references {sorted(VIDEOS-videos)}')
    if errors:
        raise SystemExit('\n'.join(errors))
    print(f'README links {dict(counts)}, screenshots {len(gallery)}, video references {len(videos)}')


if __name__=='__main__':
    main()
