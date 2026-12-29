"""Read back previously backed up experiment files by Git object ID. No deletion."""
from hashlib import sha256
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
REFERENCE='35327e49981d40de5e85a0ab66e3927635381001'


def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT)


def records():
    manifest=Path(__file__).with_suffix('.tsv')
    assert sha256(manifest.read_bytes()).hexdigest()=='73fff86c94307b69d021fd8b7f5f5265be4f9dbf8f622dcdf7ee09c235f00dd0'
    slots={}
    for line in manifest.read_text('utf8').splitlines():
        key,n,digest,path=line.split('\t')
        assert path not in slots and path.startswith(('tmp/','previews/','content-review-20261214/'))
        assert '..' not in path.split('/') and ':' not in path and '\\' not in path
        slots[path]=(key,int(n),digest)
    return slots


def verify(rows):
    git('merge-base','--is-ancestor',REFERENCE,'HEAD')
    reachable={x.split(b' ',1)[0].decode() for x in git('rev-list','--objects',REFERENCE).splitlines()}
    blobs={key:(n,digest) for key,n,digest in rows.values()}
    assert len(rows)==710 and len(blobs)==362 and sum(n for _,n,_ in rows.values())==621223803
    assert blobs.keys()<=reachable
    with subprocess.Popen(['git','cat-file','--batch'],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        for key,(n,digest) in blobs.items():
            proc.stdin.write((key+'\n').encode('ascii'))
            proc.stdin.flush()
            assert proc.stdout.readline().decode().split()==[key,'blob',str(n)]
            data=proc.stdout.read(n)
            assert len(data)==n and sha256(data).hexdigest()==digest and proc.stdout.read(1)==b'\n'
        proc.stdin.close()
        assert proc.wait()==0
    assert all(blobs[k]==(n,d) for k,n,d in rows.values())
    print(len(rows),len(blobs),sum(n for _,n,_ in rows.values()),flush=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(records())
