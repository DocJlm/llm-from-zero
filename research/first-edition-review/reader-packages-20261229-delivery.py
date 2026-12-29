"""Generate three reviewed reader downloads and synchronize only their six indexes.

With --stage, only update ZIPs already absent by the local sparse-checkout rules.
The private experiment trees and historical evidence are never rewritten.
"""
from importlib import import_module
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import json
import subprocess
import sys
from part11_proof import ROOT,HERE,digest,sha,read,git

builder=import_module('reader-packages-20261229')
record=read(builder.SELF.with_suffix('.json'))
BASE=builder.BASE
CHART=builder.scan.CHART
PLAN='scripts/pages-downloads.json'
TEXT='docs/public/notices/experiment-packages.txt'
TENSOR='docs/.vitepress/tensor-files.json'
MEDIA='docs/.vitepress/media-packs.json'
SIZES='docs/.vitepress/zip-sizes.json'
INDEXES=(CHART,PLAN,TEXT,TENSOR,MEDIA,SIZES)


def command(*args,data=None):
    return subprocess.check_output(['git','-c','maintenance.auto=false',*args],input=data,cwd=ROOT)


def size_bytes(obj):
    return ('{\n'+',\n'.join('  "'+h+'": '+json.dumps(row) for h,row in sorted(obj.items()))+'\n}\n').encode('ascii')


def make():
    assert digest(builder.SELF)==record['builder'] and digest(builder.INVENTORY)==record['inventory']
    assert record['released'] and record['systems']['checkpoints']==2
    archives,details=builder.prepare()
    assert details==record['archives']
    blobs={name:git(BASE,name) for name in INDEXES}
    plan,sizes,tensor,media=[json.loads(blobs[k]) for k in (PLAN,SIZES,TENSOR,MEDIA)]
    assert size_bytes(sizes)==blobs[SIZES]
    assert len(plan['release'])==29 and len(plan['history'])==20
    assert tensor['listSHA256']==media['checksums']==sha(blobs[CHART])
    old_chart=sha(blobs[CHART])
    newplans=0
    for path,row in details.items():
        before,after=row['before'],row['after']
        assert before not in media['archives']
        entry=sizes.pop(before)
        assert entry==dict(download=row['oldBytes'],unpacked=row['unpacked'],files=row['members'])
        assert after not in sizes
        sizes[after]=dict(entry,download=row['bytes'])
        if path in tensor['packages']:
            assert tensor['packages'][path]['hash']==before
            tensor['packages'][path]['hash']=after
            assert blobs[TENSOR].count(before.encode())==1
            blobs[TENSOR]=blobs[TENSOR].replace(before.encode(),after.encode())
        for item in plan['release']:
            if path==item['path']:
                newplans+=1
                assert item['sha256']==before and item['bytes']==row['oldBytes']
                item.update(sha256=after,bytes=row['bytes'])
                assert blobs[PLAN].count(before.encode())==blobs[PLAN].count(str(row['oldBytes']).encode())==1
                blobs[PLAN]=blobs[PLAN].replace(before.encode(),after.encode()).replace(str(row['oldBytes']).encode(),str(row['bytes']).encode())
        for doc in (CHART,TEXT):
            assert blobs[doc].count(before.encode())==1
            blobs[doc]=blobs[doc].replace(before.encode(),after.encode())
    assert newplans==1 and json.loads(blobs[PLAN])==plan
    blobs[SIZES]=size_bytes(sizes)
    mapping={name:key for key,name in (line.split('  ',1) for line in blobs[CHART].decode().splitlines())}
    assert len(mapping)==len(sizes)==201 and set(mapping.values())==set(sizes)
    assert all(mapping[k]==v['hash'] for k,v in tensor['packages'].items())
    assert all(mapping[r['path']]==r['sha256'] and sizes[r['sha256']]['download']==r['bytes'] for r in plan['release'])
    for table,key,name in [(media,'checksums',MEDIA),(tensor,'listSHA256',TENSOR)]:
        assert blobs[name].count(old_chart.encode())==1
        table[key]=sha(blobs[CHART])
        blobs[name]=blobs[name].replace(old_chart.encode(),table[key].encode())
        assert json.loads(blobs[name])==table
    return {**blobs,**archives}


def stage(blobs):
    assert command('branch','--show-current').strip()==b'main'
    assert command('rev-parse','HEAD').strip().decode()==BASE
    assert not command('diff','--cached','--name-only') and not command('diff','--name-only')
    assert command('remote','get-url','origin').decode().strip()=='https://github.com/DocJlm/llm-from-zero.git'
    assert command('ls-remote','--exit-code','origin','refs/heads/main').split()[0].decode()==BASE
    files=command('ls-files','-t','-z','--',*blobs).decode().split('\0')[:-1]
    assert set(files)=={('H ' if n in INDEXES else 'S ')+n for n in blobs}
    def check():
        for path in blobs:
            dest=ROOT/path
            assert not dest.is_symlink() and dest.resolve()==dest
            if path in INDEXES:
                assert dest.read_bytes()==git(BASE,path)
            else:
                assert path.startswith('docs/public/labs/') and path.endswith('.zip') and not dest.exists()
    check()
    index={}
    for path,data in blobs.items():
        oid=command('hash-object','-w','--stdin',data=data).strip().decode()
        assert command('cat-file','blob',oid)==data
        index[path]=oid
    check()
    assert not command('diff','--cached','--name-only') and command('rev-parse','HEAD').strip().decode()==BASE
    for path in INDEXES:
        (ROOT/path).write_bytes(blobs[path])
    data=''.join('100644 '+oid+'\t'+name+'\0' for name,oid in index.items()).encode()
    command('update-index','-z','--index-info',data=data)
    command('update-index','--skip-worktree','--',*(n for n in index if n not in INDEXES))
    assert command('ls-files','-t','-z','--',*blobs).decode().split('\0')[:-1]==files
    assert set(command('diff','--cached','--name-only').decode().splitlines())==set(blobs)
    assert not command('diff','--name-only')
    assert all(command('show',':'+name)==data for name,data in blobs.items())
    print('checked indexes and sparse entries',len(index))


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    data=make()
    if sys.argv[1:]==['--stage']:
        stage(data)
    else:
        assert len(sys.argv)==1
        assert all(git('HEAD',k)==v for k,v in data.items())
        print('verified at HEAD',len(data))
