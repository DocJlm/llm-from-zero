"""Link all numbered reader routes to actual files. Check source identity without running package code."""
from collections import Counter,defaultdict
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path,PurePosixPath
from zipfile import ZipFile
import json
import re
import sys

from part17_reader_zip import digest,read,write
project=import_module('application-edition-20261227-project')
lab=import_module('lab-directory-20261226')
SELF=Path(__file__).resolve()
git=project.git


def sha(data):
    return sha256(data).hexdigest()


def blob(raw):
    return project.trial.identify('blob',raw)


def changed(repo,tip,name,raw):
    """Accept only the four original revisions or the three known packaging substitutions."""
    leaf=name.split('!')[-1]
    path=leaf.removeprefix('first-stage-reconstruction/')
    previous={'labs/130-glmv-curriculum-sampling/run.py',
              'labs/131-glm5-async-credit/run.py',
              'labs/132-bebop-rejection/run.py',
              'research/first-edition-review/part16-first-check.py'}
    if path in previous:
        versions=git(repo,'log','--format=%H',tip,'--',path).decode().splitlines()
        assert len(versions)==2
        old=versions[-1]
        assert not git(repo,'merge-base','--is-ancestor',old,tip)
        assert git(repo,'show',old+':'+path)==raw!=git(repo,'show',tip+':'+path)
        return dict(kind='earlier',path=path,at=old,bytes=len(raw))
    edits={
        'label-channel-pruning/check-autograd.py':('research/nemotron-minitron-v1/check-autograd.py',
                             b"LAB = HERE.parents[1]/'labs/178-label-channel-pruning'",b'LAB = HERE'),
        'strip-block-search/check-matrices.py':('research/nemotron-h-v1/check-matrices.py',
                             b"ROOT/'labs/179-strip-block-search/strips.json'",b"HERE/'strips.json'"),
        'llm_evidence_assistant/__init__.py':('labs/114-multimodal-evidence/distribution-v1/src/llm_evidence_assistant/__init__.py',
                                              b"__version__ = '0.1.0.dev1'",b"__version__ = '0.1.0.dev2'")}
    origin,before,after=edits[leaf]
    source=git(repo,'show',tip+':'+origin)
    assert source.count(before)==1 and source.replace(before,after)==raw and source!=raw
    return dict(kind='substitution',path=origin,before=before.decode(),after=after.decode(),bytes=len(raw))


def gather(z,prefix=''):
    names=z.namelist()
    assert len(names)==len(set(names))
    for name in names:
        if name.endswith('.py'):
            yield prefix+name,z.read(name)
        elif name.endswith('.whl'):
            with ZipFile(BytesIO(z.read(name))) as wheel:
                yield from gather(wheel,prefix+name+'!')


