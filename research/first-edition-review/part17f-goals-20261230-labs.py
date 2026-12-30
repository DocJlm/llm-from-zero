from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/17-independent-research/linking-results-runs-and-resources.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')


import sys,subprocess,os,platform
from tempfile import TemporaryDirectory
from part11_proof import *
from io import BytesIO
from zipfile import ZipFile
pin='c5bc6248607d457f881adefd4a9e6317c7dfe712'
packages=["docs/public/labs/120-research-records/research-records-v1.zip","docs/public/labs/record-evidence/record-evidence.zip"]
def get(i):
    key=packages[i]
    raw=git(pin,key)
    assert sha(raw)+'  '+key[12:] in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
    return ZipFile(BytesIO(raw))
archives=[]
def extract(i,work,count,strip=False):
    key=packages[i]
    raw=git(pin,key)
    with get(i) as z:
        names=z.namelist()
        assert len(names)==len(set(names))==count
        archives.append(dict(path=key,bytes=len(raw),entries=len(names),sha256=sha(raw)))
        hashes={}
        for name in names:
            assert '..' not in name and '//' not in name and re.fullmatch('[-a-zA-Z0-9_./]+',name)
            if strip:assert name.startswith(Path(key).stem+'/')
            rel=name.split('/',1)[1] if strip else name
            p=work/rel
            assert p.resolve().is_relative_to(work) and not p.exists()
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(z.read(name))
            hashes[rel]=digest(p)
            if rel.endswith(('.py','.mjs')) and (ROOT/rel).is_file():assert hashes[rel]==digest(ROOT/rel)
        return hashes

def launch(*args,stdlib=False):
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1')
    env.pop('PYTHONPATH',None)
    cmd=[sys.executable,'-B','-X','utf8']+(['-S'] if stdlib else [])+list(args)
    proc=subprocess.run(cmd,cwd=work,timeout=330,env=env,capture_output=True)
    if proc.returncode:raise RuntimeError((proc.stdout+proc.stderr).decode('utf8','replace')[-1150:])
    return proc

import ast
lab='labs/120-research-records/'
cases=read(ROOT/'docs/.vitepress/theme/data/research-records-examples.json')
scores=read(ROOT/'docs/.vitepress/theme/data/record-evidence.json')
for v in cases['sources']:assert digest(ROOT/v['path'])==v['sha256']
for i in [0,1]:
    with TemporaryDirectory(dir=ROOT/'tmp',prefix='record160-') as folder:
        work=Path(folder).resolve()
        hashes=extract(i,work,[26,15][i],bool(i))
        if i==0:
            test=launch(lab+'test_record_packet_v1.py',stdlib=True)
            assert b'Ran 10 tests' in test.stderr and b'OK' in test.stderr
            args=[lab+'record_packet_v1.py','build','--spec',lab+'record-spec-v1.json','--resources',lab+'author-resources-v1.json',
                  '--output',lab+'results/my-packet']
            assert ' '.join(args) in page
            packet=json.loads(launch(*args,stdlib=True).stdout)
            assert packet['files_checked']==8 and packet['manifest_sha256']==cases['anchor']==scores['anchor']
            checked=json.loads(launch(args[0],'verify','--packet',args[-1],'--expected-manifest-sha256',cases['anchor'],stdlib=True).stdout)
            assert checked['external_anchor_supplied'] and checked['integrity_matches_manifest']
            snippets=re.findall('^'+chr(96)*3+r'python\n(.*?)\n'+chr(96)*3,page,re.M|re.S)
            assert [sha(v.encode()) for v in snippets]==["49c481fddf44463ba773b91f78702c2c58bf4b6a05db4a360f474bbb534a5ca1", "71cb81b60a988a8bddba94adeb6ed05841722c8457b063c26ae46feb43b3584c"]
            lines,changes=snippets
            reverse=lines.replace('in rows:', 'in reversed(rows):')
            paths=[lines,reverse,reverse.replace('"GPU-A" in ',''),lines.replace('by_kind = {}',changes+'\nby_kind = {}')]
            attempts=[]
            for j,body in enumerate(paths):
                file=work/lab/f'compare-{j}.py'
                file.write_text(body+'\n','utf8')
                proc=subprocess.run([sys.executable,'-B','-S','-X','utf8',file.name],cwd=work/lab,capture_output=True,timeout=30)
                observed=proc.stdout.decode().splitlines()
                attempts.append(observed[:2])
                if j==0:assert observed==['7 3','planned-extension','False','480'],observed
                if j==1:assert observed[-2:]==['True','480']
                if j==2:assert ast.literal_eval(observed[2])['GPU-A']['known_device_seconds']==240
                if j==3:assert b'unknown or self resume parent' in proc.stderr and len(observed)==2
                assert (proc.returncode!=0)==(j==3)
        else:
            generated=json.loads(launch(lab+'exercise_packets.py','--output','five-packets',stdlib=True).stdout)
            assert generated['saved']==scores['anchor']
            for v in scores['variants']:
                k=v['variant']
                assert generated['results'][k]==v['check'],k
                assert len(read(work/'five-packets'/k/'manifest.json')['files'])==v['listed']
                assert v['check']['accepted']==(k=='unaltered')
            for second in range(150,181):
                r=json.loads(launch(lab+'vary_release.py','--second',str(second),stdlib=True).stdout)
                assert r==scores['samples'][second-150]
                for kind in ['release_confirmed','last_observation']:
                    row=r[kind]
                    assert row['gpu_a']['known_device_seconds']==420+2*(second-120)
                    assert row['gpu_a']['complete_for_observed_segments']==(kind=='release_confirmed')
                    assert row['union_seconds']==240+max(0,second-160)
        assert all(digest(work/k)==v for k,v in hashes.items())
    assert not work.exists()
extras=dict(pin=pin,archives=archives,assets={},scores=scores,checks=10,attempts=attempts,anchor=checked,states=62,model_runs=0,released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
