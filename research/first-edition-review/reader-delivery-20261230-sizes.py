"""Measure which generated chunks are actually used. Results are local bytes, not a network benchmark."""
from importlib import import_module
from pathlib import Path
import json
import re
import sys
from unittest.mock import patch
from part17_reader_zip import ROOT,HERE,read,write,digest

probe=import_module('reader-integrated-20261230-browser')
site=import_module('reader-delivery-20261230-site')
http=probe.http
SELF=Path(__file__).resolve()
JS=SELF.with_name('reader-integrated-20261230-sizes.js')


def sample(work,cli):
    repo,mark,stage=site.locate(work)
    output=stage/'pages'
    names=['zh-cn/'+k for k in site.ANCHORS if k not in site.old.ANCHORS]
    names+=['zh-cn/course/15-applications/delivering-a-debuggable-assistant',
            'zh-cn/labs/multimodal-evidence-assistant','zh-cn/resources/index']
    assert len(names)==6
    visits=[]
    sizes={}
    for slug in names:
        html=output/(slug+('index' if slug.endswith('/') else '')+'.html')
        lean,=re.findall(r'<link[^>]+href="/llm-from-zero/([^"]+\.lean\.js)"',html.read_text('utf8'))
        full=lean.removesuffix('.lean.js')+'.js'
        sizes[slug]=dict(html=html.stat().st_size,lean=lean,full=full,
                         leanBytes=(output/lean).stat().st_size,fullBytes=(output/full).stat().st_size)
        visits.append(dict(slug=slug,lean=lean))
    folder=work/'output/playwright/updated-sizes'
    folder.mkdir(parents=True,exist_ok=True)
    port=http.PORT+21
    config=dict(base=f'http://127.0.0.1:{port}/llm-from-zero/',visits=visits)
    script=folder/'run.js'
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(config,ensure_ascii=False)),encoding='utf8')
    with patch.object(http,'PORT',port),http.serve(folder,output):
        result=http.cli_run.exercise(str(cli),script)
    assert not result['errors'],result['errors'][:3]
    assert len(result['results'])==12
    records=[]
    for row in result['results']:
        slug=row['slug']
        cold=row['cold']
        own=sizes[slug]
        assert cold['documents'][2]==own['html']
        files={f:k for f,n,k in cold['scripts']}
        assert files[own['lean']]==own['leanBytes']
        assert all((output/name).stat().st_size==n for name,n in files.items() if n>0)
        transition=row.get('transition')
        assert not transition and own['full'] not in row['observed']
        assert [n for n in files if '.md.' in n]==[own['lean']]
        item=dict(width=row['width'],slug=slug,document=cold['documents'],scripts=len(files),uniqueBytes=sum(files.values()),
                  fullRequest=own['full'] in row['observed'],overflow=cold['overflow'],change=transition,
                  pageChunks=sorted(n for n in files if '.md.' in n))
        records.append(item)
        print('page',row['width'],slug,item['uniqueBytes'],item['fullRequest'],len(item['pageChunks']),flush=True)
    assert {(r['width'],r['slug']) for r in records}=={(i,k) for i in [320,1280] for k in names}
    assert all(r['overflow']<=1 for r in records)
    js=[(f.stat().st_size,f.relative_to(output).as_posix()) for f in (output/'assets').rglob('*.js')]
    write(work/'updated-sizes.json',dict(**mark,program=digest(SELF),script=digest(JS),pages=sizes,visits=records,
           largest=sorted(js,reverse=True)[:5],over500000=sum(n>500000 for n,p in js),scripts=len(js)))


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    view,_=site.build.change.base.reopen(sys.argv[1])
    sample(view.parent,Path(sys.argv[2]).resolve(strict=True))
