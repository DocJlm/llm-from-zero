"""Add a separate notice to two outer downloads. Recheck every previous installer and exercise."""
from importlib import import_module
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import json, sys

provenance=import_module('browser-notices-20261230')
ROOT,BASE,read_at,digest=provenance.ROOT,provenance.BASE,provenance.read_at,provenance.digest
APP='docs/.vitepress/application-versions.json'
SUMS='docs/public/labs/archive-checksums.txt'
SIDE='docs/public/labs/114-evidence/SHA256SUMS.txt'
PUBLIC='docs/public/'
STUDY,EVIDENCE=provenance.STUDY_ZIP,provenance.EVIDENCE_ZIP
PATHS={STUDY:'assistant-workbook/dist/browser-MIT.txt',EVIDENCE:'browser-MIT.txt'}
INDEX='SHA256SUMS.json'

def encode(value):
    return (json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()

def unpack(blob):
    with ZipFile(BytesIO(blob)) as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.infolist())
        assert all(not f.is_dir() for f in z.infolist())
        return {n:z.read(n) for n in z.namelist()}

def verify_table(data):
    rows=json.loads(data[INDEX])['files']
    assert len(rows)==len(data)-1 and {row['file'] for row in rows}==data.keys()-{INDEX}
    for row in rows:
        value=data[row['file']]
        assert row==dict(file=row['file'],bytes=len(value),sha256=digest(value))

def compare(path,old,now):
    key=PATHS[path]
    assert key not in old and now.keys()==old.keys()|{key}
    assert digest(now[key])==provenance.check_notice()
    exceptions=set()
    if path==EVIDENCE:
        verify_table(old)
        verify_table(now)
        table=json.loads(now[INDEX])
        table['files']=[r for r in table['files'] if r['file']!=key]
        assert encode(table)==old[INDEX]
        exceptions.add(INDEX)
    assert all(old[n]==now[n] for n in old.keys()-exceptions)
    return len(old)-len(exceptions)

def build(path,blob):
    items=unpack(blob)
    key=PATHS[path]
    assert key not in items
    if path==EVIDENCE:
        verify_table(items)
        table=json.loads(items[INDEX])
        table['files'].append(dict(file=key,bytes=provenance.NOTICE.stat().st_size,
                                   sha256=provenance.check_notice()))
        items[INDEX]=encode(table)
    items[key]=provenance.NOTICE.read_bytes()
    buf=BytesIO()
    with ZipFile(buf,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
        for name,content in sorted(items.items()):
            entry=ZipInfo(name,(2026,12,30,0,0,0))
            entry.create_system=3
            entry.external_attr=0o100644<<16
            z.writestr(entry,content,compress_type=ZIP_DEFLATED,compresslevel=9)
    return buf.getvalue()

def current(name):
    p=ROOT/name
    if p.exists():
        assert p.resolve(strict=True)==p and p.is_file() and p.stat().st_nlink==1
        return p.read_bytes()
    assert provenance.git('ls-files','-t','--',name).decode().strip()=='S '+name
    return provenance.git('show',':'+name)

def main(write=False):
    names=[APP,SUMS,SIDE,*(PUBLIC+p for p in PATHS)]
    original={n:read_at(BASE,n) for n in names}
    if write:
        assert all((ROOT/n).is_file() and current(n)==original[n] for n in names)
    provenance.check_notice()
    expected=original.copy()
    application=json.loads(original[APP])
    first,older=application
    assert older['path']==STUDY
    revisions=[first]
    for path,key in PATHS.items():
        name=PUBLIC+path
        blob=original[name]
        revised=build(path,blob) if write else current(name)
        kept=compare(path,unpack(blob),unpack(revised))
        row=dict(path=path,previous=digest(blob),current=digest(revised),bytes=len(revised),
                 previousBytes=len(blob),browserMember=key)
        if path==STUDY:
            assert row['previous']==older['current'] and row['previousBytes']==older['bytes']
            row['retired']=[older['previous']]
        revisions.append(row)
        for dest,target in [(SUMS,path)]+([(SIDE,Path(path).name)] if path==EVIDENCE else []):
            before=(row['previous']+'  '+target+'\n').encode()
            after=(row['current']+'  '+target+'\n').encode()
            assert expected[dest].count(before)==1
            expected[dest]=expected[dest].replace(before,after)
        expected[name]=revised
        print(path,kept,'unchanged',row['bytes'],row['current'])
    expected[APP]=encode(revisions)
    if write:
        for name,value in expected.items():
            assert current(name)==original[name]
            (ROOT/name).write_bytes(value)
    assert all(current(n)==value for n,value in expected.items())

if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    assert sys.argv[1:] in ([],['--write'])
    main(bool(sys.argv[1:]))
