"""Bounded static repository inspection. Imported content is data only."""
import ast
import base64
from contextlib import contextmanager
from hashlib import sha1
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
from shutil import which
import subprocess
from time import monotonic

import httpx

FILE_LIMIT = 180
FILE_BYTES = 96 * 1024
TOTAL_BYTES = 4 * 1024 * 1024
ALLOWED = {'.py', '.js', '.jsx', '.ts', '.tsx', '.md', '.toml', '.json', '.yml', '.yaml', '.txt', '.css'}
EXCLUDED = {'node_modules', 'dist', 'build', 'vendor', 'coverage', 'data', 'test-output', '__pycache__', 'venv'}
SECRET_NAME = re.compile(r'(^|[._-])(?:secret\w*|credentials?|private[_-]?key|token|id_rsa|id_ed25519)([._-]|$)', re.I)
SECRET_CONTENT = re.compile(r'-----BEGIN [\w ]*PRIVATE KEY-----|\b(?:gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{24,}|AKIA[A-Z0-9]{16})\b|(?:password|api[_-]?key|access[_-]?token)\s*[:=]\s*[\'\"][^\'\"\r\n]{12,}', re.I)
GITHUB_URL = re.compile(r'https://github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/([A-Za-z0-9_][A-Za-z0-9_.-]{0,99})/?')
GIT_SHA = re.compile(r'[0-9a-f]{40}')


def allowed_path(path):
    parts = path.split('/')
    return (len(path) <= 420 and len(parts) <= 20 and all(part and not part.startswith('.') and
            part.casefold() not in EXCLUDED and not SECRET_NAME.search(part) and
            not re.search(r'[\\:\x00-\x1f]', part) for part in parts) and
            PurePosixPath(path).suffix.lower() in ALLOWED)


def safe_source(path, data):
    if not allowed_path(path) or len(data) > FILE_BYTES or b'\x00' in data:
        return None
    try:
        value = data.decode('utf-8')
    except UnicodeDecodeError:
        return None
    return None if SECRET_CONTENT.search(value) else value


FRONTEND = ('.ts','.tsx','.js','.jsx')
PROJECT = Path(__file__).resolve().parents[2]


def parse_frontend(files):
    node = which('node')
    parser = PROJECT / 'scripts' / 'repository' / 'typescript-ast.cjs'
    if not files or not node or not (PROJECT/'frontend/node_modules/typescript/lib/typescript.js').is_file():
        return {}
    environment = {key:value for key,value in os.environ.items() if key.upper() in {'SYSTEMROOT','WINDIR','TEMP','TMP','PATH'}}
    try:
        result = subprocess.run([node,'--max-old-space-size=256',str(parser)],input=json.dumps(files,ensure_ascii=False).encode(),
                                stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,cwd=PROJECT,env=environment,timeout=18,
                                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),check=True)
        return json.loads(result.stdout)
    except (OSError,subprocess.SubprocessError,ValueError):
        return {}


def python_facts(path, source):
    symbols,references = [],[]
    try:
        tree = ast.parse(source.removeprefix('\ufeff'))
    except (SyntaxError,ValueError,RecursionError):
        return {'symbols':symbols,'references':references,'error':True}
    package = path.split('/')[:-1]
    lines = source.splitlines()
    for node in ast.walk(tree):
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
            symbols.append({'path':path,'name':node.name,'kind':'class' if isinstance(node,ast.ClassDef) else 'function',
                            'line':node.lineno,'end_line':node.end_lineno})
        if not isinstance(node,(ast.Import,ast.ImportFrom)):
            continue
        candidates = [[alias.name] for alias in node.names]
        if isinstance(node,ast.ImportFrom):
            if node.level > len(package):
                candidates = [['.'*node.level+(node.module or alias.name)] for alias in node.names]
            else:
                prefix = package[:len(package)+1-node.level] if node.level else []
                base = '.'.join(prefix+([node.module] if node.module else []))
                candidates = [[f'{base}.{alias.name}'.strip('.'),base] for alias in node.names]
        references.extend({'names':names,'line':node.lineno,'statement':lines[node.lineno-1].strip(),'resolver':'python'} for names in candidates)
    return {'symbols':symbols,'references':references,'error':False}


