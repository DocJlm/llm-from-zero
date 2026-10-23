from pathlib import Path
import json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;sys.path.insert(0,str(R/'labs/144-proof-population/neural'))
import checkpointing as cp
root=R/'tmp/proof144-neural-v2';full=cp.load(root/'g3/checkpoint.pt');resumed=cp.load(root/'resumed/checkpoint.pt');assert full['sha256']==resumed['sha256'];assert full['payload']['trace']==resumed['payload']['trace']
result={'passed':True,'comparison':'3 updates continuously vs1+2 resumed','payload_sha256':full['sha256'],'weights_sha256':cp.state_hash(full['payload']['weights']),'optimizer_sha256':cp.state_hash(full['payload']['optimizer']),'RNG_sha256':cp.state_hash(full['payload']['rngs']),'optimizer_updates':full['payload']['step'],'attempts':full['payload']['attempt'],'trace_equal':True,'scope':'Exact fp32 single-process CPU state; no GPU/process equivalence claim'}
with (D/'recovery-check.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2);f.write('\n')
print(result)
