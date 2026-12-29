"""Re-run the Part II reader steps without replacing historical results. Windows and Git Bash."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import shutil
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
flow = import_module('part02-workflow')
packages = import_module('part02-packages')
merge = import_module('part02-git-merge')
DOCS = flow.DOCS
SLUGS = {r['order']: r['slug'].split('/')[-1] for r in json.loads(
    (ROOT/'docs/.vitepress/theme/data/catalog.json').read_bytes()) if r['kind']=='course' and 201<=r['order']<=210}


def prepare():
    assert set(SLUGS) == set(range(201,211))
    for k in list(os.environ):
        if k.startswith('GIT_') or k in ('PYTHONPATH','PYTHONHOME','PYTHONSAFEPATH'):
            del os.environ[k]
    assert sha256(packages.WHEEL.read_bytes()).hexdigest() == packages.SHA
    os.environ.update(PIP_CONFIG_FILE=os.devnull,PIP_NO_INDEX='1',PIP_NO_CACHE_DIR='1',
                      PIP_FIND_LINKS=packages.WHEEL.parent.as_uri(),PYTHONDONTWRITEBYTECODE='1')
    if not os.environ.get('REVIEW_BASH'):
        git = Path(shutil.which('git')).resolve(strict=True)
        os.environ['REVIEW_BASH'] = str((git.parents[1]/'bin/bash.exe').resolve(strict=True))


def note_checks(tmp):
    commands=flow.fences(SLUGS[201])
    shell = flow.listing(commands,"Set-Location 'my notes'", 'Get-Content -LiteralPath')
    posix = flow.listing(commands,"cd 'my notes'", 'cat ../notes.txt')
    outcomes=[]
    child='这是子目录的笔记。'
    first='第一天：认识文件。'
    second='第二天：运行 Python。'
    for name in ['powershell','pwsh','bash']:
        study = tmp / ('路径 '+name) / 'llm-study'
        (study/'my notes/notes.txt').write_bytes((child+'\n').encode())
        if name=='bash':
            out=flow.run([os.environ['REVIEW_BASH'],'--noprofile','--norc','-c',posix],study).stdout
        else:
            out=flow.powershell(name,study,shell)
        assert out.strip().splitlines()[-3:]==[child,first,second],out
        outcomes.append(name)
    study = tmp / '路径 powershell/llm-study'
    script=(study/'read_notes.py').read_text('utf8')
    assert script.count('notes = folder / "notes.txt"')==1
    flow.save(study,'read_here.py',script.replace('notes = folder / "notes.txt"','notes = Path("notes.txt")'))
    test=flow.listing(flow.fences(SLUGS[202]),"Set-Location 'my notes'",'read_notes.py')
    for name in ['powershell','pwsh']:
        assert flow.powershell(name,study,test).strip().splitlines()==[first,second]
        assert flow.powershell(name,study,test.replace('read_notes.py','read_here.py')).strip()==child
    return dict(shells=outcomes,script_location=[first,second],working_directory=child)


def baseline(tmp):
    fs=flow.filesystem(tmp)
    study=tmp/'路径 powershell/llm-study'
    print('three shells',flush=True)
    env=flow.environment(study)
    notes=note_checks(tmp)
    print('venv, package and two same-name notes',flush=True)
    programs=flow.programming(study)
    print('published summary, exceptions, pdb',flush=True)
    git=flow.version_control(tmp,study)
    print('main and percentage branch',flush=True)
    other=tmp/'合并'
    other.mkdir()
    result=merge.trial(other)
    examples=import_module('part02-examples').report
    assert examples['source_sha256'].items() <= {s:sha256((DOCS/(s+'.md')).read_bytes()).hexdigest()
        for s in SLUGS.values()}.items()
    print('six architecture checks,',len(examples['records']),'cross-chapter runs',flush=True)
    return dict(files=fs,environment=env,notes=notes,programs=programs,git=git,
                architecture=result['checks'],examples=examples['records'])


def main():
    prepare()
    with TemporaryDirectory(prefix='练习 回放 ') as name:
        result=baseline(Path(name))
    assert not Path(name).exists()
    print('released',flush=True)
    return result


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    report=main()
    if '--record' in sys.argv:
        Path(__file__).with_suffix('.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
