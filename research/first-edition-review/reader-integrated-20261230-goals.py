"""Reconcile the 906 original review rows with the actual later reader inputs."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
import json
import subprocess
import sys

from part17_reader_zip import HERE,ROOT,digest,read,write

probes=import_module('reader-integrated-20261230-browser')
site=probes.site
change=site.build.change
git=site.git
SELF=Path(__file__).resolve()
PREVIOUS=HERE/'course-goals-20261230.json'
REVIEW='research/first-edition-review/'
SLUG='course/12-training-systems/training-profiling'


def sha(raw):
    return sha256(raw).hexdigest()


def connect(repo,mark):
    old=read(PREVIOUS)
    assert digest(PREVIOUS.with_suffix('.mjs'))==old['driver']
    subprocess.run(['node',str(PREVIOUS.with_suffix('.mjs'))],cwd=ROOT,check=True,
                   stdout=subprocess.PIPE,timeout=180)
    original=git(ROOT,'show',old['pin']+':'+site.earlier.CATALOG)
    assert sha(original)==old['catalog']
    catalog=read(repo/site.earlier.CATALOG)
    assert site.catalog_diff(json.loads(original),catalog)==[409,1204]
    records=old['records']
    paths=[]
    for row in records:
        paths.extend([REVIEW+row['note'],REVIEW+row['note'].removesuffix('.md')+'-site.json'])
    assert len(paths)==len(set(paths))==220
    entries=git(repo,'ls-tree','-rz',mark['source'],'--',REVIEW).decode().strip(chr(0)).split(chr(0))
    ids={s.split(chr(9),1)[1]:s.split()[2] for s in entries}
    lookup={ids[p]:p for p in paths}
    assert len(lookup)==220
    notes={}
    for oid,kind,raw in change.m.scan.stream(repo.parent/'incoming.git',sorted(lookup)):
        assert kind=='blob'
        notes[lookup[oid]]=sha(raw)
    for row in records:
        assert notes[REVIEW+row['note']]==row['noteHash']
        assert notes[REVIEW+row['note'].removesuffix('.md')+'-site.json']==row['siteHash']
    def changed(oldtip,now):
        return set(git(ROOT,'diff','--name-only',oldtip,now,'--','docs/zh-cn').decode().splitlines())
    delta=changed(old['pin'],change.PIN)
    assert delta=={'docs/zh-cn/'+path+'.md' for path in [probes.LESSON,SLUG,'labs/failure-evidence','papers/ultrascale-pipeline']}
    pages={}
    for row in catalog:
        key='docs/zh-cn/'+row['slug']+'.md'
        raw=(repo/key).read_bytes()
        assert raw==(ROOT/key).read_bytes()
        if key not in delta:continue
        previous=git(ROOT,'show',old['pin']+':'+key)
        assert git(repo,'show',mark['source']+':'+key)==raw and raw!=previous
        pages[key]=dict(earlier=sha(previous),reader=sha(raw),goals=len(row.get('goals',[])) if row['kind']=='course' else 0)
    courses=[r for r in catalog if r['kind']=='course']
    updated=sum(row['goals'] for row in pages.values())
    count=sum(len(r['goals']) for r in courses)
    assert len(courses)==180 and count==906 and updated==9
    return dict(previous=old['pin'],table=digest(PREVIOUS),ledgers=len(records),evidence=len(notes),
                courses=len(courses),goals=count,changedGoals=updated,changed=pages)


def rates(work,cli,repo,mark,stage):
    name='part12d-goals-20261229'
    tip=mark['source']
    def load(ext):
        key=REVIEW+name+ext
        data=git(repo,'show',tip+':'+key)
        assert data==git(ROOT,'show',change.PIN+':'+key)
        return data
    raw=load('-site.js')
    lab=json.loads(load('-labs.json'))
    previous=json.loads(load('-site.json'))
    item=lab['archive']
    rel=item['path'].removeprefix('docs/public/')
    assert digest(stage/'pages'/rel)==item['sha256']
    folder=work/'output/playwright/profile-rates'
    folder.mkdir(parents=True,exist_ok=True)
    port=probes.http.PORT+14
    params=dict(slugs={1204:'zh-cn/'+SLUG},folder=folder.as_posix(),base=f'http://127.0.0.1:{port}/llm-from-zero/',
                cases=dict(variants=lab['cases'],scores=lab['scores'],packages={rel:item}))
    js=folder/'run.js'
    js.write_text(raw.decode().replace('__CONFIG__',json.dumps(params,ensure_ascii=False)),encoding='utf8')
    with patch.object(probes.http,'PORT',port),probes.http.serve(folder,stage/'pages'):
        result=probes.http.cli_run.exercise(str(cli),js)
    assert not result['errors'] and result['links']==previous['links'] and result['states']==previous['states']
    assert result['visits']==previous['visits'] and len(result['states'])==108
    assert len(result['visits'])==4 and {(w,n,k,d) for w,n,k,d in result['visits']}=={
        (w,n,1204,0) for w in (320,1280) for n in (17,22)}
    assert result['links']==[[w,1204,rel,item['bytes'],item['sha256']] for w in (320,1280)]
    return dict(script=sha(raw),states=len(result['states']),visits=result['visits'],links=result['links'],
                digest=sha(json.dumps(result,ensure_ascii=False,sort_keys=True).encode()),
                screens={p.name:digest(p) for p in folder.glob('*.png')})


def cause(repo,mark,stage):
    records=json.loads(git(repo,'show',mark['source']+':'+change.base.tail.TABLE))['records']
    files={k:r for r in records for k in r['paths']}
    output={}
    for slug,path in [
        (SLUG,'labs/67-training-profiling/results/reference-v1/report.json'),
        ('labs/failure-evidence','research/reading/ppo-course-saved-verification-path-failure.md')]:
        bound=files[path]
        actual=git(repo,'show',mark['source']+':'+path)
        assert sha(actual)==bound['reader']!=bound['author']
        assert sha(git(ROOT,'show',mark['private']+':'+path))==bound['author']
        html=(stage/'pages/zh-cn'/(slug+'.html')).read_text('utf8')
        main=html[html.index('<main '):html.index('</main>')]
        assert all(bound[k][:12] in main for k in ('author','reader'))
        if slug==SLUG:
            assert set(json.loads(actual)['shapes'])=={'T4','T8'}
        else:
            assert 'ValueError' in actual.decode() and 'DocJlm/llm-from-zero/blob/main/README.md' in main
        output[slug]=dict(path=path,author=bound['author'],reader=bound['reader'])
    return output


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    view,_=change.base.reopen(sys.argv[1])
    work=view.parent
    repo,mark,stage=site.locate(work)
    audit=connect(repo,mark)
    print('matched',audit['ledgers'],audit['changedGoals'],flush=True)
    shown=cause(repo,mark,stage)
    profile=rates(work,Path(sys.argv[2]).resolve(strict=True),repo,mark,stage)
    write(work/'current-goals.json',dict(**mark,program=digest(SELF),review=audit,profile=profile,identities=shown))
    print('profiler states',profile['states'],flush=True)
