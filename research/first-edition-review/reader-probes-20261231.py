"""Run the previous suite and the three new exercises on the same staged production pages."""
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
import json
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

site=import_module('reader-site-20261231')
past=import_module('reader-delivery-20261230-check')
archive=import_module('archived-notices-20261231')
goals=import_module('reader-goals-20261231')
http=past.http
SELF=Path(__file__).resolve()


def requests(work):
    check=import_module('reader-delivery-20261230-http')
    with patch.object(check,'site',site):
        check.verify(work)
        root,mark,stage=site.locate(work,True)
        folder=work/'all-local'
        folder.mkdir(exist_ok=True)
        port=http.PORT+18
        with patch.object(http,'PORT',port),http.serve(folder,stage/'pages'):
            result=check.stream(work,root,mark,stage,port)
        write(work/'served.json',result)
        print('local download tree',result['tree'],flush=True)


def compare_plans(author,reader,table):
    assert set(author)==set(reader)=={'history','release'}
    assert author['release']==reader['release'] and len(reader['release'])==29
    assert len(reader['history'])==20
    notices={v['path'] for v in table['archives']}
    changed={}
    for old,new in zip(author['history'],reader['history'],strict=True):
        path=old['path']
        assert new['path']==path
        if old==new:continue
        assert set(old)=={'path','sha256','bytes'} and set(new)==set(old)|{'previousSha256'}
        assert old['sha256']==new['previousSha256']!=new['sha256'] and new['bytes']>0
        assert path not in changed and path not in notices
        changed[path]=dict(before=old['sha256'],after=new['sha256'],bytes=new['bytes'])
    assert set(changed)=={'labs/121-small-lm-project/small-lm-project-v1.zip',
                          'labs/121-small-lm-project/small-lm-project-v2.zip',
                          'labs/122-capability-project/capability-project-v1.zip',
                          'labs/157-warehouse-route/warehouse-source-v1.zip'}
    return changed


def review_both(work,repo,mark,holder,cli,output,route,port):
    # Four historical packages have a reader-specific revision. Check both identifiers against the same UI.
    path=archive.PLAN
    original=ROOT/path
    book=repo/path
    assert original.read_bytes()==site.git(ROOT,'show',mark['private']+':'+path)
    assert book.read_bytes()==site.git(repo,'show',mark['source']+':'+path)
    assert digest(book)==read(work/'update.json')['table']==site.build.change.receipt['update']['table']
    changes=compare_plans(read(original),read(book),read(repo/archive.CHART))
    for path,item in changes.items():
        p=repo/'docs/public'/path
        assert p.stat().st_size==item['bytes'] and digest(p)==item['after']
        assert p.read_bytes()==site.git(repo,'show',mark['source']+':docs/public/'+path)
    earlier=archive.review
    def updated(folder):
        items,uploads,rows=earlier(folder)
        for change in changes.values():
            old,=[i for i in items if i['sha']==change['before']]
            assert old['kind']=='retired' and old['member'] is None
            old['sha']=change['after']
        return items,uploads,rows
    with patch.object(http,'PORT',port):
        first=archive.exercise(holder,cli,output,route)
        with patch.object(archive,'review',updated):
            second=archive.exercise(holder/'reader',cli,output,route)
    for key in ('rows','saved'):
        assert first[key]==second[key]
    return dict(**first,alternate=second,changes=changes,planDigest=digest(book),readerPlan=read(book))


