"""Open each release placement in Chromium, intercept downloads locally and compare the staged ZIP bytes."""
from collections import Counter
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import os
import sys
from part17_reader_zip import digest,read,write

SELF=Path(__file__).resolve()
SCRIPT=SELF.with_suffix('.js')
checks=import_module('edition-v1-20270101-checks')
http=checks.ui.http


def verify(data):
    assert data['program']==digest(SELF) and data['script']==digest(SCRIPT)
    assert data['tag']==checks.build.TAG and not data['online'] and not data['uploaded']
    assert data['released'] and len(data['placements'])==67 and len(data['files'])==29
    assert all(url.startswith(checks.BASE) for _,url,_ in data['placements'])
    assert len({slug for slug,url,h in data['placements']})==data['pages']
    assert {url:h for _,url,h in data['placements']}==data['files']
    actual,requested,saved,hashes=[],[],[],{}
    for group in data['batches']:
        assert not group['errors']
        actual.extend(group['checks'])
        requested.extend(group['requests'])
        saved.extend(group['saved'])
        hashes.update(group['hashes'])
    assert len(actual)==134
    assert Counter((w,slug,url) for w,slug,i,url in actual)==Counter(
        (w,slug,url) for w in [320,1280] for slug,url,_ in data['placements'])
    assert len(saved)==len(requested)==len(hashes)==29 and hashes==data['files']
    assert {url for w,url in requested}==hashes.keys()
    assert Counter(requested_key for requested_key in map(tuple,requested))==Counter((w,url) for w,slug,url in saved)
    assert all((w,slug,url) in {(a,b,d) for a,b,c,d in actual} for w,slug,url in saved)
    assert {w for w,_,url in saved}=={320,1280} and data['bytes']==738928433
    print('hydrated placements',data['pages'],len(actual),'saved',len(saved),Counter(w for w,url in requested),flush=True)


def run(work,cli):
    with checks.for_version(work,300):
        repo,proof,stage=checks.site.locate(work,True)
    lookup=read(work/'compare.json')
    assert lookup['manifest']==proof['manifest'] and lookup['source']==proof['source']
    sizes=read(repo/'docs/.vitepress/zip-sizes.json')
    assets={r['url']:r for r in read(stage/'manifest.json')['release']}
    assert len(assets)==29
    chosen={}
    plan={}
    for slug,url,h in lookup['links']:
        row=assets[url]
        assert h==row['sha256'] and url==checks.BASE+row['name']
        spec=sizes[h]
        assert spec['download']==row['bytes']
        test=None
        if url not in chosen:
            test=320 if len(chosen)%2==0 else 1280
            chosen[url]=test
        label='下载 {download} 字节，解压后 {files} 个文件合计 {unpacked} 字节'.format(**spec)
        plan.setdefault(slug,[]).append(dict(url=url,label=label,run=test))
    assert set(chosen)==set(assets)
    groups=[]
    current=[]
    size=0
    for slug,links in plan.items():
        extra=sum(assets[r['url']]['bytes'] for r in links if r['run'])
        if current and (len(current)==7 or size+extra>140000000):
            groups.append(current)
            current=[]
            size=0
        current.append(dict(slug=slug,links=links))
        size+=extra
    if current:groups.append(current)
    program=SCRIPT.read_text('utf8')
    port=http.PORT+301
    out=work/'output/playwright/full-attachments'
    out.mkdir(parents=True,exist_ok=True)
    reports=[]
    for i,rows in enumerate(groups):
        requested={r['url'] for row in rows for r in row['links'] if r['run']}
        dest=out/f'part-{i}.json'
        if not dest.exists():
            with TemporaryDirectory(dir=out,prefix='receive-') as folder:
                root=Path(folder).resolve(strict=True)
                files={u:dict(file=(stage/'release'/assets[u]['name']).as_posix(),name=assets[u]['name'])
                       for u in requested}
                conf=dict(rows=rows,files=files,base=f'http://127.0.0.1:{port}/llm-from-zero/',folder=root.as_posix())
                driver=root/'check.js'
                driver.write_text(program.replace('__CONFIG__',json.dumps(conf,ensure_ascii=False)),encoding='utf8')
                with patch.object(http,'PORT',port),http.serve(root,stage/'pages'):
                    item=http.cli_run.exercise(str(cli),driver)
                assert not item['errors'],item['errors'][:2]
                assert {q.name for q in root.glob('*.zip')}=={f['name'] for f in files.values()}
                hashes={}
                for u,f in files.items():
                    p=root/f['name']
                    assert p.resolve(strict=True).parent==root and p.stat().st_size==assets[u]['bytes']
                    assert digest(p)==digest(Path(f['file']))==assets[u]['sha256']
                    hashes[u]=assets[u]['sha256']
            assert not os.path.lexists(folder)
            write(dest,dict(**item,hashes=hashes,manifest=proof['manifest'],script=digest(SCRIPT),program=digest(SELF)))
        log=read(dest)
        assert log['manifest']==proof['manifest'] and log['script']==digest(SCRIPT) and log['program']==digest(SELF)
        assert requested==set(log['hashes'])
        reports.append(log)
        print('browser attachment batch',i+1,len(groups),len(rows),len(requested),flush=True)
    result=dict(program=digest(SELF),script=digest(SCRIPT),tag=checks.build.TAG,online=False,uploaded=False,
                source=proof['source'],manifest=proof['manifest'],files=lookup['assets'],placements=lookup['links'],
                pages=len(plan),batches=reports,released=True,bytes=sum(t['bytes'] for t in assets.values()))
    verify(result)
    write(work/'downloads-all.json',result)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    checks.history.run.h.b.repo.last.shell()
    run(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).resolve(strict=True))
