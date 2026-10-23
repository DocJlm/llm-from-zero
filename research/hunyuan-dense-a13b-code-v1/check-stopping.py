from pathlib import Path
import json,shutil,hashlib
import torch
from transformers.generation.stopping_criteria import EosTokenCriteria
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-dense-a13b-code-v1';P=R/'.references/hunyuan-dense-a13b-intake-v1';rows=[];n=0
for p in sorted(P.glob('hf*/**/generation_config.json')):
 config=json.loads(p.read_bytes());ids=config['eos_token_id'];ids=ids if isinstance(ids,list) else [ids];inputs=torch.tensor([[2,0]]+[[0,x] for x in ids]);result=EosTokenCriteria(ids)(inputs,None);assert result.tolist()==[False]+[True]*len(ids);n+=len(inputs);rows.append({'snapshot':p.parent.relative_to(P).as_posix(),'generation_EOS':ids,'stop_result':result.tolist(),'input_tokens':inputs.tolist(),'scope':'Stopping criterion on fixed IDs only, not model generate'})
assert len(rows)==14 and n==36
source=R/'.venv-dense/Lib/site-packages/transformers/generation/stopping_criteria.py';target=C/'transformers4.57.3/generation/stopping_criteria.py';target.parent.mkdir(parents=True,exist_ok=True);assert not target.exists();shutil.copyfile(source,target)
cache=R/'.venv-dense/Lib/site-packages/transformers/cache_utils.py';copy=C/'transformers4.57.3/cache_utils.py';assert not copy.exists();shutil.copyfile(cache,copy)
result={'passed':True,'snapshots':14,'fixed_sequences':n,'rows':rows,'actual_read_source':{'path':target.relative_to(R).as_posix(),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'actual_lines':[452,474]},'cache_source_read':{'path':copy.relative_to(R).as_posix(),'sha256':hashlib.sha256(copy.read_bytes()).hexdigest(),'actual_lines':[910,1031]},'model_generation_calls':0,'backward':0}
with (D/'stopping-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'fixed_sequences':n,'snapshots':14})