def exercise(work,cli,action):
    repo,mark,stage=site.locate(work)
    holder=work/('checked-'+action)
    holder.mkdir(exist_ok=True)
    output=stage/'pages'
    port=http.PORT+dict(archive=24,signals=25,prefix=26)[action]
    route='zh-cn/resources/'
    def proof(file):
        rel=file.relative_to(ROOT).as_posix()
        assert file.read_bytes()==site.git(repo,'show',mark['source']+':'+rel)
        return digest(file)
    if action=='archive':
        data=review_both(work,repo,mark,holder,cli,output,route,port)
        assert data['rows']==read(archive.SELF.with_suffix('.json'))['rows']
        for name,h in archive.inputs().items():
            if name==archive.PLAN:
                assert digest(ROOT/name)==h==read(archive.SELF.with_suffix('.json'))['inputs'][name]
            else:assert proof(ROOT/name)==h
        script=archive.JS
    else:
        folder=holder/'output/playwright'
        folder.mkdir(parents=True,exist_ok=True)
        cfg=dict(base=f'http://127.0.0.1:{port}/llm-from-zero/',folder=folder.as_posix())
        if action=='signals':
            script=archive.signal.JS
            evidence=script.with_suffix('.json')
            proof(evidence)
            expected=read(evidence)
            cfg.update(items=expected['items'])
            for row in cfg['items']:
                assert digest(output/row['path'])==row['sha']
                assert digest(output/row['note'])==expected['archives'][row['family']]['note']
            text=script.read_text('utf8')
            assert text.count("base+'notice")==2
            text=text.replace("base+'notice","base+'"+route)
        else:
            assert action=='prefix'
            script=HERE/'rag-prefix-20261230.js'
            text=script.read_text('utf8')
            cfg.update(route='zh-cn/'+site.LESSON)
        assert text.count('__CONFIG__')==1
        src=holder/'probe.js'
        src.write_text(text.replace('__CONFIG__',json.dumps(cfg)),encoding='utf8')
        with patch.object(http,'PORT',port),http.serve(holder,output):
            data=http.cli_run.exercise(str(cli),src)
        assert not data['errors'],data['errors'][:3]
        if action=='signals':
            assert data['visits']==expected['visits'] and len(data['visits'])==22
            assert data['exercises']==expected['exercises'] and len(data['exercises'])==2
            data['downloads']={k:digest(folder/k) for k in expected['downloads']}
            assert data['downloads']==expected['downloads'] and len(data['downloads'])==4
        else:
            rows=data['checks']
            assert len(rows)==4 and {(r['width'],r['font']) for r in rows}=={(w,z) for w in (320,1280) for z in (17,22)}
            for row in rows:
                assert row['returned'] and row['depths']==[1,3] and row['state']['formulas']==44
                assert row['state']['overflow']<=1 and row['prompt']['overflow']<=1
                assert row['prompt']['count']==3 and row['prompt']['visible']
            data['screens']={p.name:digest(p) for p in folder.glob('*.png')}
            assert len(data['screens'])==4
    assert digest(stage/'manifest.json')==mark['manifest']
    write(work/('checked-'+action+'.json'),dict(**mark,script=proof(script),program=digest(SELF),data=data))
    print('confirmed',action,flush=True)


def run(work,cli,commands):
    for command in commands:
        if command=='http':
            requests(work)
        elif command=='goals':
            goals.run(work,cli)
        elif command=='later-sizes':
            check=import_module('reader-delivery-20261230-sizes')
            # Revisit exactly the six pages from the preceding edition.
            with patch.object(check.site,'build',site.build):
                check.sample(work,cli)
        elif command=='rankings':
            # Preserve the three original routes. The retrieval controls have their own probe.
            prior=site.last.ANCHORS
            assert site.ANCHORS=={**prior,site.LESSON:['prefix-or-rerun']} and site.LESSON not in prior
            assert set(prior)-set(site.old.ANCHORS)=={'course/02-computer-python/python-install-environments',
                                                       'course/05-text-language/perplexity',
                                                       'course/09-modern-architectures/scaling-laws'}
            with patch.object(site,'ANCHORS',prior),patch.object(past,'site',site):
                past.run(work,cli,[command])
        elif command in ('signals','prefix','archive'):
            exercise(work,cli,command)
        else:
            with patch.object(past,'site',site):
                past.run(work,cli,[command])


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    work=Path(sys.argv[1]).resolve(strict=True)
    site.build.change.isolation(work/'incoming.git')
    assert len(set(past.before.ACTIONS))==sum(map(len,past.before.GROUPS.values()))==52
    run(work,Path(sys.argv[2]).resolve(strict=True),sys.argv[3:])
