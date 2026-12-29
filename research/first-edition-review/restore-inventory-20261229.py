"""Read-only comparison of a previous restoration with SHA-1 pack indexes and GitHub main."""
from hashlib import sha1, sha256
from importlib import import_module
import os
from pathlib import Path
import subprocess
import sys
import zlib
from part17_reader_zip import ROOT, HERE, read, digest, write

old=import_module('recovered-copy-20261227')
recovery=old.recovery
git,tip=old.git,old.PIN
record=read(HERE/'recovered-copy-20261227.json')
SELF=Path(__file__).resolve()


def inventory(root,required):
    found=set()
    measured={}
    for pack in sorted(root.glob('pack/*.pack')):
        raw=pack.with_suffix('.idx').read_bytes()
        assert raw[:4]==b'\xfftOc' and sha1(raw[:-20]).digest()==raw[-20:]
        table=git(ROOT,'show-index',data=raw).splitlines()
        size=pack.stat().st_size
        with pack.open('rb') as f:
            header=f.read(12)
            assert header[:4]==b'PACK' and int.from_bytes(header[8:],'big')==len(table)
            left=size-32
            fingerprint=sha1(header)
            while left:
                chunk=f.read(min(left,8*1024**2))
                assert chunk
                fingerprint.update(chunk)
                left-=len(chunk)
            assert fingerprint.digest()==f.read()==raw[-40:-20]
        entries={line.split()[1] for line in table}
        assert len(entries)==len(table)
        found.update(entries & required)
        measured[pack.stem]=dict(bytes=size,count=len(entries),hash=fingerprint.hexdigest(),index=sha256(raw).hexdigest())
        print(size,len(found),flush=True)
    missing=required-found
    for key in missing:
        name=key.decode()
        obj=root/name[:2]/name[2:]
        assert sha1(zlib.decompress(obj.read_bytes())).hexdigest()==name
    return measured,len(missing)


def main():
    assert record['revision']==tip and record['driver']==digest(Path(old.__file__))
    remote=git(ROOT,'remote','get-url','origin').strip().decode()
    assert remote==old.REMOTE
    head=git(ROOT,'rev-parse','HEAD').decode().strip()
    assert git(ROOT,'merge-base','--is-ancestor',tip,head)==b''
    assert not (ROOT/'.git/objects/info/alternates').exists()
    assert git(ROOT,'rev-parse','--is-shallow-repository').strip()==b'false'
    keys=set(git(ROOT,'rev-list','--objects','--no-object-names',tip).splitlines())
    assert len(keys)==record['objects']==132042
    signature=sha256(b'\n'.join(sorted(keys))+b'\n').hexdigest()
    assert signature==record['objectsSHA256']
    packs,loose=inventory(ROOT/'.git/objects',keys)
    bare=Path(os.environ['LOCALAPPDATA'])/'llm-from-zero'/('history-local-'+tip[:9])/'recovered.git'
    restored=bare.exists()
    if restored:
        assert recovery.independent(bare)==read(HERE/'history-recovery-20261226.json')['restore']
        pack,=(bare/'objects/pack').glob('*.pack')
        assert {p.name:p.stat().st_size for p in pack.parent.iterdir()}==record['files']
        assert keys=={r.split()[1] for r in git(bare,'show-index',data=pack.with_suffix('.idx').read_bytes()).splitlines()}
        assert keys==set(git(bare,'rev-list','--objects','--no-object-names',tip).splitlines())
        stream=sha256(('# v2 git bundle\n'+tip+' '+recovery.REF+'\n\n').encode())
        with pack.open('rb') as f:
            while block:=f.read(8*1024**2):
                stream.update(block)
        assert stream.hexdigest()==record['packWithBundleHeader']
    branch=subprocess.check_output(['git','ls-remote','--exit-code','origin',recovery.REF],cwd=ROOT)
    assert branch.split()==[head.encode(),recovery.REF.encode()]
    print('checked',head,tip,signature,len(keys),loose,restored,flush=True)
    if sys.argv[1:]==['--record']:
        assert restored and not SELF.with_suffix('.json').exists()
        write(SELF.with_suffix('.json'),dict(main=head,ancestor=tip,objects=len(keys),ids=signature,
              sourcePacks=packs,sourceLoose=loose,recovered=record['packWithBundleHeader'],
              bytes=record['bytes'],driver=digest(SELF),downloaded=False))


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    main()
