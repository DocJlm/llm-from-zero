"""Recheck active reader downloads and Windows profile fields in common nested containers."""
from collections import Counter
from importlib import import_module
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, is_zipfile
import json
import sys
import tarfile
from part11_proof import HERE,ROOT,digest,read,sha

scan=import_module('windows-paths-20261229')
SELF=Path(__file__).resolve()
FIXED=HERE/'reader-packages-20261229.json'
CHART='e9365b06ce60aff850d2154b3aaa0d2a9e1d5802f9f8479f776e53c6ff322a74'


def inspect(root):
    public=root/'docs/public'
    chart=public/'labs/archive-checksums.txt'
    assert digest(chart)==CHART
    fixed=read(FIXED)
    assert fixed['inventory']==digest(scan.SELF.with_suffix('.json'))
    sizes=read(root/'docs/.vitepress/zip-sizes.json')
    plan=read(root/'scripts/pages-downloads.json')
    current={path:key for key,path in (line.split('  ',1) for line in chart.read_text('utf8').splitlines())}
    assert len(current)==len(sizes)==201 and set(sizes)==set(current.values())
    assert len(plan['release'])==29 and len(plan['history'])==20
    for r in plan['release']:
        assert current[r['path']]==r['sha256'] and sizes[r['sha256']]['download']==r['bytes']
    assert not {r['path'] for r in plan['history']} & current.keys()
    counts=Counter()
    hits=Counter()
    def walk(label,data,package,level):
        assert level<=10
        counts['members']+=1
        lower=label.lower()
        if data.startswith(b'PK\x03\x04') and is_zipfile(BytesIO(data)):
            counts['zipContainers']+=1
            with ZipFile(BytesIO(data)) as inner:
                assert len(set(inner.namelist()))==len(inner.infolist())
                for part in inner.infolist():
                    if not part.is_dir():walk(part.filename,inner.read(part),package,level+1)
        elif lower.endswith(('.tar.gz','.tgz','.tar')):
            with tarfile.open(fileobj=BytesIO(data),mode='r:*') as archive:
                counts['tarContainers']+=1
                for item in archive:
                    if item.isfile():walk(item.name,archive.extractfile(item).read(),package,level+1)
        else:
            matches=scan.RX.findall(data)
            masked=sum(bool(scan.MASK.fullmatch(x)) for x in matches)
            counts['masked']+=masked
            if masked!=len(matches):
                hits[package]+=len(matches)-masked
    for path,key in current.items():
        f=public/path
        assert f.resolve().is_relative_to(public/'labs') and f.suffix=='.zip'
        raw=f.read_bytes()
        assert sha(raw)==key
        if path in fixed['archives']:assert key==fixed['archives'][path]['after']
        with ZipFile(BytesIO(raw)) as archive:
            assert len(set(archive.namelist()))==len(archive.infolist())
            entries=[row for row in archive.infolist() if not row.is_dir()]
            assert sizes[key]==dict(download=len(raw),files=len(entries),unpacked=sum(x.file_size for x in entries))
            for member in entries:
                walk(member.filename,archive.read(member),path,0)
    print('active profiles',len(current),counts,dict(hits),flush=True)
    assert not hits
    return dict(script=digest(SELF),inventory=digest(scan.SELF.with_suffix('.json')),reader=digest(FIXED),
                checksums=CHART,packages=len(current),releaseBytes=sum(r['bytes'] for r in plan['release']),
                attachments=len(plan['release']),counts=counts,unmasked=0,uploaded=False)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    root=Path(sys.argv[1]).resolve(strict=True)
    result=inspect(root)
    target=SELF.with_suffix('.json')
    if target.exists():
        assert result==read(target)
    elif sys.argv[2:]==['--record']:
        with target.open('x',encoding='utf8',newline='\n') as f:
            json.dump(result,f,indent=2,ensure_ascii=False)
            f.write('\n')
