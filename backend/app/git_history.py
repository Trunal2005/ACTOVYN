"""Inspect explicitly supplied self-contained Git bundles in disposable bare stores."""
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic,sleep
from typing import Literal

import psutil
from pydantic import BaseModel

from .repository_analysis import SECRET_CONTENT, allowed_path

MAX_BUNDLE=10*1024*1024
IDENTITY=re.compile(r'^[a-f0-9]{40}$')
GIT_WINDOWS=Path('C:/Program Files/Git/cmd/git.exe')


class GitHistoryError(ValueError):
    pass


class ChangedFile(BaseModel):
    path: str
    added: int | None
    removed: int | None


class CommitSummary(BaseModel):
    sha: str
    parents: list[str]
    date: str
    author: str
    title: str
    files: list[ChangedFile]
    patch_status: Literal['available','empty','filtered','truncated','merge']


class Commit(CommitSummary):
    patch: str | None = None


class ImportedHistory(BaseModel):
    head: str
    branch: str
    commits: list[Commit]
    limited: bool


def executable():
    path=GIT_WINDOWS if os.name=='nt' else Path('/usr/bin/git')
    if path.is_file() and not path.is_symlink():
        return path
    raise GitHistoryError('Git was not found at the supported local installation path.')


def run_git(git,folder,environment,deadline,*args,limit=110_000):
    result=folder/'git.stdout'
    if monotonic()>=deadline:
        raise GitHistoryError('The history import reached its time limit.')
    with result.open('wb') as output:
        with subprocess.Popen([str(git),'--no-pager','-c','core.longpaths=true',*args],cwd=folder,env=environment,stdin=subprocess.DEVNULL,
                              stdout=output,stderr=subprocess.DEVNULL,
                              creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as process:
            group=psutil.Process(process.pid)
            descendants=[]
            try:
                while process.poll() is None:
                    sleep(.025)
                    if result.stat().st_size>limit:
                        return None
                    if monotonic()>=deadline:
                        raise GitHistoryError('The history import reached its time limit.')
                    try:
                        descendants=group.children(recursive=True)
                        working_set=sum(item.memory_info().rss for item in [group,*descendants])
                        if working_set>400*1024*1024:
                            raise GitHistoryError('Git reached its local memory limit.')
                    except (psutil.NoSuchProcess,psutil.AccessDenied):
                        pass
            finally:
                if process.poll() is None:
                    for child in reversed(descendants):
                        try:
                            child.kill()
                        except (psutil.NoSuchProcess,psutil.AccessDenied):
                            pass
                    process.kill()
                    process.wait()
    if process.returncode:
        raise GitHistoryError('Git could not read this self-contained bundle.')
    if result.stat().st_size>limit:
        return None
    return result.read_bytes().decode('utf-8','replace')


def visible_text(value,limit=400):
    if SECRET_CONTENT.search(value):
        return '[filtered]'
    return re.sub(r'[\x00-\x08\x0b-\x1f]','',value)[:limit]


def import_bundle(data: bytes, staging: Path):
    if not data.startswith(b'# v2 git bundle\n') and not data.startswith(b'# v3 git bundle\n'):
        raise GitHistoryError('Select a Git bundle created from an explicit local repository.')
    git=executable()
    deadline=monotonic()+40
    with TemporaryDirectory(prefix='git-history-',dir=staging) as temporary:
        folder=Path(temporary)
        bundle=folder/'selection.bundle'
        bundle.write_bytes(data)
        environment={key:value for key,value in os.environ.items() if not key.startswith('GIT_')}
        environment.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_ALLOW_PROTOCOL='',
                           GIT_TERMINAL_PROMPT='0',GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')

        def invoke(*args,limit=110_000):
            return run_git(git,folder,environment,deadline,*args,limit=limit)

        invoke('init','--bare','--template=','cache.git')
        prefix=('--git-dir=cache.git','-c','core.hooksPath=missing-hooks')
        heads=invoke(*prefix,'bundle','list-heads','selection.bundle',limit=24_000)
        choices=[]
        for line in (heads or '').splitlines():
            sha,space,ref=line.partition(' ')
            if space and IDENTITY.fullmatch(sha) and (ref=='HEAD' or ref.startswith('refs/heads/')):
                choices.append((sha,ref))
        if not choices:
            raise GitHistoryError('The bundle has no supported branch or HEAD.')
        head,branch=next((item for item in choices if item[1]=='HEAD'),choices[0])
        if invoke(*prefix,'bundle','unbundle','selection.bundle',limit=35_000) is None:
            raise GitHistoryError('The bundle has too many references.')
        log=invoke(*prefix,'log','--max-count=21','-z','--format=%H%x00%P%x00%aI%x00%an%x00%s',head,'--',
                   limit=95_000)
        values=(log or '').split('\0')
        if not log or (len(values)-1)%5:
            raise GitHistoryError('Git did not return a bounded commit history.')
        commits=[]
        for offset in range(0,min(len(values)-1,100),5):
            sha,parents,date,author,title=values[offset:offset+5]
            parents=parents.split()
            if not IDENTITY.fullmatch(sha) or not all(IDENTITY.fullmatch(parent) for parent in parents):
                raise GitHistoryError('The bundle returned an invalid commit identity.')
            files=[]
            patch=None
            status='merge'
            if len(parents)<2:
                statistics=invoke(*prefix,'diff-tree','--root','--no-commit-id','--no-renames','-r','-z','--numstat',
                                  '--no-ext-diff','--no-textconv',sha,'--',limit=45_000)
                status='truncated' if statistics is None else 'empty'
                blocked=False
                for entry in (statistics or '').split('\0'):
                    if not entry:
                        continue
                    columns=entry.split('\t',2)
                    if len(columns)!=3 or not allowed_path(columns[2]):
                        blocked=True
                        continue
                    added,removed,path=columns
                    files.append(ChangedFile(path=path,added=int(added) if added.isdigit() else None,
                                             removed=int(removed) if removed.isdigit() else None))
                if blocked:
                    status='filtered'
                elif statistics:
                    raw=invoke(*prefix,'show','--format=','--no-color','--no-ext-diff','--no-textconv','--no-renames',
                               '--patch',sha,'--',limit=52_000)
                    if raw is None:
                        status='truncated'
                    elif SECRET_CONTENT.search(raw):
                        status='filtered'
                    elif raw.strip():
                        status='available'
                        patch=visible_text(raw,52_000)
            commits.append(Commit(sha=sha,parents=parents,date=visible_text(date,100),author=visible_text(author,160),
                                  title=visible_text(title,300),files=files[:120],patch_status=status,patch=patch))
        return ImportedHistory(head=head,branch=visible_text(branch,180),commits=commits,limited=len(values)>101)
