"""Inspect a reconstructed reader's complete ancestry without retaining the expanded files."""
from collections import Counter,defaultdict
from hashlib import sha1,sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryFile
from zipfile import BadZipFile
from PIL import Image
import json
import re
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

runner=import_module('reader-object-view-20261230')
archive=import_module('publication-content-20261214')
media=import_module('media-history-20261227')
win=import_module('windows-paths-20261229')
git=runner.git
SELF=Path(__file__).resolve()
MAX=128*1024**2
PREFIX='docs/public/'
SUMS=PREFIX+'labs/archive-checksums.txt'
PLAN='scripts/pages-downloads.json'


def stream(view,keys):
    """Bound memory by one blob plus its nested members. Spool only object names."""
    with TemporaryFile(dir=view.parent) as queue:
        queue.write((''.join(oid+'\n' for oid in keys)).encode())
        queue.seek(0)
        with subprocess.Popen(['git','--no-replace-objects','cat-file','--batch','--buffer'],
                              stdin=queue,stdout=subprocess.PIPE,cwd=view) as proc:
            for k in keys:
                h,kind,size=proc.stdout.readline().decode().split()
                assert k==h and int(size)<=MAX
                buf=proc.stdout.read(int(size))
                assert len(buf)==int(size) and proc.stdout.read(1)==b'\n'
                assert git_id(kind,buf)==k
                yield k,kind,buf
                del buf
            assert not proc.stdout.read(1) and proc.wait()==0


def git_id(kind,buf):
    hasher=sha1(f'{kind} {len(buf)}\0'.encode())
    hasher.update(buf)
    return hasher.hexdigest()


def sources(view,tip):
    def data(path):
        return json.loads(git(view,'show',tip+':'+path))
    index=defaultdict(list)
    projects={}
    for repos in data('research/datawhale-repos.json')['groups'].values():
        for repo in repos:
            manifest=data('research/manifests/datawhalechina--'+repo+'.json')
            assert manifest['tree_complete'] and manifest['repository']=='datawhalechina/'+repo
            projects[repo]=manifest['commit']
            for f in manifest['files']:
                index[f['blob_sha']].append((repo,f['path'],f['bytes']))
    assert len(projects)==29 and sum(map(len,index.values()))==15434
    return index,projects


def catalog(view,tip):
    steps=runner.h.his.transitions(git(view,*runner.h.his.RAW[:-1],tip))
    commits={h for h,_ in steps}
    assert len(steps)==len(commits) and steps[-1][0]==tip
    active={}
    paths=defaultdict(set)
    for _,edits in steps:
        for name,mode0,old,mode1,new in edits:
            assert active.get(name,('000000','0'*40))==(mode0,old)
            if mode1=='000000':del active[name]
            else:
                active[name]=(mode1,new)
                paths[new].add(name)
    assert active==runner.p.step.files(view,tip)
    live=git(view,'rev-list','--objects','--no-object-names',tip).decode().splitlines()
    assert len(set(live))==len(live) and set(paths).issubset(live) and commits.issubset(live)
    blocked,_=runner.h.verify.verify()
    assert len(blocked)==34 and not blocked.intersection(live)
    return active,paths,commits,live


def packages(view,tip,active):
    sums={p:h for h,p in (line.split('  ',1) for line in git(view,'show',tip+':'+SUMS).decode().splitlines() if line)}
    plan=json.loads(git(view,'show',tip+':'+PLAN))
    release={r['path']:r['sha256'] for r in plan['release']}
    old={r['path']:r['sha256'] for r in plan['history']}
    assert len(sums)==201 and len(old)==20 and len(release)==29
    assert release.items()<=sums.items() and not sums.keys()&old.keys()
    assert sums.keys()|old.keys()=={k[len(PREFIX):] for k in active if k.startswith(PREFIX+'labs/') and k.endswith('.zip')}
    check=defaultdict(list)
    for path,key in {**old,**sums}.items():
        group='history' if path in old else 'release' if path in release else 'site'
        check[active[PREFIX+path][1]].append((group,key))
    return check


def windows(data):
    """Only return counts. Do not expose matched bytes, usernames, or their hashes."""
    if data.startswith((b'\xff\xfe',b'\xfe\xff')):
        data=data.decode('utf-16','replace').encode()
    if b':\\' not in data and b':/' not in data:return (0,0)
    if b'users' not in data.lower():return (0,0)
    fields=win.RX.findall(data)
    masks=sum(win.MASK.fullmatch(s) is not None for s in fields)
    return masks,len(fields)-masks