def compare(work):
    repo,_=project.locate(work)
    tip=read(work/'tail.json')['source']
    assert git(repo,'rev-parse','HEAD').decode().strip()==tip
    tree=project.step.files(repo,tip)
    py=defaultdict(list)
    folders=defaultdict(set)
    for k,(_,oid) in tree.items():
        if k.endswith('.py'):py[oid].append(k)
        match=re.match(r'labs/(\d+)-',k)
        if match:folders[int(match[1])].add(k.split('/')[1])
    assert set(folders)==set(range(1,205)) and all(len(v)==1 for v in folders.values())
    site,=work.glob('pages-*')
    central,links=lab.archives(site)
    digests={}
    exact=defaultdict(list)
    changes=[]
    counts=Counter()
    no_code=[]
    rows=[]
    for url,(archive,h) in sorted(links.items()):
        digests[url]=h
        with ZipFile(archive) as z:
            files=list(gather(z))
            if not files:no_code.append((archive.name,len(z.namelist())))
            for name,data in files:
                oid=blob(data)
                where=dict(archive=h,member=name,sha256=sha(data))
                if oid in py:
                    exact[oid].append((url,name,data))
                    counts['current']+=1
                else:
                    action=changed(repo,tip,name,data)
                    counts[action['kind']]+=1
                    changes.append(dict(**where,**action))
                rows.append(where)
    assert no_code==[('inference-cpu-record.zip',274)],no_code
    assert counts==dict(current=2090,earlier=4,substitution=3)
    bundle='assistant-workbook/labs/95-trust-boundaries/'
    added={p:sha(git(repo,'show',tip+':labs/95-trust-boundaries/'+p))
           for p in ('backend.py','controller.py','run.py')}
    assert {q['member'][len(bundle):]:q['sha256'] for q in rows
            if q['member'].startswith(bundle) and q['member'][len(bundle):] in added}==added
    choices=defaultdict(list)
    ordered=sorted(exact)
    for i in range(0,len(ordered),96):
        for oid,kind,data in project.trial.raw_items(repo,ordered[i:i+96]):
            assert kind=='blob'
            locations=py[oid]
            labs={int(path.split('/')[1].split('-')[0]) for path in locations if re.match(r'labs/\d+-',path)}
            for url,key,item in exact[oid]:
                assert data==item
                member=PurePosixPath(key.split('!')[-1])
                if len(labs)!=1 or member.name in {'__init__.py','__main__.py'}:continue
                n=next(iter(labs))
                for path in locations:
                    if path.startswith('labs/'+next(iter(folders[n]))+'/') and PurePosixPath(path).name==member.name:
                        choices[n].append((url,path,key,sha(data)))
    base=site/'pages'
    directory=lab.qa.page_check.main_body(base/'zh-cn/labs/index.html').decode()
    anchors=re.findall(r'<a\b[^>]*?data-lab="\d+"[^>]*>',directory)
    found={int(re.search(r'data-lab="(\d+)"',a)[1]):lab.urls(a)[0] for a in anchors}
    expected=lab.expected()
    assert len(anchors)==len(found)==204
    assert found=={r['lab']:lab.base+r['link'] for r in expected}
    matches=[]
    manual=[]
    for r in sorted(expected,key=lambda x:x['lab']):
        n=r['lab']
        path=r['link'].split('#')[0].lstrip('/')+'.html'
        body=lab.qa.page_check.main_body(base/path).decode()
        if r['fragment']:
            assert len(re.findall(r'<h[2-4]\b[^>]*?\bid="'+re.escape(r['fragment'])+'"(?: |>)',body))==1
        outgoing=set(lab.urls(body)) & links.keys()
        assert outgoing,n
        valid=sorted(set((digests[u],p,k,h) for u,p,k,h in choices[n] if u in outgoing))
        if n==82:
            prefix='labs/82-task-evaluation/'
            members={k for k in tree if k.startswith(prefix)}
            assert len(members)==8 and not any(f.endswith('.py') for f in members)
            url,=outgoing
            with ZipFile(links[url][0]) as z:
                for k in sorted(members):
                    dest,=[name for name in z.namelist() if name.endswith('/'+k)]
                    content=z.read(dest)
                    assert content==git(repo,'show',tip+':'+k)
                    manual.append([k,sha(content)])
            matches.append([82,path,digests[url],len(manual)])
        else:
            assert valid,(n,path)
            matches.append([n,path,len(valid),*min(valid,key=lambda k:(len(k[1]),k[1],k[0],k[2]))])
    assert len(matches)==204
    def canon(items):
        return sha(json.dumps(items,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
    result=dict(source=tip,manifest=digest(site/'manifest.json'),program=digest(SELF),counts=dict(counts),
                assignments=len(rows),unique=len(exact),differences=changes,recordOnly=no_code,
                archiveCount=len(central),entriesDigest=canon(rows),routesDigest=canon(matches),
                withSource=len(matches)-1,manual=manual,samples=[m for m in matches if m[0] in (1,59,64,82,91,92,95,96,114,130,178,204)])
    write(work/'lab-links.json',result)
    print(len(matches),len(rows),counts,no_code,flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    compare(Path(sys.argv[1]).resolve(strict=True))
