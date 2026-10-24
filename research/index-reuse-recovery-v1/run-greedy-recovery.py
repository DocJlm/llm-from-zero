from pathlib import Path
import subprocess,json,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/149-index-reuse';python=R/'.venv-resolution/Scripts/python.exe'
base=[str(python),'-B','-X','utf8',str(L/'generate.py'),'--data',str(L/'data-v1'),'--checkpoint',str(L/'train-full-v1/checkpoint.pt'),'--max-tokens','128']
for name,extra in [('generate-greedy-pause7-v1',['--stop-after-tokens','7']),('generate-greedy-resume7-v1',['--resume',str(L/'generate-greedy-pause7-v1/checkpoint.pt')])]:
 start=time.monotonic();cmd=base+['--out',str(L/name)]+extra
 with (D/(name+'.log')).open('x',encoding='utf8') as f:p=subprocess.run(cmd,cwd=R,stdout=f,stderr=subprocess.STDOUT,text=True,encoding='utf8')
 with (D/(name+'.status.json')).open('x',encoding='utf8') as f:json.dump({'command':cmd,'exit_code':p.returncode,'seconds':time.monotonic()-start},f,ensure_ascii=False,indent=2);f.write('\n')
 assert p.returncode==0,name;print({'completed':name},flush=True)
import sys
sys.path.insert(0,str(L));import torch,checkpoint,generation,runtime_data
torch.set_num_threads(2);torch.set_default_dtype(torch.float32);torch.use_deterministic_algorithms(True)
a=checkpoint.load(L/'generate-greedy-v1/checkpoint.pt','generation149-v1');b=checkpoint.load(L/'generate-greedy-resume7-v1/checkpoint.pt','generation149-v1');rows,_=runtime_data.public(L/'data-v1');selected=generation.select(rows,a['settings']);generation.validate_generation(a,selected);generation.validate_generation(b,selected);assert checkpoint.payload_sha(a)==checkpoint.payload_sha(b);assert (L/'generate-greedy-v1/outputs.jsonl').read_bytes()==(L/'generate-greedy-resume7-v1/outputs.jsonl').read_bytes()
with (D/'greedy-recovery-v1.json').open('x',encoding='utf8') as f:json.dump({'passed':True,'pause_tokens':7,'complete_payload_exact':True,'output_bytes_exact':True,'requests':a['cursor'],'tokens':a['total_output_tokens'],'payload_sha256':a['payload_sha256'],'checker_neural_forward_calls':0},f,indent=2);f.write('\n')
print({'passed':True,'requests':a['cursor'],'tokens':a['total_output_tokens']})