def frontend_target(path, specifier, files):
    if not specifier.startswith(('./','../')) or '\\' in specifier:
        return None
    anchor = posixpath.normpath(posixpath.join(posixpath.dirname(path),specifier))
    if anchor.startswith('../'):
        return None
    extension = PurePosixPath(anchor).suffix
    substitute = tuple(anchor.removesuffix(extension)+suffix for suffix in ('.ts','.tsx')) if extension in ('.js','.jsx') else ()
    for candidate in (*substitute,anchor,*(anchor+suffix for suffix in FRONTEND),*(anchor+'/index'+suffix for suffix in FRONTEND)):
        if candidate in files:
            return candidate
    return None


def analyze(files, cached=None):
    modules = {}
    for path in files:
        if not path.endswith('.py'):
            continue
        name = path.removesuffix('.py').replace('/', '.').removesuffix('.__init__')
        modules.setdefault(name, []).append(path)
        if name.startswith('src.'):
            modules.setdefault(name[4:], []).append(path)
    facts = dict(cached or {})
    missing = {path:source for path,source in files.items() if path not in facts}
    facts.update({path:python_facts(path,source) for path,source in missing.items() if path.endswith('.py')})
    frontend_files = {path:source for path,source in missing.items() if path.endswith(FRONTEND)}
    facts.update(parse_frontend(frontend_files))
    symbols, edges, unresolved = [], [], []
    errors = sorted(set(frontend_files)-set(facts))
    for path,fact in facts.items():
        if fact['error']:
            errors.append(path)
            continue
        symbols.extend(fact['symbols'])
        for reference in fact['references']:
            names = reference['names']
            target = (frontend_target(path,names[0],files) if reference['resolver'] == 'frontend' else
                      next((modules[name][0] for name in names if len(modules.get(name,[])) == 1),None))
            edge = {'source':path,'target':target or names[0],'line':reference['line'],'statement':reference['statement']}
            if target and target != path:
                edges.append(edge)
            elif not target:
                unresolved.append(edge)
    return {'symbols':symbols, 'edges':edges, 'unresolved':unresolved, 'parse_errors':errors,
            'cycles': cycles(files, edges),'_parser_cache':facts,'_parser_revision':'ast-v2-ts-5.9.3'}


def cycles(files, edges):
    """Find strongly connected components using two bounded depth-first traversals."""
    outward = {path:set() for path in files}
    inward = {path:set() for path in files}
    for edge in edges:
        source, target = edge['source'], edge['target']
        outward[source].add(target)
        inward[target].add(source)
    seen, order = set(), []

    def visit(path, links, output):
        if path in seen:
            return
        seen.add(path)
        for adjacent in sorted(links[path]):
            visit(adjacent,links,output)
        output.append(path)

    for path in sorted(files):
        visit(path,outward,order)
    seen.clear()
    result = []
    for path in reversed(order):
        group = []
        visit(path,inward,group)
        if len(group) > 1:
            result.append(sorted(group))
    return result


def github_identity(url):
    match = GITHUB_URL.fullmatch(url)
    if not match:
        raise ValueError('Use an HTTPS GitHub repository URL with an owner and repository name.')
    owner, repo = match.groups()
    return owner, repo.removesuffix('.git')


@contextmanager
def github_client(url):
    owner, repo = github_identity(url)
    base = f'/repos/{owner}/{repo}'
    deadline = monotonic() + 45
    with httpx.Client(base_url='https://api.github.com', trust_env=False, follow_redirects=False,
                      timeout=8, headers={'Accept':'application/vnd.github+json','User-Agent':'ACTOVYN-local'}) as client:
        def get(path, params=None):
            with client.stream('GET', base + path, params=params) as response:
                response.raise_for_status()
                chunks = bytearray()
                for chunk in response.iter_bytes():
                    chunks.extend(chunk)
                    if len(chunks) > 5_000_000 or monotonic() > deadline:
                        raise ValueError('Public repository response exceeded its budget.')
            return json.loads(chunks)

        yield get


