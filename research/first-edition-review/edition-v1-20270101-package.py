"""Keep just the generated part of the exact Pages version, and prove an offline byte-for-byte recovery."""
from collections import Counter
from hashlib import sha1,sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import lzma
import os
import sys
import zlib
from part17_reader_zip import HERE,ROOT,digest,read,write

SELF=Path(__file__).resolve()
OUT=SELF.with_suffix('.json')
history=import_module('edition-v1-20270101-history')
git=history.git
sys.path.insert(0,str(ROOT/'publishing'))
import prepare
import site_release as consumer
DATA='generated.xz'
BLOCK=1<<20


def fingerprint(b):
    return sha256(b).hexdigest()


def review(transport):
    proof=transport['prepared']
    assert not proof['rehearsal'] and proof['tag']==history.TAG
    assert not transport['uploaded'] and not proof['uploaded'] and proof['records']['version']=='reader'
    assert proof['tree_deployed']==transport['read_back']
    assert proof['consumer']==digest(Path(consumer.__file__))
    assert proof['packer']==digest(Path(prepare.payload.__file__))
    assert proof['package']==consumer.archive_name(proof['commit'])
    return proof


def sources(proof):
    pin=history.PIN
    prior=read(history.last.source.segments.RECEIPT)
    assert proof['git_objects']['docs']==prior['build']['transport']['prepared']['git_objects']['docs']
    audit=prior['exercises']['archive']['data']
    files={}
    for entry in git(ROOT,'ls-tree','-r','-z',pin+':docs/public').rstrip(b'\0').split(b'\0'):
        header,key=entry.split(b'\t',1)
        mode,kind,oid=header.decode().split()
        assert mode in ('100644','100755') and kind=='blob'
        files[key.decode('utf8')]=oid
    plan=json.loads(git(ROOT,'show',pin+':scripts/pages-downloads.json'))
    assert plan['release']==audit['readerPlan']['release']
    assert {r['path'] for r in plan['history']}=={r['path'] for r in audit['readerPlan']['history']}
    assert len(audit['changes'])==4
    external={r['path']:r for r in plan['release']}
    omitted=set(proof['excluded'])|external.keys()|{r['path'] for r in plan['history']}
    assert omitted<=files.keys() and len(files)==proof['public']['tracked']==4080
    body={k:v for k,v in files.items() if k not in omitted}
    assert len(body)+len(proof['excluded'])==proof['public']['included']==4031
    assert len(external)==29 and len(plan['history'])==20
    return body,{k:(files[k],v) for k,v in external.items()}


