"""Locate direct uses of the eight unavailable external items. Do not infer reading from a link."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,subprocess,sys

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
PIN='24a7295db5e8106dc9367b08419c2e56ca6d3fd3'
AREAS=['docs/zh-cn','docs/.vitepress/theme','labs','scripts','README.md','START_HERE.md']
SUFFIX={'.md','.vue','.mjs','.js','.py','.txt','.json','.yaml','.yml','.toml','.ipynb','.html','.ts','.csv','.jsonl'}


def command(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT)


def digest(payload):
    return sha256(payload).hexdigest()


def search(paths,keys):
    patterns=[q for k in keys for q in ('-e',k)]
    result=subprocess.run(['git','grep','-l','-z','-F','--threads=3',*patterns,PIN,'--',*paths],
                          capture_output=True,cwd=ROOT)
    if result.returncode not in (0,1) or result.stderr:raise RuntimeError(result.stderr[:300])
    names=[n.decode().removeprefix(PIN+':') for n in result.stdout.split(bytes([0])) if n]
    assert bool(names)==(result.returncode==0)
    return sorted(names)


def audit():
    hydro='research/reading/foundations-hydro-20261213.json'
    log='research/reading/foundations-external-access.md'
    frozen=json.loads(command('show',PIN+':'+hydro))
    six=[r['requested'].split('/')[-1] for r in frozen['snapshots'] if '/homework/' in r['requested']]
    assert len(set(six))==len(six)==6
    keys=six+['133146469','1BcYS4bAInDCTo4Ilsc6w4o_SEoFTuHSO','datawhale_p2s']
    # A positive control for every pattern in the same Git revision.
    memo=command('show',PIN+':'+log)
    assert all(k.encode() in memo for k in keys)
    assert search([log,hydro],keys)==sorted([log,hydro])
    names=command('ls-tree','-r','-z','--name-only',PIN,'--',*AREAS).decode().strip(chr(0)).split(chr(0))
    selected=sorted(n for n in names if Path(n).suffix in SUFFIX)
    specs=[':(glob)'+area+'/**/*'+suffix for area in AREAS[:-2] for suffix in sorted(SUFFIX)]+AREAS[-2:]
    actual=sorted(command('ls-files','-z','--',*specs).decode().strip(chr(0)).split(chr(0)))
    assert actual==selected
    hits=search(specs,keys)
    assert set(hits)<=set(selected)
    pages=[n for n in selected if n.startswith('docs/zh-cn/') and n.endswith('.md')]
    assert len(pages)==560
    return dict(pin=PIN,driver=digest(SELF.read_bytes()),log=digest(memo),sample=frozen['schedule_ref'],
                identifiers=keys,areas=AREAS,extensions=sorted(SUFFIX),paths=len(selected),
                counts=Counter(n.split('/')[0] for n in selected),pages=len(pages),
                selection=digest('\n'.join(selected).encode()),matches=hits)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    result=audit()
    dest=SELF.with_suffix('.json')
    if sys.argv[1:]==['--record']:
        with dest.open('xb') as stream:
            stream.write((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    assert json.loads(dest.read_bytes())==result
    print(result['paths'],result['pages'],result['matches'])
