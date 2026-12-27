"""Check the exact reader tree and portable paths in the 200 first-level downloads."""
from collections import Counter, defaultdict
from importlib import import_module
from pathlib import Path
from unicodedata import normalize
from zipfile import ZipFile
import re
import sys

from part17_reader_zip import HERE,read,write,digest

SELF=Path(__file__).resolve()
reader=import_module('reader-arrows-20261227-reader')
project=reader.build


def units(s):
    return len(s.encode('utf-16le'))//2


def audit(rows):
    names={}
    folders=defaultdict(set)
    sizes=Counter()
    long_name=max_component=depth=0
    total=0
    count=0
    longest=''
    for path, (size,oid) in rows:
        parts=path.split('/')
        assert all(x and x not in {'.','..'} for x in parts)
        for part in parts:
            assert not re.search(r'[\\:*?"<>|\x00-\x1f]|[ .]$',part),path
            assert not re.fullmatch(r'(?i)(?:CON|NUL|AUX|PRN|(?:COM|LPT)[1-9¹²³])(?:\..*)?',part),path
            max_component=max(max_component,units(part))
        # Approximation only. This also checks for a file colliding with a parent directory.
        parent=''
        for i,part in enumerate(parts,1):
            folders[parent].add(part)
            parent=(parent+'/'+part).lstrip('/')
            key=normalize('NFC',parent).casefold()
            record=(parent,i<len(parts))
            if key in names:
                assert record[1] and names[key]==record, path
            else:
                names[key]=record
        length=units(path)
        if length>long_name:
            long_name=length
            longest=path
        depth=max(depth,len(parts)-1)
        total+=size
        count+=1
        sizes[parts[0]]+=size
    busiest=max(folders,key=lambda x:len(folders[x]))
    return dict(files=count,folders=len(folders),bytes=total,longest=longest,units=long_name,
                componentUnits=max_component,depth=depth,busiest=busiest,
                children=len(folders[busiest]),over3000=sum(len(v)>3000 for v in folders.values())),sizes


def check(work):
    root,_=project.locate(work)
    metadata=read(work/'projection.json')['projection']
    tip=metadata['source']
    assert project.git(root,'rev-parse','HEAD').decode().strip()==tip
    raw=project.git(root,'ls-tree','-rlz',tip)
    rows={}
    unique={}
    groups=defaultdict(set)
    for entry in raw.decode().rstrip('\0').split('\0'):
        meta,name=entry.split('\t',1)
        mode,kind,oid,length=meta.split()
        assert kind=='blob' and mode in ('100644','100755')
        size=int(length)
        assert unique.setdefault(oid,size)==size
        rows[name]=(size,oid)
        groups[name.split('/')[0]].add(oid)
    repo,sizes=audit(rows.items())
    assert len(rows)==repo['files']==metadata['entries']
    big={p:dict(total=n,distinct=len(groups[p]),distinctBytes=sum(unique[o] for o in groups[p]))
         for p,n in sizes.most_common(6)}
    inventory=project.trial.inventory(root)
    old={h:n for h,(kind,n) in inventory.items() if kind=='blob' and h not in unique}
    assert all(inventory[h]==('blob',n) for h,n in unique.items())
    assert len(inventory)==metadata['objects']
    source=root/'docs/public'
    table=source/'labs/archive-checksums.txt'
    current={}
    for line in table.read_text('utf8').splitlines():
        h,name=line.split('  ',1)
        f=source/name
        assert digest(f)==h and f.stat().st_size==rows['docs/public/'+name][0]
        with ZipFile(f) as z:
            assert not any(x.flag_bits & 1 or (x.external_attr >> 16) & 0o170000==0o120000 for x in z.infolist())
            assert all(not x.is_dir() for x in z.infolist())
            result,_=audit((x.filename,(x.file_size,None)) for x in z.infolist())
        result['zipBytes']=f.stat().st_size
        result['sha256']=h
        current[name]=result
    assert len(current)==200
    order=lambda key:sorted(current,key=lambda n:current[n][key],reverse=True)[:3]
    greatest={k:{name:current[name][k] for name in order(k)}
              for k in ('bytes','zipBytes','children','depth','units','componentUnits')}
    rowsum={field:sum(r[field] for r in current.values()) for field in ('files','bytes','zipBytes')}
    worst=order('units')[0]
    over={k:r['children'] for k,r in current.items() if r['children']>3000}
    plan=read(root/'scripts/pages-downloads.json')
    retained=[x['path'] for x in plan['history']]
    assert len(retained)==len(set(retained)) and not current.keys() & set(retained)
    sizes_file=read(root/'docs/.vitepress/zip-sizes.json')
    for path,v in current.items():
        assert sizes_file[v['sha256']]==dict(download=v['zipBytes'],unpacked=v['bytes'],files=v['files'])
    report=dict(source=tip,private=metadata['private'],program=digest(SELF),checksumList=digest(table),
                repo=repo,largestGroups=big,unique=len(unique),uniqueBytes=sum(unique.values()),
                earlier=len(old),earlierBytes=sum(old.values()),largestBlob=max(max(unique.values()),max(old.values())),
                totalOverMB=sum(n>10**6 for n in [*unique.values(),*old.values()]),
                current=len(current),historical=len(retained),downloads=rowsum,widest=over,top=greatest,
                deepestPath=current[worst]['longest'],omittedFromCheckout=read(work/'selection.json')['skipped'],
                unsafe=0,sourceOnly=True,uploaded=False)
    write(work/'sizes.json',report)
    print(repo,rowsum,report['largestBlob'],greatest['units'],flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    project.repo.last.shell()
    check(Path(sys.argv[1]).resolve(strict=True))
