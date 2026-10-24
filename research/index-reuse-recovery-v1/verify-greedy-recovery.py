"""Verify the already completed greedy runs; do not rerun generation."""
from pathlib import Path
import sys,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/149-index-reuse';sys.path.insert(0,str(L))
import torch,checkpoint,generation,runtime_data
torch.set_num_threads(2);torch.set_default_dtype(torch.float32);torch.use_deterministic_algorithms(True)
for label in ['generate-greedy-pause7-v1','generate-greedy-resume7-v1']:assert json.loads((D/(label+'.status.json')).read_bytes())['exit_code']==0
a=checkpoint.load(L/'generate-greedy-v1/checkpoint.pt','generation149-v1');b=checkpoint.load(L/'generate-greedy-resume7-v1/checkpoint.pt','generation149-v1');p=checkpoint.load(L/'generate-greedy-pause7-v1/checkpoint.pt','generation149-v1');rows,_=runtime_data.public(L/'data-v1');selected=generation.select(rows,a['settings'])
for x in [a,b,p]:generation.validate_generation(x,selected)
assert p['total_output_tokens']==7 and checkpoint.payload_sha(a)==checkpoint.payload_sha(b);assert (L/'generate-greedy-v1/outputs.jsonl').read_bytes()==(L/'generate-greedy-resume7-v1/outputs.jsonl').read_bytes()
result={'passed':True,'pause_tokens':7,'complete_payload_exact':True,'output_bytes_exact':True,'requests':a['cursor'],'tokens':a['total_output_tokens'],'payload_sha256':a['payload_sha256'],'checker_neural_forward_calls':0,'original_orchestrator_exit':1,'original_failure':'Both child CLI runs completed0; final parent verifier imported torch under -S and failed. This checker uses existing states under normal environment; no generation rerun.'}
with (D/'greedy-recovery-v2.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2);f.write('\n')
print({'passed':True,'requests':a['cursor'],'tokens':a['total_output_tokens'],'payload_sha256':a['payload_sha256']})
