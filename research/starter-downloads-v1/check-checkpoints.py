"""Run the extracted reader script in the supplied environment with verified cached model files."""
from hashlib import sha256
import json
from pathlib import Path
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
python=Path(sys.argv[1]).resolve()
cache=Path(sys.argv[2]).resolve()
archive=Path(sys.argv[3]).resolve()
output_dir=Path(sys.argv[4]).resolve() if len(sys.argv)>4 else HERE
output_dir.mkdir(parents=True,exist_ok=True)
assert sha256(archive.read_bytes()).hexdigest()==json.loads((HERE/'replay.json').read_bytes())['sha256']
for entry in json.loads((HERE/'checkpoint-files.json').read_bytes()):
    f=cache/'models--EleutherAI--pythia-70m/snapshots'/entry['revision']/entry['name']
    h=sha256()
    with f.open('rb') as stream:
        while chunk:=stream.read(1024*1024): h.update(chunk)
    assert h.hexdigest()==entry['sha256'] and f.stat().st_size==entry['bytes']
with TemporaryDirectory(prefix='starter-four-model-') as tmp, ZipFile(archive) as z:
    z.extractall(tmp)
    cwd=Path(tmp)/'first-four-labs'
    lab=cwd/'labs/03-checkpoint-observer'
    output=cwd/'replayed.json'
    reference=json.loads((lab/'results/reference-cpu.json').read_bytes())
    env={**os.environ,'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1'}
    subprocess.run([str(python),'-B','-X','utf8',str(lab/'observe.py'),'--offline','--cache-dir',str(cache),'--output',str(output)],
                   cwd=cwd,env=env,check=True)
    raw=output.read_bytes()
    got=json.loads(raw)
for k in ('model','tokenizer_revision','data_sha256','script_sha256','protocol','requested_steps','complete'):
    assert got[k]==reference[k],k
assert got['complete']
rows=[]
for c,r in zip(got['checkpoints'],reference['checkpoints'],strict=True):
    for k in ('step','revision','parameters','loading_info'): assert c[k]==r[k]
    for cur,old in zip(c['examples'],r['examples'],strict=True):
        for k in ('id','language','text','prompt','input_token_ids','scored_tokens'):
            assert cur[k]==old[k],k
        rows.append(dict(step=c['step'],id=cur['id'],targets=cur['scored_tokens'],
                         recorded_nll=old['mean_nll'],replayed_nll=cur['mean_nll'],
                         abs_error=abs(cur['mean_nll']-old['mean_nll']),
                         all_generated_ids_match=cur['continuation_token_ids']==old['continuation_token_ids']))
report=dict(runtime=got['runtime'],reference_runtime=reference['runtime'],cases=rows,
            checkpoints=len(got['checkpoints']),matching_continuations=sum(r['all_generated_ids_match'] for r in rows),
            max_nll_error=max(r['abs_error'] for r in rows),archive_sha256=sha256(archive.read_bytes()).hexdigest())
(output_dir/'checkpoint-replay.json').write_bytes(raw)
(output_dir/'checkpoint-comparison.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print({k:v for k,v in report.items() if k!='cases'})
