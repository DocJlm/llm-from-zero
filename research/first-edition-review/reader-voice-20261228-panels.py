"""Isolate disclosure differences by rendering the previous author input under the same tag."""
from importlib import import_module
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from itertools import zip_longest
import json
import shutil
import sys

from part17_reader_zip import ROOT,HERE,read,write,digest
tools=import_module('reader-voice-20261228-reader')
git=tools.git
prev=tools.receiver.prev
SELF=Path(__file__).resolve()
PIN=tools.author['visual-search']['queries']['info']['commit']


def panel_list(root,slug):
    doc=(root/'zh-cn'/(slug+'.html')).read_text('utf8')
    return tools.visual.entries.Panels().scan(doc.split('<main ',1)[1].split('</main>',1)[0])


def body(probe,reader,work):
    names=[s[2:] for s in git(reader,'ls-files','-t','-z').decode().split('\0')[:-1] if s.startswith('H ')]
    paths=tools.project.p.step.files(ROOT,PIN)
    selected=sorted(set(names)&paths.keys())
    skipped=sorted(set(names)-paths.keys())
    assert all(n.startswith('research/') for n in skipped),skipped
    assert not {n for n in paths if n.startswith(('docs/','scripts/','tests/'))}-set(selected)
    print('rebuild',PIN,len(selected),len(skipped),flush=True)
    with tools.project.voice.batch(ROOT) as source:
        for name in selected:
            mode,key=paths[name]
            dest=probe/name
            assert mode in ('100644','100755') and dest.is_relative_to(probe) and '..' not in Path(name).parts
            dest.parent.mkdir(exist_ok=True,parents=True)
            with dest.open('xb') as f:
                f.write(source(key,'blob'))
    npm=shutil.which('npm.cmd')
    tasks={}
    def run(label,args,extra=None):
        tasks[label]=prev.command(probe,probe,'author-'+label,args,extra)
    run('install',[npm,'ci','--offline','--ignore-scripts','--no-audit','--no-fund','--registry=https://registry.npmjs.org'])
    run('catalog',['node','scripts/build-catalog.mjs'])
    run('bundle',['node','--max-old-space-size=5760','--max-semi-space-size=8','scripts/stage-pages.mjs',prev.PREVIEW],
        dict(LLM_BOOK_REVIEW_DIR=str(probe),GOMAXPROCS='3',GOMEMLIMIT='480MiB',RAYON_NUM_THREADS='3'))
    site,=probe.glob('pages-*')
    assert not read(site/'manifest.json')['uploaded']
    original=site/'pages'
    build,staged=tools.locate(work)
    actual=staged/'pages'
    cat='docs/.vitepress/theme/data/catalog.json'
    assert digest(reader/cat)==digest(probe/cat)
    diffs=[]
    ref=sha256()
    now=sha256()
    for item in read(reader/cat):
        if item['kind'] not in ('paper','model','course','lab'):
            continue
        slug=item['slug']
        a=panel_list(original,slug)
        b=panel_list(actual,slug)
        ref.update(json.dumps([slug,a],ensure_ascii=False).encode())
        now.update(json.dumps([slug,b],ensure_ascii=False).encode())
        for i,(first,second) in enumerate(zip_longest(a,b)):
            if first!=second:
                diffs.append(dict(page=slug,index=i,author=first,reader=second))
    write(work/'panel-compare.json',diffs)
    proof=dict(manifest=build['manifest'],source=PIN,author=ref.hexdigest(),reader=now.hexdigest(),
               expected=tools.author['voice-page']['panels']['content_sha256'],count=len(diffs),
               sample=digest(work/'panel-compare.json'),program=digest(SELF),tasks=tasks,
               selected=len(selected),skipped=skipped)
    print('panels',ref.hexdigest(),now.hexdigest(),len(diffs),flush=True)
    return proof


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    logs=Path(sys.argv[1]).resolve(strict=True)
    reader,_=tools.receiver.locate(logs)
    with TemporaryDirectory(dir=logs,prefix='auth-') as where:
        result=body(Path(where),reader,logs)
    assert not Path(where).exists()
    write(logs/'compared.json',dict(result,released=True))