def collect(view,tip,log):
    active,paths,commits,live=catalog(view,tip)
    current={v[1] for v in active.values()}
    zips=packages(view,tip,active)
    index,projects=sources(view,tip)
    lengths={q[2] for values in index.values() for q in values}
    from unittest.mock import patch
    from tempfile import TemporaryDirectory
    original=media.card.META.relative_to(ROOT).as_posix()
    with TemporaryDirectory(dir=view.parent,prefix='card-') as folder:
        note=Path(folder)/media.card.META.name
        note.write_bytes(git(view,'show',tip+':'+original))
        assert digest(note)==read(media.card.SELF.with_suffix('.json'))['refs']['manifest']
        with patch.object(media.card,'META',note):
            refs,sizes,samples,known,waves,voices,gallery=media.setup()
    assert not Path(folder).exists()
    invalid=set(read(media.CANDIDATE)['historyScan']['invalidOuterOnly'])
    print('ready to stream',len(commits),len(paths),len(live),len(refs),flush=True)
    stated,found,failed=set(),defaultdict(Counter),set()
    totals,types,archives,raw_lengths=Counter(),Counter(),Counter(),Counter()
    media_keys=defaultdict(set)
    touched=defaultdict(set)
    path_hits=defaultdict(Counter)
    imports=defaultdict(Counter)
    importer_paths=defaultdict(set)
    checked=Counter()
    tags=Counter()
    byte_count=0
    signature=sha256()
    def profile(raw,where,location):
        masks,plain=windows(raw)
        if masks:totals[where+'-masked']+=masks
        if not plain:return
        totals[where+'-unmasked']+=plain
        totals[where+'-hit-files']+=1
        path_hits[oid][where]+=plain
        if location:
            assert not any(windows(s.encode())[1] for s in location)
            touched[oid].add(tuple(location))
    def matched(name,checksum,locus):
        found[name][locus]+=1
        media_keys[name].add(checksum)
    def tile(rgb,locus):
        key=sha256(rgb).hexdigest()
        tags[locus]+=1
        if key in known:matched('datasetRGB',key,locus)
        if key in samples:matched('modelCardRGB',key,locus)
        if key in gallery:matched('lessonRGB',key,locus)
    def visit(raw,trail):
        nonlocal capacity
        locus=role+('/member' if trail else '/file')
        names=[trail[-1]] if trail else paths[oid]
        size=len(raw)
        totals[locus]+=1
        raw_lengths[locus]+=size
        sig=raw[:4]
        if size and size in lengths:
            same=git_id('blob',raw) if trail else oid
            if same in index:
                assert all(n==size for _,_,n in index[same])
                imports[same][locus]+=1
                importer_paths[same].add(oid)
        if size in sizes or sig==b'fLaC' or (sig==b'RIFF' and raw[8:12]==b'WAVE'):
            key=sha256(raw).hexdigest()
            for value in refs.get(key,[]):matched('source/'+value,key,locus)
            if key in waves:matched('sourceWAV',key,locus)
            if key in voices:matched('sampleFLAC',key,locus)
        if raw[:8]==b'\x89PNG\r\n\x1a\n':
            w=int.from_bytes(raw[16:20],'big')
            h=int.from_bytes(raw[20:24],'big')
            if h==32 and w and w%32==0:
                assert w<=65536
                with Image.open(BytesIO(raw)) as im:
                    assert im.format=='PNG' and im.size==(w,h)
                    rgb=im.convert('RGB')
                    for x in range(0,w,32):
                        tile(rgb.crop((x,0,x+32,32)).tobytes(),locus)
        elif size==3072 and any(n.lower().endswith('.rgb') for n in names):
            tile(raw,locus)
        fmt=archive.archive_type(names,raw)
        if not fmt:
            profile(raw,locus,trail)
            return
        archives[fmt+'/'+str(len(trail))]+=1
        assert len(trail)<9
        try:
            for name,n,data in archive.entries(fmt,raw):
                capacity-=n
                assert capacity>=0 and len(data)==n
                profile(name.encode(),role+'/member-name',trail)
                visit(data,trail+(name,))
                del data
        except BadZipFile:
            assert not trail and oid in invalid,oid
            failed.add(oid)
            profile(raw,role+'/invalid-container',trail)
    for number,(oid,kind,data) in enumerate(stream(view,live),1):
        types[kind]+=1
        signature.update(f'{oid} {kind} {len(data)}\n'.encode())
        if kind=='commit':
            assert oid in commits
            profile(data,'commit',())
        elif kind=='tree':
            profile(data,'tree',())
        else:
            assert kind=='blob' and oid in paths
            role='tip' if oid in current else 'prior'
            byte_count+=len(data)
            if oid in zips:
                checksum=sha256(data).hexdigest()
                for group,key in zips[oid]:
                    assert checksum==key
                    checked[group]+=1
                stated.add(oid)
            capacity=2*1024**3
            visit(data,())
        if number%20000==0:
            print(number,byte_count,'bytes',len(path_hits),'objects with matches',flush=True)
        del data
    assert types['blob']==len(paths) and types['commit']==len(commits)
    assert totals['tip/file']==len(current) and totals['prior/file']==len(paths)-len(current)
    assert checked==dict(history=20,site=172,release=29) and stated==set(zips)
    assert media_keys['lessonRGB']==gallery
    matches={k:dict(counts=v,paths=sorted(paths[k]) if k in paths else [],
                    current=k in current,members=sorted(map(list,touched[k])))
             for k,v in sorted(path_hits.items())}
    details={k:dict(counts=v,bytes=index[k][0][2],containers=sorted(importer_paths[k]),
                    source=index[k],locations=sorted(paths.get(k,()))) for k,v in imports.items()}
    proof=dict(tip=tip,program=digest(SELF),tree=git(view,'rev-parse',tip+'^{tree}').decode().strip(),
               order=signature.hexdigest(),objects=types,reachable=runner.trial.summary(set(live)),
               paths=len(active),bytes=byte_count,files=totals,expandedBytes=raw_lengths,
               downloads=checked,archives=archives,invalidOuterOnly=sorted(failed),
               matches=matches,references=projects,imports=details,tiles=tags,
               compared=dict(materials=len(refs),samples=len(samples),data=len(known),
                             wav=len(waves),flac=len(voices),lesson=len(gallery)),
               media={k:dict(counts=row,distinct=len(media_keys[k])) for k,row in found.items()},
               inputs={f.name:digest(f) for f in [runner.SELF,win.SELF,media.SELF,Path(archive.__file__),
                                                  runner.prior.SELF.with_suffix('.json')]})
    assert not log.exists()
    write(log,proof)
    print('counted',types,checked,len(matches),len(imports),len(failed),flush=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    runner.h.b.repo.last.shell()
    view=runner.reopen(Path(sys.argv[1]))
    assert windows(b'c:\\Users\\___\\folder D:/USERS/placeholder/example')==(1,1)
    collect(view,runner.TIP,view.parent/'scan.json')
