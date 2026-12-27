"""Join current download identities to standalone PNGs. A match identifies bytes, not legal rights."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json
import sys

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
WEB=ROOT/'docs/public'


def sha(raw):
    return sha256(raw).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def run():
    table=WEB/'labs/archive-checksums.txt'
    notices=(WEB/'notices/experiment-packages.txt').read_text('utf8')
    indexed=read(ROOT/'docs/.vitepress/media-packs.json')
    assert indexed['checksums']==sha(table.read_bytes())
    other=read(SELF.parent/'png-replay-20261227.json')
    book=(ROOT/'LICENSE.md').read_bytes()
    byhash=defaultdict(list)
    png={}
    public={}
    for f in sorted(WEB.rglob('*.png')):
        path=f.relative_to(WEB).as_posix()
        section=path.split('/')[1]
        raw=f.read_bytes()
        key=sha(raw)
        if path in other['targets']:
            assert other['targets'][path]==key
            continue
        if section in ('cifar-chains','conditional-ddim','154-star-surface','155-doorway-world'):
            continue
        if section.split('-')[0] in {'133','141','142','143','150','151','152','153'}:
            number=int(section.split('-')[0])
            note='source-notes-v1.txt' if number==133 else 'SOURCES-v1.txt' if number<150 else 'SOURCES.md.txt'
            source=WEB/'labs'/section/note
            assert source.is_file()
            public[section]=source
        png[path]=key
        byhash[key].append(path)
    assert len(png)==296 and len(public)==8
    expected={h:set(items)&byhash.keys() for h,items in indexed['archives'].items()}
    packages={}
    matched=set()
    rows=[]
    notes={}
    negative=[]
    checked={}
    for entry in table.read_text('utf8').splitlines():
        h,name=entry.split('  ',1)
        assert h not in checked
        checked[h]=name
        file=WEB/name
        assert file.resolve().is_relative_to(WEB/'labs') and file.suffix=='.zip'
        assert sha(file.read_bytes())==h
        current=set()
        keys=set()
        with ZipFile(file) as z:
            for obj in z.infolist():
                if not obj.filename.lower().endswith('.png'):
                    continue
                assert 0<obj.file_size<64*1024**2
                data=z.read(obj)
                if not data.startswith(b'\x89PNG\r\n\x1a\n'):
                    item={b'broken PNG':('151-preserve-edits/check-evaluation.py',39),
                          b'bad png':('153-beat-preservation/check-protocol.py',45),
                          b'changed source media':('153-beat-preservation/check-generation-state.py',76)}
                    source,line=item[data]
                    code=z.read(source)
                    assert code==(ROOT/'labs'/source).read_bytes()
                    assert data in code.splitlines()[line-1]
                    negative.append(dict(file=name,member=obj.filename,bytes=len(data),code=source,line=line))
                    continue
                key=sha(data)
                if key not in byhash:
                    continue
                keys.add(key)
                for path in byhash[key]:
                    assert data==(WEB/path).read_bytes()
                    rows.append((path,key,name,obj.filename))
                    current.add(path)
            assert keys==expected.get(h,set())
            if not current:
                continue
            matched.update(current)
            info=notices.split('◆ '+file.name+'\n')[1].split('◆ ')[0]
            assert name in info and h in info
            parts=info.strip().splitlines()
            principal=[n for n in z.namelist()if Path(n).name in ['LICENSE.md','BOOK-LICENSE.md']]
            scope=dict(hash=h,positions=len(current),reference=parts[2].strip(),
                       wholeBook=sorted(n for n in principal if z.read(n)==book))
            packages[file.name]=scope
            for group in {p.split('/')[1]for p in current}.intersection(public):
                note=public[group].read_bytes()
                key=group+'/SOURCES.md' if group!='150-faithful-cells' else 'SOURCES.md'
                if group=='133-index-pool':
                    assert 'lab133/README.md' in z.namelist() and 'lab133/MANIFEST.json' in z.namelist()
                    assert 'source-notes-v1.txt'==public[group].name
                    status='separate'
                    key=None
                else:
                    archived=z.read(key)
                    assert archived==note
                    status='identical'
                assert group not in notes
                notes[group]=dict(source=public[group].name,file=sha(note),zip=file.name,member=key,match=status)
    assert len(checked)==200 and matched==png.keys() and len(negative)==5 and len(notes)==8
    counts=Counter(r['match'] for r in notes.values())
    assert counts=={'identical':7,'separate':1}
    assert len(packages)==20
    records=Counter(p for p,_,_,_ in rows)
    return dict(paths=len(matched),distinct=len(byhash),relationships=len(rows),
                frequency=dict(sorted(Counter(records.values()).items())),
                relationsDigest=sha(json.dumps(sorted(rows),separators=(',',':')).encode('utf8')),
                packages=packages,notes=notes,negative=negative,program=sha(SELF.read_bytes()),
                checksums=sha(table.read_bytes()))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    result=run()
    print(result['paths'],result['distinct'],result['relationships'],result['frequency'])
    output=SELF.with_suffix('.json')
    data=(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
    if sys.argv[1:]==['--save']:
        with output.open('xb')as f:
            f.write(data)
    assert output.read_bytes()==data
