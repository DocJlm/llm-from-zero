"""Re-run both distributed checkpoints on every test request under each supplied ablation."""
from pathlib import Path
from collections import Counter
from struct import pack
from tempfile import TemporaryDirectory
import sys,os,platform,json,re,subprocess,hashlib
import torch
from part11_proof import ROOT,HERE,sha,digest,read,git
from io import BytesIO
from zipfile import ZipFile
pin='3163a964e2ebd947a002d45189e0c7f6ebca8cef'
packages=['docs/public/labs/'+n+'/'+n+'.zip' for n in ['unified-results','multimodal-plan-inputs','checkpoint-selection']]
def get(i):
 p=packages[i]
 b=git(pin,p)
 assert sha(b)+'  '+p[12:] in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
 return ZipFile(BytesIO(b))

SELF=Path(__file__).resolve()
if not __debug__:raise ValueError('Enable assertions')
lab='labs/113-unified-multimodal/'
with TemporaryDirectory(dir=ROOT/'tmp',prefix='unified153-') as dirname:
    work=Path(dirname).resolve()
    hashes={}
    with get(0) as z:
        assert len(set(z.namelist()))==len(z.namelist())==176
        for key in z.namelist():
            assert key.startswith('unified-results/') and '..' not in key and '//' not in key and re.fullmatch('[-a-zA-Z0-9_./]+',key)
            rel=key.split('/',1)[1]
            p=work/rel
            assert p.resolve().is_relative_to(work) and not p.exists()
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(z.read(key))
            hashes[rel]=digest(p)
            if rel.endswith('.py'):assert digest(ROOT/rel)==hashes[rel]
    raw=git(pin,packages[0])
    archive=dict(path=packages[0],bytes=len(raw),sha256=sha(raw),entries=len(hashes))
    env=dict(os.environ,PYTHONNOUSERSITE='1')
    env.pop('PYTHONPATH',None)
    def run(entry,*args):
        out=subprocess.run([sys.executable,'-B','-X','utf8',lab+entry,*args],cwd=work,env=env,capture_output=True,timeout=300)
        if out.returncode:raise RuntimeError((out.stdout+out.stderr).decode('utf8','replace')[-900:])
        return out.stdout.decode('utf8').splitlines()
    table=run('check_outputs.py','--write','audit.json')
    original=read(work/'audit.json')
    assert len(original['jobs'])==len(table)==12
    print('archived results checked',flush=True)
    demo=run('replay_pair.py')
    assert len(demo)==6 and all(v.endswith('3 RGB matches') for v in demo)
    print('reader examples checked',flush=True)
    sys.path.insert(0,str(work/lab))
    import b_unified_experiment_v1 as b
    import check_outputs as c
    import data_eval_v1 as d
    b.configure('cpu')
    cfg,scenes,requests=b.setup()
    lock=c.read(c.DEFAULT/'selection.json')
    assert lock['protocol']==b.protocol(cfg)
    rows={q['request_id']:q for q in requests if q['split']=='test'}
    assert len(rows)==672
    replay=[]
    for rep in ('full','brightness_blind'):
        name='shared-'+rep+'-seed11'
        chosen=lock['jobs'][name]['chosen']
        path=c.DEFAULT/'training'/name/('step-%06d.pt'%chosen['step'])
        assert digest(path)==chosen['checkpoint_sha256']
        model,state=b.inference_model(path,cfg,'cpu')
        assert state['profile']==lock['jobs'][name]['profile'] and state['next_step']==chosen['step']
        for mode in c.MODES:
            folder=c.DEFAULT/'test'/name/mode
            expected={v['request_id']:v for v in d.read_lines(folder/'predictions.jsonl')}
            assert set(expected)==set(rows)
            verified=Counter()
            evidence=hashlib.sha256()
            for rid,q in rows.items():
                value,pixels=b.predict_one(model,cfg,scenes,q,rep,32,mode)
                old=expected[rid]
                assert all(old[k]==v for k,v in value.items()),(name,mode,rid)
                evidence.update((rid+'\n').encode())
                if pixels is not None:
                    payload=pack('<768f',*pixels.flatten().tolist())
                    assert sha(payload)==old['raw_sha256'],(name,mode,rid)
                    evidence.update(payload)
                else:
                    assert q['task']=='Q'
                    evidence.update(json.dumps(value,sort_keys=True).encode())
                verified[q['task']]+=1
            assert verified=={'Q':384,'R':96,'G':96,'E':96},verified
            replay.append(dict(name=name,mode=mode,step=chosen['step'],checkpoint=digest(path),verified=verified,
                               evidence=evidence.hexdigest(),predictions=digest(folder/'predictions.jsonl')))
            print(name,mode,verified,flush=True)
    assert len(replay)==6 and all(digest(work/k)==v for k,v in hashes.items())
assert not work.exists()
report=dict(pin=pin,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),python=platform.python_version(),
            torch=str(torch.__version__),archive=archive,table=table,demo=demo,replay=replay,protocol=lock['protocol'],
            tasks=4032,image_arrays=1728,training_updates=0,released=True)
if '--record' in sys.argv:
    with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write('\n')
print('released')
