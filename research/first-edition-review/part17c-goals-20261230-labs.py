from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/17-independent-research/reproducing-a-specific-claim.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')


import sys,subprocess,os,platform
from tempfile import TemporaryDirectory
from part11_proof import *
from io import BytesIO
from zipfile import ZipFile
pin='1e4ad5cdbb73a65e10fc12b83f3a797fb9e1120c'
packages=["docs/public/labs/117-replication-target/replication-target-v1.zip","docs/public/labs/linear-directions/linear-directions.zip"]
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

lab='labs/117-replication-target/'
evidence='research/first-edition-review/part17-lab117/challenge.json'
source=ROOT/'.references/lab117-reader-validation-v1'
license_hash='c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383'
cases=read(ROOT/'docs/.vitepress/theme/data/replication-target-examples.json')
probe=read(ROOT/'docs/.vitepress/theme/data/replication-null-direction.json')
summary=[]
for i in range(2):
    with TemporaryDirectory(dir=ROOT/'tmp',prefix='linear157-') as folder:
        work=Path(folder).resolve()
        hashes=extract(i,work,[12,10][i],strip=bool(i))
        proto=read(work/lab/'protocol-v1.json')
        local=(source/'layers.py').is_file() and (source/'LICENSE.md').is_file()
        if not local:
            launch(lab+'fetch_source_v1.py','--output-dir','.references/lab117-reader-v1')
        upstream=source if local else work/'.references/lab117-reader-v1'
        assert digest(upstream/'layers.py')==proto['source']['sha256'] and digest(upstream/'LICENSE.md')==license_hash
        args=[lab+'replicate_v1.py','--layers',str(upstream/'layers.py'),'--output',lab+'results/my-first-run']
        if i==0:
            tests=launch(lab+'test_contract_v1.py',stdlib=True)
            assert b'Ran 6 tests' in tests.stderr and b'OK' in tests.stderr
            ref=lab+'results/reference-v1/execution/report.json'
            assert all(hashes[v['path']]==v['sha256'] for v in cases['sources'])
        else:
            args+=['--fixture',lab+'probe-null-direction.json']
            ref=evidence
            assert hashes[ref]==probe['report_sha256'] and read(work/lab/'probe-null-direction.json')==probe['fixture']
        info=json.loads(launch(*args).stdout)
        assert info['passed'] and info['cases']==9 and info['states']==45 and info['upstream_linear_executed'] and not info['paper_training_reproduced']
        old=read(work/ref)
        new=read(work/args[4]/'report.json')
        assert new['runtime']['matches_declared_torch_version'] and new['runtime']['torch']==proto['runtime']['torch']=='2.9.1+cpu'
        assert new['cases']==old['cases']
        if i==0:assert new['cases']==cases['cases']
        else:
            # The sensitivity panel displays only the initial forward. The full report was compared above.
            preview=[dict(v,states=v['states'][:1]) for v in new['cases'] if v['dtype']=='float64' and not v['fan_in_fan_out'] and v['merge_weights']]
            assert len(preview)==2 and all(v in preview for v in probe['cases']) and len(probe['cases'])==2
            def rows(path):
                return launch(lab+'inspect_rows.py','--report',path,stdlib=True).stdout.decode('utf8').splitlines()
            table=rows(ref)
            assert rows(args[4]+'/report.json')==table and len(table)==57
            observed=[r for r in table if 'missing=' in r]
            assert sum('missing=001' in r and 'double=001' in r for r in observed)==40
            assert sum('missing=000' in r and 'double=000' in r for r in observed)==5
            assert 'missing=001' in page
        for v in new['cases']:
            assert [t['operation'] for t in v['states']]==proto['operations'] and v['passed']
            assert all(r['passed'] and r['torch_assert_close_passed'] for r in v['states'])
        summary.append(dict(package=i,source=proto['source']['sha256'],license=license_hash,via_cache=local,
                            python=platform.python_version(),torch=new['runtime']['torch'],cases=info['cases'],
                            states=info['states'],saved=hashes[ref],exact=True,training=False))
        assert all(digest(work/k)==v for k,v in hashes.items())
    assert not work.exists()
scores=dict(challenge=probe)
extras=dict(pin=pin,archives=archives,assets={},scores=scores,tests=6,replays=summary,released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
