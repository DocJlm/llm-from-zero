from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/17-independent-research/assistant-research-project.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')


import sys,subprocess,os,platform
from tempfile import TemporaryDirectory
from part11_proof import *
from io import BytesIO
from zipfile import ZipFile
pin='ca507382ea60004bb74b6782736e2534a5a27a2c'
packages=["docs/public/labs/123-assistant-research/assistant-research-v1.zip","docs/public/labs/paragraph-coverage/paragraph-coverage.zip"]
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

from collections import Counter
from importlib.metadata import version
from itertools import product
lab='labs/123-assistant-research/'
source=read(ROOT/'docs/.vitepress/theme/data/assistant-research-examples.json')
audit=read(HERE/'part17-lab123-audit.json')
with TemporaryDirectory(dir=ROOT/'tmp',prefix='ar163-') as temp:
    work=Path(temp).resolve()
    hashes=extract(0,work,2091)
    listing=read(work/'MANIFEST.json')['files']
    assert {x['path']:x['sha256'] for x in listing}=={k:v for k,v in hashes.items() if k!='MANIFEST.json'}
    assert all((work/e['path']).stat().st_size==e['bytes'] for e in listing)
    folder=lab+'results/my-reader-check'
    cli=[lab+'reader_check_v1.py','--output',folder]
    assert 'python -B -X utf8 '+' '.join(cli) in page
    out=json.loads(launch(*cli).stdout)
    control=read(work/folder/'report.json')
    assert control['passed'] and out['worker_processes']==len(control['commands'])==5
    assert control['prepared_and_retrieval_unchanged']
    assert control['actual_model_forward_calls']==control['tokenization_calls']==control['ASR_calls']==0
    assert all(v['writer_pid']!=v['observer_pid'] and v['saved_review_state']=='unreviewed' for v in control['pairs'])
    assert {v['policy'] for v in control['pairs']}=={'atomic','adjacent'}
    assert all(digest(work/k)==v for k,v in hashes.items())
    pairs=[{k:v[k] for k in ['policy','candidate_sha256','original_packet_sha256','saved_review_state']} for v in control['pairs']]
assert not work.exists()
with TemporaryDirectory(dir=ROOT/'tmp',prefix='paragraph-') as temp:
    work=Path(temp).resolve()
    files=extract(1,work,6,True)
    assert files[lab+'paragraphs.json']==audit['fixture']
    assert read(work/lab/'paragraphs.json')['archive']==audit['execution']['zip']!=archives[0]['sha256']
    def exercise(*args):
        return json.loads(launch(lab+'track_paragraphs.py',*args,stdlib=True).stdout)
    tables={s:exercise('--split',s) for s in ['all','development','confirmation']}
    for table in audit['tables']:
        assert tables[table['split']][table['policy']]=={k:v for k,v in table.items() if k not in ('split','policy')}
    paragraph=exercise('--paragraph','p01a:r2:c2')
    uses={k:v['uses'] for k,v in paragraph.items()}
    cases=[]
    for q in source['questions']:
        name=q['question_id']
        fresh=exercise('--question',name)
        for policy in ('atomic','adjacent'):
            frozen=q['policies'][policy]
            evidence=frozen['source']
            assert evidence['sha256']==hashes[evidence['path']]
            steps=fresh[policy]['steps']
            assert len(steps)==len(frozen['decisions'])==6
            before,rows=[],[]
            for i in range(7):
                if i:
                    step=steps[i-1]
                    assert {k:step[k] for k in frozen['decisions'][i-1]}==frozen['decisions'][i-1]
                    if step['status']=='retained':before+=step['fresh']
                size=sum(len(source['paragraphs'][k].encode()) for k in before)
                assert len(set(before))==len(before)<=8 and size<=1200
                rows.append([len(before),size,len(set(before)&set(frozen['metric']['required_ids']))])
            assert before==frozen['retained_ids']
            cases.append([name,policy,rows])
    assert all(digest(work/k)==v for k,v in files.items())
assert not work.exists()
ledger=source['states']
assert len({r['job_id'] for r in ledger})==len(ledger)==936
assert Counter(r['state'] for r in ledger)==dict(accepted=2,failed=2,not_attempted=932)
assert sum(a['actual_launch_recorded'] for r in ledger for a in r['attempts'])==6
filters=[]
for profile,state in product(['all']+sorted(set(r['profile'] for r in ledger)),['all','accepted','failed','not_attempted','rank_busy']):
    rows=[r for r in ledger if profile in ('all',r['profile']) and state in ('all',r['state'])]
    filters.append([profile,state,len(rows),rows[0]['job_id'] if rows else None])
scores=dict(tables=tables,uses=uses,filters=filters)
extras=dict(pin=pin,archives=archives,assets={},scores=scores,controls=pairs,processes=5,model_calls=0,
            libraries={k:version(k) for k in ('pillow','jsonschema')},released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
