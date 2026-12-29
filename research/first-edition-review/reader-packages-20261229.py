"""Produce reader-only ZIP bytes. Preserve original experiment sources, inputs, measurements and numerical states."""
from collections import Counter
from copy import copy
from importlib import import_module
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import json
import re
import sys
import torch
from part11_proof import HERE,ROOT,digest,git,read,sha

scan=import_module('windows-paths-20261229')
SELF=Path(__file__).resolve()
BASE='54c6c37e983747670432fbc6798215b311fbd770'
INVENTORY=scan.SELF.with_suffix('.json')
BEFORE=read(INVENTORY)
assert BEFORE['driver']==digest(scan.SELF) and BEFORE['author']==scan.PIN
assert BEFORE['chart']==sha(git(BASE,scan.CHART)) and len(BEFORE['flagged'])==3
FIND=re.compile(rb'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])')
ALIAS=b'_'*11


def replace_user(m):
    account=m[1]
    assert len(account)==11 and account.isalnum()
    i=m.start(1)-m.start()
    return m[0][:i]+ALIAS+m[0][i+len(account):]


def pt_bytes(obj):
    stream=BytesIO()
    torch.save(obj,stream)
    return stream.getvalue()


def pt_object(raw):
    return torch.load(BytesIO(raw),map_location='cpu',weights_only=True)


def checkpoint(raw,updates):
    data=pt_object(raw)
    assert set(data)=={'state','recovery_sources'} and pt_bytes(data)==raw
    old_state=pt_bytes(data['state'])
    affected=[]
    for entry in data['recovery_sources']:
        key=entry['sha256'].encode()
        if key in updates:
            assert entry['path']=='labs/67-training-profiling/recover_trace.py'
            affected.append(key)
            entry['sha256']=updates[key].decode()
    assert len(affected)==1
    new=pt_bytes(data)
    assert len(new)==len(raw) and pt_bytes(pt_object(new)['state'])==old_state
    with ZipFile(BytesIO(raw)) as src,ZipFile(BytesIO(new)) as dst:
        assert src.namelist()==dst.namelist() and not dst.testzip()
        diff={n for n in src.namelist() if src.read(n)!=dst.read(n)}
        assert 'archive/data.pkl' in diff and diff<={'archive/data.pkl','archive/.data/serialization_id'}
        assert src.read('archive/data.pkl').replace(affected[0],updates[affected[0]])==dst.read('archive/data.pkl')
    return new,sha(old_state)


def render(original,items):
    out=BytesIO()
    with ZipFile(BytesIO(original)) as before,ZipFile(out,'w') as after:
        assert list(items)==before.namelist()
        after.comment=before.comment
        for entry in before.infolist():
            after.writestr(copy(entry),items[entry.filename])
    return out.getvalue()


def rewrite(path,original):
    with ZipFile(BytesIO(original)) as z:
        old={k:z.read(k) for k in z.namelist()}
        assert len(old)==len(z.infolist()) and z.testzip() is None
    assert render(original,old)==original,path
    counts=Counter({k:len(scan.RX.findall(v)) for k,v in old.items() if scan.RX.search(v)})
    expected=BEFORE['flagged'][path]
    assert sum(counts.values())==expected['occurrences'] and len(counts)==expected['members']
    assert all(p.endswith('.json') for p in counts)
    fixed={k:scan.RX.sub(replace_user,v) for k,v in old.items()}
    changed={k for k in old if fixed[k]!=old[k]}
    by_hash={sha(v).encode():k for k,v in old.items()}
    # Start at the edited reports and include all in-archive SHA-256 dependants.
    deps={k:{by_hash[x] for x in FIND.findall(v) if x in by_hash} for k,v in old.items()}
    while True:
        more={k for k in old if k not in changed and deps[k]&changed}
        if not more:break
        changed.update(more)
    updated={}
    states={}
    todo=set(changed)
    while todo:
        ready=[k for k in sorted(todo) if not (deps[k]&todo)]
        assert ready,'circular report identities'
        for k in ready:
            if k.endswith('.pt'):
                new,states[k]=checkpoint(old[k],updated)
            else:
                new=FIND.sub(lambda m:updated.get(m[0],m[0]),fixed[k])
                assert k.endswith(('.json','.md','/recover_trace.py'))
                if k.endswith('.json'):
                    assert isinstance(json.loads(new),type(json.loads(old[k])))
                if k.endswith('.py'):
                    compile(new,k,'exec')
            assert len(new)==len(old[k]) and new!=old[k],k
            key=sha(old[k]).encode()
            assert old[k]==old[by_hash[key]]
            if key in updated:
                assert updated[key]==sha(new).encode(),k
            updated[key]=sha(new).encode()
            fixed[k]=new
            todo.remove(k)
    for k,v in fixed.items():
        assert all(m==ALIAS for m in scan.RX.findall(v))
        assert not any(key in v for key in updated)
        if k not in changed:
            assert v==old[k]
        elif k not in states:
            # Reverse only new hashes. This must reproduce the source with just its account fields replaced.
            back=v
            for source,replacement in updated.items():
                back=back.replace(replacement,source)
            assert back==scan.RX.sub(replace_user,old[k])
    new=render(original,fixed)
    with ZipFile(BytesIO(new)) as z:
        assert not z.testzip() and z.namelist()==list(old)
        assert all(z.read(k)==fixed[k] for k in old)
    files={k:dict(before=sha(old[k]),after=sha(fixed[k]),mentions=counts[k],bytes=len(old[k]),
                  dependencies=sorted(deps[k]&changed)) for k in sorted(changed)}
    return new,dict(before=sha(original),after=sha(new),oldBytes=len(original),bytes=len(new),
                    members=len(old),unpacked=sum(map(len,old.values())),states=states,changes=files)


def prepare():
    assert str(torch.__version__)=='2.8.0+cpu'
    torch.set_num_threads(1)
    outputs={}
    report={}
    for path in BEFORE['flagged']:
        source=git(BASE,'docs/public/'+path)
        blob,r=rewrite(path,source)
        report[path]=r
        outputs['docs/public/'+path]=blob
        print(path,r['members'],len(r['changes']),r['bytes'],flush=True)
    count=sum(len(r['changes']) for r in report.values())
    assert count==34,count
    assert sum(len(r['states']) for r in report.values())==2
    return outputs,report


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    archives,report=prepare()
