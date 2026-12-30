"""Review two fixed Windows path forms with byte-preserving account-field substitutions."""
from collections import Counter,defaultdict
from importlib import import_module
from pathlib import Path
from hashlib import sha256
import json
import re
import sys
from zipfile import BadZipFile
from part17_reader_zip import HERE,ROOT,read,write,digest

runner=import_module('reader-object-view-20261230')
scan=import_module('reader-profile-scan-20261230')
SELF=Path(__file__).resolve()
SAMPLES=['labs/36-gemma-history/validation/checks.json','labs/96-assistant-delivery/results/distribution-v2/report.json']
DEMO='docs/zh-cn/course/02-computer-python/files-paths-terminal.md'
DUMMY='research/hunyuan-3d-lab-core-v1/adoption-next.md'


def patterns(view):
    variants=[]
    for name in SAMPLES:
        raw=runner.git(view,'show',runner.TIP+':'+name)
        candidates={v for v in scan.win.RX.findall(raw) if not scan.win.MASK.fullmatch(v)}
        assert len(candidates)==1
        field,=candidates
        assert field.isalnum()
        variants.append(field.lower())
    assert list(map(len,variants))==[11,3]
    delim=rb'(?:[\\/]|%5c|%2f|\\u005c|\\u002f)+'
    # No personal names, matches, portions of paths, or fingerprints of names are printed or saved.
    return re.compile(rb'(?i)'+delim+b'users'+delim+b'('+b'|'.join(re.escape(x) for x in variants)+rb')(?![a-zA-Z0-9_-])')


def redact(data,pattern):
    def replace(m):
        cut=m.start(1)-m.start()
        return m[0][:cut]+b'_'*len(m[1])
    fixed,n=pattern.subn(replace,data)
    assert len(fixed)==len(data) and not pattern.search(fixed)
    return fixed,n


def matches(data,pattern):
    if data.startswith((b'\xff\xfe',b'\xfe\xff')):
        buf=data.decode('utf-16','replace').encode()
        if b'users' in buf.lower() and pattern.search(buf):raise ValueError('wide-character profile needs separate review')
    if b'users' not in data.lower():return 0
    return len(pattern.findall(data))


def inspect(view,tip,report):
    pattern=patterns(view)
    active,paths,commits,live=scan.catalog(view,tip)
    current={v for _,v in active.values()}
    assert len(live)==140215 and runner.trial.summary(set(live))==runner.edition['replay']['reachable']
    counters=Counter()
    targets={}
    broken=set()
    aliases=defaultdict(list)
    edges=defaultdict(set)
    text={'.json','.jsonl','.py','.txt','.md','.js','.ts','.csv','.mjs','.cjs','.vue','.before','.tsv','.yaml','.yml','.toml'}
    tokens=re.compile(rb'(?<![a-f0-9])([a-f0-9]{64})(?![a-f0-9])')
    by_sha={}
    def visit(data,chain):
        nonlocal budget
        counters['members' if chain else 'outer']+=1
        names=[chain[-1]] if chain else paths[oid]
        for name in names:assert not matches(name.encode(),pattern)
        fmt=scan.archive.archive_type(names,data)
        if fmt:
            try:
                for rel,n,b in scan.archive.entries(fmt,data):
                    budget-=n
                    assert len(b)==n and budget>=0 and len(chain)<9
                    visit(b,chain+(rel,))
                    del b
                return
            except BadZipFile:
                assert not chain and oid in report['invalidOuterOnly']
                broken.add(oid)
        n=matches(data,pattern)
        if n:
            key=('tip' if oid in current else 'prior')+('/member' if chain else '/file')
            counters[key]+=n
            targets.setdefault(oid,dict(current=oid in current,paths=sorted(paths[oid]),locations=[]))
            targets[oid]['locations'].append([list(chain),n])
            assert oid not in broken
        if not chain and oid in current and any(Path(name).suffix.lower() in text for name in names):
            if b'\0' not in data[:1024]:
                for h in tokens.findall(data):edges[h.decode()].add(oid)
    for i,(oid,kind,data) in enumerate(scan.stream(view,live),1):
        if kind=='blob':
            if oid in current:by_sha[sha256(data).hexdigest()]=oid
            budget=2*1024**3
            visit(data,())
        else:assert not matches(data,pattern)
        if i%40000==0:print('examined',i,len(targets),flush=True)
        del data
    assert len(by_sha)==len(current) and set(report['invalidOuterOnly'])==broken
    assert counters['outer']==report['objects']['blob']
    assert counters['members']==report['files']['tip/member']+report['files']['prior/member']
    for oid in report['matches'].keys()-targets.keys():
        assert report['matches'][oid]['paths'] in ([DEMO],[DUMMY]),'review unmatched residual'
    links={by_sha[h]:sorted(values) for h,values in edges.items() if h in by_sha}
    print('targets',len(targets),'edges',len(links),counters,flush=True)
    return dict(driver=digest(SELF),tip=tip,first=report['program'],totals=counters,targets=targets,links=links)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    runner.h.b.repo.last.shell()
    view=runner.reopen(Path(sys.argv[1]))
    first=read(view.parent/'scan.json')
    assert first['program']==digest(scan.SELF) and first['tip']==runner.TIP
    result=inspect(view,runner.TIP,first)
    destination=view.parent/'fields.json'
    assert not destination.exists()
    write(destination,result)
