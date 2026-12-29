"""Reproduce the two arms of Lab66 from the training systems reader download."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from io import BytesIO
import json
import sys
from part11_proof import ROOT,HERE,read,run,digest,sha,git

SELF=Path(__file__).resolve()
PIN='13c4d4ca29da3d777598e9e2b97a437dd33a7b15'
ZIP='docs/public/labs/training-systems/training-systems.zip'
PREFIX='training-systems/'
LAB='labs/66-training-execution/'
REF=LAB+'results/reference-v1/'
FRESH=LAB+'results/my-observation/'
DECODER='labs/28-transformer-block/decoder.py'


@contextmanager
def unpack():
    raw=git(PIN,ZIP)
    control=git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
    assert sha(raw)+'  '+ZIP.removeprefix('docs/public/') in control
    archive=dict(path=ZIP,sha256=sha(raw),bytes=len(raw))
    sources={}
    with ZipFile(BytesIO(raw)) as z,TemporaryDirectory(prefix='training66-') as tmp:
        top=Path(tmp).resolve()
        assert len(set(z.namelist()))==len(z.namelist())==175 and not z.testzip()
        for f in z.infolist():
            k=f.filename.removeprefix(PREFIX)
            if f.is_dir() or (not k.startswith(LAB) and k!=DECODER):continue
            dest=(top/k).resolve()
            assert f.filename==PREFIX+k and dest.is_relative_to(top) and not dest.exists()
            data=z.read(f)
            assert git(PIN,k)==data,k
            sources[k]=sha(data)
            dest.parent.mkdir(exist_ok=True,parents=True)
            dest.write_bytes(data)
        assert len(sources)==9
        yield top,archive,sources
    assert not top.exists()


def normalized(obj):
    if isinstance(obj,dict):
        return {k:normalized(v) for k,v in obj.items() if k not in {'storage_address_in_this_process','address_in_this_process'}}
    if isinstance(obj,list):return [normalized(x) for x in obj]
    return obj


def key(data):
    return sha(json.dumps(data,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode())


def compare(top):
    old,new=[read(top/d/'execution.json') for d in (REF,FRESH)]
    costs=new['execution']
    assert old['complete'] and new['complete']
    assert old['config']==new['config'] and old['sources']==new['sources'] and costs==old['execution']
    for arm in ('control','observed'):
        assert all(costs[arm][k+'_completed']==costs[arm][k+'_attempted']==2 for k in ['forward','backward','optimizer_step'])
        assert costs[arm]['target_presentations']==16
    checks=read(top/FRESH/'checks.json')
    assert checks==read(top/REF/'checks.json') and checks['all_passed'] and len(checks['checks'])==39
    arms={}
    for arm in ('control','observed'):
        current=read(top/FRESH/(arm+'.json'))
        reference=read(top/REF/(arm+'.json'))
        assert reference['updates']==current['updates']
        assert normalized(reference)==normalized(current)
        assert len(current['phase_snapshots'])==11 and current['parameters']==1936 and current['parameter_objects']==29
        arms[arm]=current
    trace=arms['observed']
    assert arms['control']['updates']==trace['updates']
    assert len(trace['module_events'])==46 and len(trace['saved_events'])==len(trace['unpack_events'])==126
    snapshots=[]
    for i,x in enumerate(trace['phase_snapshots']):
        groups=x['known_plus_packed_storages']
        assert sum(s['bytes'] for s in groups['storage_groups'])==groups['unique_storage_bytes_at_this_checkpoint']
        assert x['optimizer_state_entries']==(0 if i<3 else 29)
        snapshots.append([x['update'],x['phase'],x['optimizer_state_entries'],
            len(x['packed_wrappers_reachable']),len(x['packed_wrappers_dead']),
            groups['logical_bytes_sum'],groups['unique_storage_bytes_at_this_checkpoint']])
    return dict(environment=new['environment'],original=old['environment'],execution=costs,
                matched={n:key(normalized(v)) for n,v in arms.items()},checks=39,
                losses=[x['loss'] for x in trace['updates']],snapshots=snapshots)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    assert sys.version_info[:2]==(3,12)
    with unpack() as (top,archive,sources):
        data=json.loads(run(top,LAB+'observe.py','--output',FRESH.rstrip('/')))
        assert data['complete'] and data['checks']==39
        test=compare(top)
        assert data['execution']==test['execution']
        assert all(digest(top/k)==v for k,v in sources.items())
    record=dict(pin=PIN,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),archive=archive,
                sources=sources,**test,released=True)
    dest=SELF.with_suffix('.json')
    if dest.exists():assert read(dest)==record
    else:
        with dest.open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    print('released',test['environment'],test['checks'],test['losses'])