def public_repository(url, ref):
    with github_client(url) as get:
        if not ref:
            metadata = get('')
            if metadata.get('private') is not False:
                raise ValueError('Only public repositories are supported.')
            ref = metadata['default_branch']
        commit = get('/commits', {'sha':ref,'per_page':1})[0]
        commit_sha, tree_sha = commit['sha'], commit['commit']['tree']['sha']
        if not GIT_SHA.fullmatch(commit_sha) or not GIT_SHA.fullmatch(tree_sha):
            raise ValueError('GitHub did not return a valid snapshot identity.')
        tree = get(f'/git/trees/{tree_sha}', {'recursive':'1'})
        entries = [entry for entry in tree['tree'] if entry['mode'] in {'100644','100755'} and
                   entry['type'] == 'blob' and allowed_path(entry['path']) and entry.get('size',FILE_BYTES+1) <= FILE_BYTES]
        files, total = {}, 0
        for entry in entries[:24]:
            sha = entry['sha']
            if not GIT_SHA.fullmatch(sha) or total + entry['size'] > TOTAL_BYTES:
                continue
            blob = get(f'/git/blobs/{sha}')
            data = base64.b64decode(''.join(blob['content'].split()), validate=True)
            if sha1(f'blob {len(data)}\0'.encode() + data).hexdigest() != sha:
                raise ValueError('GitHub blob hash did not match the snapshot tree.')
            total += len(data)
            if (safe := safe_source(entry['path'],data)) is not None:
                files[entry['path']] = safe
        return files, commit_sha, len(entries) > 24 or bool(tree.get('truncated'))


def public_metadata(url):
    with github_client(url) as get:
        issues = get('/issues', {'state':'all','per_page':15})
        pulls = get('/pulls', {'state':'all','per_page':15})
        commits = get('/commits', {'per_page':12})
    def item(row):
        title = row['title'][:240]
        return {'number':row['number'],'title':title if not SECRET_CONTENT.search(title) else '[filtered]',
                'state':row['state'],'updated':row['updated_at']}
    summaries = []
    for row in commits:
        message = row['commit']['message'].splitlines()[0][:240]
        if GIT_SHA.fullmatch(row['sha']) and not SECRET_CONTENT.search(message):
            summaries.append({'sha':row['sha'],'title':message,'date':row['commit']['committer']['date']})
    return {'issues':[item(row) for row in issues if 'pull_request' not in row],
            'pulls':[item(row) for row in pulls], 'commits':summaries}


def public_detail(url,kind,number):
    """Follow fixed public REST paths. Bound each untrusted text and list."""
    def text(value,limit):
        if not isinstance(value,str):
            return ''
        return '[filtered]' if SECRET_CONTENT.search(value) else value[:limit]

    def comment(row):
        user=row.get('user') or {}
        return {'author':text(user.get('login'),80),'body':text(row.get('body'),1800)}

    params={'per_page':12}
    with github_client(url) as get:
        if get('').get('private') is not False:
            raise ValueError('Only public repositories are supported.')
        row=get(f'/pulls/{number}' if kind=='pull' else f'/issues/{number}')
        if kind=='issue' and 'pull_request' in row:
            raise ValueError('This number is a pull request.')
        issues=get(f'/issues/{number}/comments',params)
        reviews=get(f'/pulls/{number}/reviews',params) if kind=='pull' else []
        files=get(f'/pulls/{number}/files',params) if kind=='pull' else []
        inline=get(f'/pulls/{number}/comments',params) if kind=='pull' else []
    if not (isinstance(row,dict) and row.get('number')==number
            and all(isinstance(value,list) for value in (issues,reviews,files,inline))):
        raise ValueError('GitHub returned invalid detail data.')
    if kind=='pull' and not all(GIT_SHA.fullmatch((row.get(ref) or {}).get('sha','')) for ref in ('base','head')):
        raise ValueError('GitHub returned invalid commit identities.')
    return {'kind':kind,'number':number,'title':text(row.get('title'),250),'body':text(row.get('body'),8000),
            'state':text(row.get('state'),20),'base_sha':row['base']['sha'] if kind=='pull' else None,
            'head_sha':row['head']['sha'] if kind=='pull' else None,
            'comments':[comment(item) for item in issues[:12]],'reviews':[
                {**comment(item),'state':text(item.get('state'),24)} for item in reviews[:12]],
            'inline_comments':[{**comment(item),'path':text(item.get('path'),420)} for item in inline[:12]],
            'files':[{'path':text(item.get('filename'),420),'status':text(item.get('status'),20),
                      'additions':item.get('additions',0),'deletions':item.get('deletions',0),
                      'patch':text(item.get('patch'),5000) or None} for item in files[:12]],
            'limited':any(len(value)>=12 for value in (issues,reviews,files,inline)) or
                       any(len(item.get('patch') or '')>5000 for item in files[:12])}
