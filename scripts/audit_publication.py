"""Inspect the staged tree locally and report finding categories without values."""
import argparse
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
from zipfile import ZipFile
from io import BytesIO

PRIVATE_DIRS = {'test-output', '.actovyn-run', 'data', 'agent look', 'ui', 'node_modules',
                '.venv', 'dist', '__pycache__', '.pytest_cache', 'backups', 'models', '.ssh'}
PRIVATE_SUFFIXES = {'.pem', '.key', '.pfx', '.p12', '.gguf', '.safetensors', '.onnx', '.pt',
                    '.whl', '.zip', '.blob', '.wav', '.mp3', '.webm', '.log', '.db', '.sqlite', '.sqlite3'}
TEXT_CHECKS = {
    'private key': re.compile(r'-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----'),
    'GitHub token': re.compile(r'(?<!\w)(?:gh[pousr]_[0-9A-Za-z]{30,}|github_pat_[0-9A-Za-z_]{50,})'),
    'cloud key': re.compile(r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\bAIza[0-9A-Za-z_-]{32,}\b|\bsk-[0-9A-Za-z_-]{28,}\b'),
    'credential URL': re.compile(r'\b(?:https?|postgres(?:ql)?|mongodb(?:\+srv)?|mysql|redis)://[^\s/@:]+:[^\s/@]+@',re.I),
    'literal authorization': re.compile(r'(?i)[\x22\x27]authorization[\x22\x27]\s*:\s*[\x22\x27](?:bearer|basic|token) [0-9A-Za-z_+/=-]{15,}[\x22\x27]'),
    'personal filesystem path': re.compile(r'(?i)(?:[a-z]:[\\/]+users[\\/]+(?!example\b)|/Users/[a-z0-9_.-]+/)'),
    'personal email': re.compile(r'(?i)\b[\w.+-]+@(?:gmail|outlook|hotmail|yahoo)\.[a-z]{2,}\b'),
}


def git(*args):
    return subprocess.check_output(('git',*args))


def staged():
    for item in git('ls-files','--stage','-z').split(b'\0'):
        if item:
            metadata,name=item.split(b'\t',1)
            mode,blob,stage=metadata.decode().split()
            yield mode,blob,stage,name.decode('utf-8')


def inspect(name, content):
    path=PurePosixPath(name)
    if (PRIVATE_DIRS.intersection(part.casefold() for part in path.parts[:-1])
            or path.suffix.casefold() in PRIVATE_SUFFIXES
            or (path.name.startswith('.env') and name!='.env.example')):
        return ['private path']
    if len(content)>5*1024*1024:
        return ['over 5 MiB publication threshold']
    if path.suffix in {'.xlsx','.docx','.pptx'}:
        with ZipFile(BytesIO(content)) as office:
            for entry in office.namelist():
                if ('vbaProject' in entry or '/embeddings/' in entry or '/externalLinks/' in entry
                        or (entry.endswith('.rels') and b'TargetMode="External"' in office.read(entry))):
                    return ['embedded or external office content']
        return []
    if path.suffix in {'.png','.webp','.ttf','.pdf'}:
        return []
    try:
        text=content.decode('utf-8-sig')
    except UnicodeDecodeError:
        return ['unreviewed binary encoding']
    return [kind for kind,check in TEXT_CHECKS.items() if check.search(text)]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report',type=Path)
    args=parser.parse_args()
    files=[]
    issues=[]
    for mode,blob,stage,name in staged():
        if mode not in {'100644','100755'} or stage!='0':
            issues.append({'path':name,'categories':['non-regular or unmerged index entry']})
            continue
        data=git('cat-file','blob',blob)
        categories=inspect(name,data)
        if categories:
            issues.append({'path':name,'categories':categories})
        files.append({'path':name,'bytes':len(data)})
    output={'files':len(files),'bytes':sum(row['bytes'] for row in files),
            'largest':sorted(files,key=lambda row:row['bytes'],reverse=True)[:8],'findings':issues}
    rendered=json.dumps(output,indent=2)
    if args.report:
        args.report.write_text(rendered+'\n',encoding='utf-8')
    print(rendered)
    return int(bool(issues or not files))


if __name__=='__main__':
    raise SystemExit(main())
