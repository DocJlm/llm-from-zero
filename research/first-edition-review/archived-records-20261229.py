"""Temporarily restore or put away verified historical records in a sparse author checkout."""
import os,re,subprocess,hashlib,sys
from pathlib import Path
def git(*args,data=None):
    return subprocess.check_output(['git','-c','maintenance.auto=false',*args],input=data)
def tracked():
    return {p:(meta[0],meta.split()[2]) for meta,p in (r.split('\t',1) for r in git('ls-files','--stage','-t','-z').decode().strip('\0').split('\0'))}
def allowed(n):
    if not re.fullmatch(r'[A-Za-z0-9_./-]+',n):return False
    return (n.startswith(('research/reading/','research/manifests/','output/playwright/')) and n.endswith(('.jsonl','.json','.txt','.csv','.jpg','.webp'))) or (n.startswith('research/') and not n.startswith(('research/first-edition-review/','research/reading/','research/manifests/')) and n.endswith(('.json','.jsonl','.tsv','.gz'))) or bool(re.fullmatch(r'labs/(?:9[4-9]|1[0-6]\d)-[^/]+/(?:outputs?[^/]*|results?[^/]*|references?[^/]*|[^/]*-test-[^/]*|runs?[^/]*|reports?[^/]*|search-[^/]*|neural|traces?[^/]*)/.*\.(?:json|jsonl|csv|txt|npy|png|npz|bin)',n))

ROOT=Path(__file__).resolve().parents[2]
START='# archive-records-v1 '
END='# end-archive-records-v1'
MARK='# workbook-space-v2 '
PIN='74c70ea118b83b32f10cd46ed88f89a154404cf3'


def fingerprint(lines):
    return hashlib.sha256(''.join(s+'\n' for s in lines).encode()).hexdigest()


def candidates():
    # Read only the index sizes to narrow the list, then verify each actual file.
    data=git('ls-files','--stage','-t','--debug','-z')
    found={}
    for row in re.finditer(rb'(?:^|\n)H 100644 [0-9a-f]{40} 0\t([^\x00]+)\x00(?:  [^\n]+\n){4}  size: (\d+)\tflags:',data):
        path=row[1].decode()
        if int(row[2])>=65536 and allowed(path):
            found[path]=int(row[2])
    assert len(found)==492 and sum(found.values())==169242737
    return found


def main(action):
    os.chdir(ROOT)
    assert action in ('close','open','check')
    assert git('config','--bool','core.sparseCheckout').strip()==b'true'
    assert git('config','--bool','core.sparseCheckoutCone').strip()==b'false'
    assert git('remote','get-url','origin').decode().strip()=='https://github.com/DocJlm/llm-from-zero.git'
    assert git('branch','--show-current').strip()==b'main'
    head=git('rev-parse','HEAD').decode().strip()
    tree=git('rev-parse','HEAD^{tree}')
    assert not git('ls-files','--unmerged') and git('write-tree')==tree
    rules=Path(git('rev-parse','--git-path','info/sparse-checkout').decode().strip())
    assert rules.resolve(strict=True)==ROOT/'.git/info/sparse-checkout' and not rules.is_symlink()
    before=tracked()
    lines=rules.read_text('utf8').splitlines()
    slots=[i for i,s in enumerate(lines) if s.startswith(START)]
    assert lines[0]=='/*' and len(slots)==lines.count(END)==int(action!='close')
    if slots:
        i=slots[0]
        j=lines.index(END)
        items=lines[i+1:j]
        assert lines[i]==START+fingerprint(items)
        names=[s[2:] for s in items]
        assert len(set(names))==len(names)==492 and all(s.startswith('!/') and allowed(s[2:]) for s in items)
        after=lines[:i]+lines[j+1:]
    else:
        assert git('merge-base','--is-ancestor',PIN,head)==b''
        sizes=candidates()
        names=sorted(sizes)
        items=['!/'+n for n in names]
        i,=[j for j,s in enumerate(lines) if s.startswith(MARK)]
        after=lines[:i]+[START+fingerprint(items),*items,END]+lines[i:]
    assert all(before[n][0]==('S' if slots else 'H') for n in names)
    def sync():
        assert git('rev-parse','HEAD').decode().strip()==head and git('write-tree')==tree
        assert rules.read_text('utf8').splitlines()==lines
        assert not git('diff','--name-only','HEAD')
        if action=='close':
            assert git('ls-remote','--exit-code','origin','refs/heads/main').split()==[head.encode(),b'refs/heads/main']
    sync()
    def verify(hidden):
        total=0
        for first in range(0,len(names),16):
            group=names[first:first+16]
            ids=[before[n][1] for n in group]
            chunks=git('cat-file','--batch',data=('\n'.join(ids)+'\n').encode())
            start=0
            for n,oid in zip(group,ids,strict=True):
                split=chunks.index(b'\n',start)
                key,kind,length=chunks[start:split].split()
                assert key.decode()==oid and kind==b'blob'
                start=split+1
                raw=chunks[start:start+int(length)]
                assert hashlib.sha1(b'blob '+length+b'\0'+raw).hexdigest()==oid
                start+=int(length)+1
                f=ROOT/n
                assert not f.is_symlink() and f.resolve()==f and f.is_relative_to(ROOT)
                if hidden:
                    assert not f.exists(),n
                else:
                    assert f.is_file() and f.read_bytes()==raw,n
                total+=len(raw)
            assert start==len(chunks)
        return total
    total=verify(bool(slots))
    print('checked',head,len(names),total,fingerprint(items),flush=True)
    if action=='check':
        return
    if action=='close':
        assert total==sum(sizes.values())
    sync()
    git('sparse-checkout','set','--no-cone','--stdin',data=('\n'.join(after)+'\n').encode())
    assert rules.read_text('utf8').splitlines()==after
    current=tracked()
    assert before.keys()==current.keys()
    assert {n for n in current if current[n]!=before[n]}==set(names)
    assert all(current[n]==('H' if slots else 'S',before[n][1]) for n in names)
    assert verify(not slots)==total
    assert git('write-tree')==tree and not git('diff','--name-only','HEAD')
    print(action,sum(r[0]=='S' for r in current.values()),'sparse paths',flush=True)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    main(sys.argv[1])
