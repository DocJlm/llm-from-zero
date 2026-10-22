from pathlib import Path
from fractions import Fraction as F
import argparse,hashlib,json,sys
if sys.flags.optimize:raise SystemExit('Run without -O')
ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);args=ap.parse_args();outdir=Path(args.out)
if outdir.exists():raise SystemExit('output already exists; no overwrite')
D=Path(__file__).resolve().parent;p=D/'training-design.json';c=json.loads(p.read_bytes());m=c['model'];r=c['RL'];v=c['evaluation'];d=m['width'];vocab=len(c['vocabulary'])
assert vocab==len(set(c['vocabulary']))==20
assert sum(c['worlds'][k] for k in ['SFT','RL','validation','test'])==5050==sum(100-a for a in range(100))
parameters=m['layers']*(4*d*d+2*d*m['FFN_width']+2*d)+2*vocab*d+d;assert parameters==398976
updates=r['accepted_rollout_batches']*(r['groups_per_rollout']//r['groups_per_update'])*r['epochs_per_rollout'];assert updates==9600
positions=sum(s['batches']*r['groups_per_rollout']*r['responses_per_group']*(r['prompt_tokens']+s['max_response']) for s in r['length_stages']);assert positions==2457600
valpasses=r['accepted_rollout_batches']//v['every_rollouts']+1;valcount=valpasses*c['worlds']['validation']*v['validation_responses_per_world'];testcount=c['worlds']['test']*v['test_responses_per_world'];assert valcount==26260 and testcount==8080
distributed=[]
# Independent rational group gradients test DDP averaging and accumulation scaling.
gradients=[F(-3,5),F(1,3),F(2,7),F(-5,9),F(11,13),F(7,4),F(-1,11),F(9,17)];reference=sum(gradients)/8
for plan in c['distributed']:
 w=plan['world_size'];micro=plan['micro_groups_per_rank'];acc=plan['accumulation'];assert w*micro*acc==8
 local=[]
 for rank in range(w):
  subtotal=F(0)
  for a in range(acc):
   start=(a*w+rank)*micro;subtotal+=sum(gradients[start:start+micro])*F(w,8)
  local.append(subtotal)
 observed=sum(local)/w;assert observed==reference
 distributed.append({**plan,'expected_mean':str(reference),'averaged_gradient':str(observed)})
report={'passed':True,'status':'design_estimate_not_training','parameters':parameters,'FP32_weights_grad_Adam_bytes':16*parameters,'decode_KV_example_bytes':2*2*32*40*128*4,'one_attention_matrix_example_bytes':32*4*40*40*4,'planned_RL_runs':len(c['seeds'])*len(c['methods']),'planned_SFT_runs':len(c['seeds']),'updates_per_RL_run':updates,'accepted_rollout_responses_per_run':600*16*8,'accepted_input_position_upper_bound_per_run':positions,'optimization_input_position_upper_bound_per_run':positions*r['epochs_per_rollout'],'validation_responses_per_run':valcount,'validation_input_position_upper_bound_per_run':valcount*40,'test_responses_per_run':testcount,'test_input_position_upper_bound_per_run':testcount*40,'SFT_input_position_upper_bound_per_run':1000*64*40,'extra_filtered_rollouts_included':False,'distributed_exact_arithmetic':distributed,'actual_distributed_runs':0,'training_updates':0,'config_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
outdir.mkdir(parents=True);out=outdir/'resource-estimates.json';out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(report,ensure_ascii=False))
