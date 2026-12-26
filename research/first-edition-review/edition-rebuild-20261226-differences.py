"""Compare reader inputs while the temporary candidate's Git object database is available."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from part17_reader_zip import ROOT,read,write,digest

SELF=Path(__file__).resolve()
build=import_module('edition-rebuild-20261226')


def pairs(work,root):
    projection=read(work/'projection.json')
    assert projection['private']==build.PIN
    assert root.parent==work.parent and root.name.startswith('unpack-') and not build.git(root,'remote')
    tip=projection['source']
    assert build.git(root,'rev-parse','HEAD').decode().strip()==tip
    trees=[build.step.files(r,k) for r,k in ((ROOT,build.PIN),(root,tip))]
    old,new=trees
    omitted=old.keys()-new.keys()
    assert len(omitted)==8
    assert all(p.startswith('labs/114-multimodal-evidence/') and p.endswith('.wav') for p in omitted)
    assert len({old[p][1] for p in omitted})==2
    changed={p for p in new if old[p]!=new[p]}
    assert all(old[p][0]==new[p][0] for p in changed)
    visibility=read(work/'visibility.json')
    assert build.trial.summary(changed)==visibility['changedDigest']
    assert build.trial.summary(omitted)==visibility['omittedDigest']
    kinds=Counter(p.split('/')[0] for p in changed)
    assert dict(kinds)==dict(labs=800,research=511,docs=10,output=10,**{'HANDOFF.md':1},scripts=1)
    inputs={p for p in changed if p.startswith(('docs/','scripts/'))}
    checked=set()
    links=[]
    def blob(index,name):
        return build.git((ROOT,root)[index],'cat-file','blob',trees[index][name][1])
    def twins(name):
        checked.add(name)
        return [json.loads(blob(i,name)) for i in (0,1)]
    def confirm(source,rows,path):
        assert path in changed
        for i,row in enumerate(rows):
            data=blob(i,path)
            assert row['sha256']==sha256(data).hexdigest()
            if 'bytes' in row:
                assert len(data)==row['bytes']
        assert rows[0]['sha256']!=rows[1]['sha256']
        links.append([source,path])
    plan='scripts/pages-downloads.json'
    a,b=twins(plan)
    assert a.keys()==b.keys()=={'release','history'} and a['release']==b['release']
    chart='docs/public/labs/archive-checksums.txt'
    assert old[chart]==new[chart]
    current={s.split('  ',1)[1] for s in blob(1,chart).decode().splitlines()}
    packs={}
    for one,two in zip(a['history'],b['history'],strict=True):
        if one==two:
            continue
        assert one['path']==two['path'] and two['path'] not in current
        assert two['previousSha256']==one['sha256']
        path='docs/public/'+two['path']
        checked.add(path)
        confirm(plan,(one,two),path)
        members=[]
        for i in (0,1):
            with ZipFile(BytesIO(blob(i,path))) as z:
                records={p.filename:sha256(z.read(p)).hexdigest() for p in z.infolist()}
                assert len(records)==len(z.infolist())
                members.append(records)
        assert members[0].keys()==members[1].keys()
        edits={k for k,v in members[0].items() if members[1][k]!=v}
        assert edits
        packs[path]=dict(members=len(members[0]),changed=len(edits),editNames=build.trial.summary(edits))
    assert len(packs)==4 and len(current)==200
    for lab in ['121-small-lm-project','122-capability-project']:
        prefix='docs/public/labs/'+lab+'/'
        name=prefix+'SHA256SUMS.txt'
        checked.add(name)
        for x,y in zip(*(blob(i,name).decode().splitlines() for i in (0,1)),strict=True):
            if x!=y:
                assert x[64:]==y[64:] and prefix+x[66:] in packs
                confirm(name,[dict(sha256=v[:64]) for v in (x,y)],prefix+x[66:])
    for name,field in [
        ('docs/.vitepress/theme/data/flow-examples.json','sources'),
        ('docs/.vitepress/theme/data/visual-sequence-examples.json','report'),
        ('docs/public/labs/157-warehouse-route/download-manifest.json','assets'),
        ('docs/public/labs/157-warehouse-route/source-manifest.json','files')]:
        left,right=twins(name)
        def entries(obj):
            v=obj[field]
            return v if isinstance(v,list) else [v]
        for l,r in zip(entries(left),entries(right),strict=True):
            if l==r:
                continue
            assert l.keys()==r.keys()
            assert {k for k in l if l[k]!=r[k]}<={'sha256','bytes'}
            confirm(name,(l,r),l['path'])
            l.update(r)
        assert left==right
    assert checked==inputs and len(links)==12
    result=dict(source=tip,private=build.PIN,program=digest(SELF),classifications=dict(kinds),
                paths=sorted(inputs),omitted=len(omitted),omittedObjects=2,archives=packs,current=len(current),
                releaseEqual=True,checksumChartEqual=True,checkedReferences=sorted(links))
    write(work/'differences.json',result)
    print(kinds,packs,len(links),flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    build.repo.last.shell()
    pairs(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))
