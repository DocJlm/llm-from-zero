"""Inspect the full author delta after the eight-part rehearsal, before creating another reader."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import re
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
PIN='06e0567c9f11cd960b5931a321af903e2080cb96'
BASE='3aedd9a12c63faab06067e09e40bfebf0b02127e'
START='91f04c4394a29fe118e32348afdb34b15511e0a6'
previous=import_module('reader-eight-20261229-resume')
git=previous.git


def sha(b):
    return sha256(b).hexdigest()


def source(path):
    return git(ROOT,'show',PIN+':'+path)


def scan(root):
    changes=previous.h.his.transitions(git(ROOT,*previous.h.his.RAW[:-1],BASE+'..'+PIN))
    assert len(changes)==22 and changes[-1][0]==PIN
    assert sum(len(rows) for _,rows in changes)==179
    blocked,_=previous.h.verify.verify()
    files,stats=previous.trial.delta(root,changes,{},blocked)
    assert not read(root/'delta-fields.json') and not stats['field_files']
    assert len(blocked)==34 and len(files)==stats['objects']==179 and stats['members']==0
    paths=set()
    masked=set()
    for _,rows in changes:
        for name,_,_,mode,oid in rows:
            assert mode=='100644' and name.startswith(('docs/','research/','tests/','HANDOFF.md'))
            assert not name.startswith('docs/public/') and not name.endswith('.zip')
            paths.add(name)
            if previous.trial.identify('blob',files[oid].read_bytes())!=oid:
                assert name=='HANDOFF.md'
                masked.add(oid)
    assert len(masked)==stats['new_handoffs']==11
    assert len(paths)==159 and previous.p.MANIFEST not in paths
    return paths,dict(commits=len(changes),distinctPaths=len(paths),excluded=len(blocked),counts=stats,
                      fields=[],changedReaders=sorted(n for n in paths if n.startswith('docs/')))


def packages():
    chart='docs/public/labs/archive-checksums.txt'
    sizes='docs/.vitepress/zip-sizes.json'
    listing={line.split()[1]:line.split()[0] for line in source(chart).decode().splitlines() if line}
    stats=json.loads(source(sizes))
    assert len(listing)==len(stats)==201
    for path in [chart,sizes]:
        assert source(path)==git(ROOT,'show',BASE+':'+path)
    result={}
    for name in ('architecture-experiments','finetuning-experiments','shift-reload'):
        key=f'labs/{name}/{name}.zip'
        p='docs/public/'+key
        assert git(ROOT,'rev-parse',BASE+':'+p)==git(ROOT,'rev-parse',PIN+':'+p)
        raw=source(p)
        h=sha(raw)
        assert listing[key]==h
        with ZipFile(BytesIO(raw)) as z:
            assert z.testzip() is None
            assert len(set(z.namelist()))==len(z.namelist())
            rows=[f for f in z.infolist() if not f.is_dir()]
            actual=dict(download=len(raw),unpacked=sum(f.file_size for f in rows),files=len(rows))
            assert stats[h]==actual,(key,stats[h],actual)
            assert all(f.filename.startswith(name+'/') and '..' not in Path(f.filename).parts for f in rows)
        result[key]=dict(sha256=h,**actual)
    return result


def lessons(paths,downloads):
    catalog=json.loads(source('docs/.vitepress/theme/data/catalog.json'))
    courses={c['order']:c for c in catalog if c['kind']=='course' and 900<c['order']<1100}
    assert len(courses)==21 and sum(len(c['goals']) for c in courses.values())==89
    pages={i:'docs/zh-cn/'+row['slug']+'.md' for i,row in courses.items()}
    assert {n for n in paths if n.startswith('docs/zh-cn/')}==set(pages.values())
    components={n for n in paths if n.endswith('.vue')}
    assert len(components)==10
    # Read versioned files in a single batch. Check each preview against the tree at PIN.
    records={}
    for part in ['09','10']:
        for sub in 'abcde':
            prefix='research/first-edition-review/part'+part+sub+'-goals-20261229'
            records[prefix]=json.loads(source(prefix+'-site.json'))
    sources=set(pages.values())|components|{p for data in records.values() for p in data['inputs']}
    tree=previous.p.step.files(ROOT,PIN)
    listing=git(ROOT,'ls-tree','-rz',PIN,'--',*sorted(sources))
    ids={name.decode():info.split()[2].decode() for info,name in
         (row.split(b'\t',1) for row in listing.split(b'\0') if row)}
    assert set(ids)==sources and all(n in tree for n in sources)
    files={k:b for k,kind,b in previous.trial.raw_items(ROOT,sorted(set(ids.values()))) if kind=='blob'}
    assert len(files)==len(set(ids.values()))
    linked=Counter()
    imported=set()
    totals=Counter()
    groups=[]
    for p,s in records.items():
        assert s['fixtureOnly'] and s['released'] and not s['uploaded'] and not s['errors']
        for name,h in s['inputs'].items():
            assert sha(files[ids[name]])==h,name
        orders=sorted(set(i for _,_,i,_ in s['visits']))
        assert orders and {pages[i] for i in orders}<=set(s['inputs'])
        assert sorted(s['visits'])==sorted([w,px,i,0] for w in (320,1280) for px in (17,22) for i in orders)
        expected=[]
        for i in orders:
            text=files[ids[pages[i]]].decode()
            for path in components:
                if Path(path).name in text:
                    assert path in s['inputs']
                    imported.add(path)
            for key in re.findall(r'\]\(/(labs/[^)]+\.zip)\)',text):
                assert key in downloads
                for w in (320,1280):
                    expected.append([w,i,key,downloads[key]['download'],downloads[key]['sha256']])
                    linked[key]+=1
        assert sorted(expected)==sorted(s['links'])
        assert all(i in orders and w in (320,1280) and px in (17,22) for w,px,i,*_ in s['states'])
        totals.update(visits=len(s['visits']),states=len(s['states']),downloads=len(s['links']))
        groups.append(dict(orders=orders,states=len(s['states']),receipt=p+'-site.json'))
    assert components==imported
    assert sorted(i for g in groups for i in g['orders'])==sorted(courses)
    assert dict(totals)==dict(visits=84,states=2160,downloads=48)
    assert sorted(linked.values())==[6,20,22]
    return dict(courses=len(courses),goals=89,groups=groups,components=sorted(imported),sources=len(ids),
                perArchive=dict(linked),totals=dict(totals))


def main():
    old=read(HERE/'reader-eight-20261229.json')
    assert old['released'] and not old['uploaded'] and old['replay']['program']==digest(previous.SELF)
    assert previous.link.PIN==old['replay']['author']==BASE and old['replay']['reader']==START
    with TemporaryDirectory(prefix='reader-inputs10-') as tmp:
        paths,delta=scan(Path(tmp))
    assert not Path(tmp).exists()
    print(delta['counts'],flush=True)
    packages_checked=packages()
    print(packages_checked,flush=True)
    summary=lessons(paths,packages_checked)
    result=dict(base=BASE,reader=START,author=PIN,driver=digest(SELF),delta=delta,
                packages=packages_checked,lessons=summary,released=True,uploaded=False,readerBuilt=False)
    dest=SELF.with_suffix('.json')
    if '--record' in sys.argv:
        assert not dest.exists()
        write(dest,result)
    assert result==read(dest)
    print(summary['totals'],summary['sources'],'input scan only')


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    main()