def freeze(work):
    stage,=work.glob('pages-*')
    build=read(work/'build.json')
    transport=build['transport']
    proof=review(transport)
    assert proof['commit']==build['source']==read(work/'update.json')['candidate']
    assert proof['manifest_sha256']==digest(stage/'manifest.json')
    assert transport==read(work/'package/transport.json')
    assert digest(work/'package'/proof['package'])==proof['gzip_sha256']
    assert proof['gzip_bytes']==(work/'package'/proof['package']).stat().st_size
    body,external=sources(proof)
    repo=work/'reader'
    pin=history.PIN
    tip=proof['commit']
    base=git(ROOT,'rev-parse',pin+':docs').decode().strip()
    assert base!=proof['git_objects']['docs']==git(repo,'rev-parse',tip+':docs').decode().strip()
    changed=sorted(l for l in git(repo,'diff','--name-only',pin,tip,'--','docs').decode().splitlines())
    old=read(history.last.source.segments.RECEIPT)['exercises']['archive']['data']
    assert changed==sorted('docs/public/'+p for p in old['changes']),changed
    assert not (body.keys()|external.keys())&old['changes'].keys()
    reader_files=history.run.p.step.files(repo,tip)
    include={**body,**{k:v[0] for k,v in external.items()}}
    assert all(reader_files['docs/public/'+k][1]==oid for k,oid in include.items())
    for k,checks in old['changes'].items():
        assert fingerprint(git(ROOT,'show',pin+':docs/public/'+k))==checks['before']
        assert fingerprint(git(repo,'show',tip+':docs/public/'+k))==checks['after']
    root=stage/'pages'
    files={}
    for p in prepare.payload.enumerate_files(root):
        k=p.relative_to(root).as_posix()
        if k in proof['excluded']:continue
        files[consumer.safe_name(k)]=(p.stat().st_size,digest(p))
    assert prepare.tree(files)==proof['tree_deployed']
    assert body.keys()<=files.keys()
    generated=sorted(files.keys()-body.keys())
    assert len(generated)==2233 and all(not name.endswith('.zip') for name in generated)
    out=work/DATA
    assert not os.path.lexists(out)
    meta=json.dumps(files,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()+b'\n'
    assert len(meta)<4*BLOCK
    with lzma.open(out,'xb',preset=3) as stream:
        stream.write(meta)
        for k in generated:
            raw=(root/k).read_bytes()
            assert (len(raw),fingerprint(raw))==files[k]
            stream.write(raw)
    result=dict(transport=transport,program=digest(SELF),commit=proof['commit'],pin=history.PIN,
                zlib=zlib.ZLIB_RUNTIME_VERSION,python=sys.version.split()[0],stored=out.stat().st_size,
                checksum=digest(out),generated=len(generated),fromGit=len(body),
                generatedBytes=sum(files[k][0] for k in generated),storedZIPs=0,historyOnly=changed)
    assert out.stat().st_size<proof['gzip_bytes']
    print('generated files',len(generated),'saved bytes',result['stored'],flush=True)
    return result


def batches(files,oids):
    # Only read the known blob IDs from the frozen author tree, one bounded group at a time.
    names=sorted(oids)
    start=0
    while start<len(names):
        end=start
        size=0
        while end<len(names) and size<16*BLOCK and end-start<512:
            size+=files[names[end]][0]
            end+=1
        group=names[start:end]
        payload=''.join(oids[k]+'\n' for k in group).encode()
        with BytesIO(git(ROOT,'cat-file','--batch',data=payload)) as src:
            for k in group:
                oid,kind,length=src.readline().decode().split()
                n,h=files[k]
                assert oid==oids[k] and kind=='blob' and int(length)==n
                raw=src.read(n)
                assert len(raw)==n and src.read(1)==b'\n' and fingerprint(raw)==h
                assert sha1(b'blob '+length.encode()+b'\0'+raw).hexdigest()==oid
                yield k,raw
            assert not src.read(1)
        start=end


class PackedTree:
    """Expose the sorted files directly to the original Pages packer without a second checkout."""
    def __init__(self,files,oids,stream):
        self.order=iter(sorted(files))
        self.files=files
        self.oids=oids
        self.repository=batches(files,oids)
        self.stream=stream
        self.counts=Counter()

    def __truediv__(self,k):
        assert k==next(self.order)
        self.key=k
        return self

    def open(self,mode):
        assert mode=='rb'
        k=self.key
        if k in self.oids:
            key,raw=next(self.repository)
            assert key==k
            self.counts['fromGit']+=1
        else:
            n,h=self.files[k]
            raw=self.stream.read(n)
            assert len(raw)==n and fingerprint(raw)==h
            self.counts['generated']+=1
        return BytesIO(raw)

    def finish(self,index):
        assert next(self.order,None) is None and next(self.repository,None) is None
        assert not self.stream.read(1)
        assert all(self.counts[k]==index[k] for k in ('fromGit','generated'))

def keep(record):
    return ROOT/'tmp'/('llm-from-zero-v1.0.0-'+record['commit'][:12])/DATA


def assemble(index,source,dest,save_zips=False):
    assert digest(SELF)==index['program'] and index['pin']==history.PIN
    assert source.is_file() and source.resolve(strict=True)==source and not source.is_symlink()
    assert source.stat().st_size==index['stored'] and digest(source)==index['checksum']
    proof=review(index['transport'])
    assert proof['commit']==index['commit'] and proof['tag']=='v1.0.0'
    body,external=sources(proof)
    dest.mkdir(exist_ok=False)
    archive=dest/proof['package']
    with lzma.open(source,'rb') as stream:
        line=stream.readline(4*BLOCK)
        assert line.endswith(b'\n')
        files=json.loads(line)
        assert prepare.tree(files)==proof['tree_deployed']
        assert body.keys()<=files.keys() and all(consumer.safe_name(k)==k for k in files)
        data=PackedTree(files,body,stream)
        length=prepare.payload.pack(data,files,archive)
        data.finish(index)
    assert length==proof['tar_bytes'] and archive.stat().st_size==proof['gzip_bytes']
    assert digest(archive)==proof['gzip_sha256']
    prepare.payload.replay(archive,files,length)
    write(dest/'receipt.json',proof)
    write(dest/'transport.json',index['transport'])
    items={k:(spec['bytes'],spec['sha256']) for k,(_,spec) in external.items()}
    attachments={}
    if save_zips:(dest/'release').mkdir()
    for k,b in batches(items,{k:oid for k,(oid,_) in external.items()}):
        name=consumer.safe_name(Path(k).name)
        assert name not in attachments and name.endswith('.zip')
        attachments[name]=(len(b),fingerprint(b))
        if save_zips:
            with (dest/'release'/name).open('xb') as out:out.write(b)
    assert len(attachments)==29 and prepare.tree(attachments)==proof['trees']['release']
    print('verified restored archive',proof['commit'],proof['gzip_bytes'],proof['gzip_sha256'],flush=True)


def trial(index,source,scratch,repo=None):
    with TemporaryDirectory(dir=scratch,prefix='package-check-') as name:
        folder=Path(name)
        dest=folder/'package'
        assemble(index,source,dest)
        if repo:
            import subprocess
            verify="""from pathlib import Path
import sys
sys.path.insert(0,str(Path('publishing').resolve()))
from check_draft import local_inventory
d=Path(sys.argv[1])
proof,spec=local_inventory(d,d/'transport.json',sys.argv[2])
assert len(spec['release'])==29 and not proof['uploaded'] and proof['tag']=='v1.0.0'
try:local_inventory(d,d/'transport.json','0'*64)
except ValueError as exc:assert 'independently reviewed' in str(exc)
else:raise AssertionError('wrong digest accepted')
"""
            subprocess.run([sys.executable,'-B','-I','-X','utf8','-c',verify,str(dest),
                            index['transport']['prepared']['gzip_sha256']],cwd=repo,check=True)
            print('checked draft prerequisites, including rejection of a wrong digest',flush=True)
    assert not os.path.lexists(folder)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    history.run.h.b.repo.last.shell()
    if len(sys.argv)==2:
        work=Path(sys.argv[1]).resolve(strict=True)
        history.paired(work)
        index=freeze(work)
        trial(index,work/DATA,work,work/'reader')
        index.update(restored=True,prerequisites=True,wrongDigestRejected=True,uploaded=False)
        write(work/'recovered-package.json',index)
    else:
        index=read(OUT)
        assert index['restored'] and not index['uploaded']
        if len(sys.argv)==1:
            trial(index,keep(index),ROOT/'tmp')
        else:
            assert len(sys.argv)==3 and sys.argv[1]=='--restore'
            target=Path(sys.argv[2]).absolute()
            assert target.parent.resolve(strict=True)==target.parent and not os.path.lexists(target)
            assemble(index,keep(index),target,True)
