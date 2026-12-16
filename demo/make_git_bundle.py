"""Generate a tiny original Git-history fixture in a new output file."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def generate(output:Path):
    output=output.resolve()
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix='actovyn-demo-') as directory:
        path=Path(directory)
        def git(*args):
            subprocess.run(['git','-c','user.name=ACTOVYN Synthetic Fixture','-c','user.email=fixture@example.invalid',
                            '-c','commit.gpgsign=false',*args],check=True,cwd=path,capture_output=True)
        git('init','-b','main')
        for number,message in [(1,'Add dispatch counter'),(2,'Update dispatch counter')]:
            (path/'dispatch.py').write_text(f'count = {number}\n',encoding='utf-8')
            git('add','dispatch.py')
            git('commit','-m',message)
        git('bundle','create',str(output),'HEAD')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    generate(parser.parse_args().output)
