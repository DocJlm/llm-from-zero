from pathlib import Path
import json,hashlib,itertools
from fractions import Fraction as F
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy4-primary-v1'
def read(p):return json.loads(p.read_bytes())
def save(n,o):
 with (D/n).open('x',encoding='utf8',newline='\n') as f:json.dump(o,f,ensure_ascii=False,indent=2);f.write('\n')
c=read(C/'hf/Hy4-preview/config.json');q=read(C/'hf/Hy4-preview-FP8/config.json')
assert set(c)==set(q)-{'quantization_config'} and all(c[k]==q[k] for k in c)
assert len(c['indexer_types'])==len(c['layer_types'])==len(c['mlp_layer_types'])==78
full=[i for i,k in enumerate(c['indexer_types']) if k=='full'];assert full==[0,1]+list(range(5,78,4));assert len(full)==21
donors=[];donor=None
for i,t in enumerate(c['indexer_types']):
 if t=='full':donor=i
 assert donor is not None and donor<=i;donors.append(donor)
assert c['qk_nope_head_dim']+c['qk_rope_head_dim']==c['qk_head_dim']==256
assert c['num_attention_heads']*c['qk_head_dim']==16384 and c['hidden_size']//c['num_attention_heads']==96
assert c['head_dim']==64 and c['v_head_dim']==256
exclude=q['quantization_config']['quantization']['exclude_modules'];assert len(exclude)==len(set(exclude))==339
perexpert=3*6144*2048;total_experts=77*257*perexpert;active_experts=77*9*perexpert
assert perexpert==37748736 and total_experts>746*10**9 and active_experts>26*10**9
resources=[]
for seq,batch,bytes_,tp in itertools.product([4096,32768,262144,1048576],[1,2],[2,4],[1,2,4,8]):
 total=seq*batch*(512+64)*78*bytes_
 independent=sum(seq*batch*(512+64)*bytes_ for _ in range(78));assert total==independent and total%tp==0
 resources.append({'sequence':seq,'batch':batch,'element_bytes':bytes_,'ideal_partition':tp,'main_KV_total_bytes_if_compressed_layout':total,'ideal_per_partition_bytes':total//tp})
assert F(1048576*576*78*2,1024**3)==F(351,4)
cuts=[]
for pp in [2,4,8]:
 boundaries=[78*i//pp for i in range(1,pp)];cuts.append({'PP':pp,'boundaries':boundaries,'shared_at_boundary_needs_incoming_indices_or_recomputed_F':[i for i in boundaries if c['indexer_types'][i]=='shared']})
save('architecture-arithmetic-v1.json',{'passed':True,'F_layers':full,'F_count':21,'S_count':57,'indexer_fraction':str(F(21,78)),'latest_F_donor_by_layer':donors,'main_MLA_shapes':{'H':6144,'Qcompressed':2048,'KVcompressed':512,'QKnope':192,'QKrope':64,'QK_per_head':256,'V_per_head':256,'heads':64,'flattened_Q':16384,'flattened_V':16384,'head_dim_metadata':64,'H_div_Q_not_adopted':96},'expert_parameter_subtotal':{'one_expert':perexpert,'all_77_MoE_experts':total_experts,'top8_plus_shared_in_77_layers':active_experts,'not_total_model_params':True,'no_iHC_gating_norm_or_MTP_formula_inferred':True},'FP8_excludes':len(exclude),'conditional_resources':resources,'conditional_resource_cases':len(resources),'KV_1M_BF16_GiB':87.75,'KV_warning':'Conditional compressed (latent512+rope64) per-layer layout; not actual allocation. No 21/78 factor on main KV; index cache, temporary memory, weights, MTP and training activations excluded. TP partition ideal only.','pipeline_boundaries':cuts,'no_model_execution':True})
table=read(D/'benchmarks-transcribed.json');rows=table['rows'];delta=[]
for r in rows:
 a=F(r['cells']['Hy3']);b=F(r['cells']['Hy4 preview']);assert b>a
 delta.append({'benchmark':r['benchmark'],'hy3':str(a),'hy4':str(b),'delta':str(b-a),'relative_delta':str((b-a)/a),'unit':'Elo points' if r['metric']=='Elo' else 'source score points, not automatic percentage points'})
assert len(delta)==46
blind=[]
for other,win,tie,loss in [('GLM5.3','46.8','12.8','40.4'),('KimiK3','51.2','7.9','40.9')]:
 assert sum(map(F,[win,tie,loss]))==100
 blind.append({'other':other,'win':win,'tie':tie,'loss':loss,'sum':100,'no_integer_counts_or_CI_inferred':True})
save('benchmark-arithmetic-v1.json',{'passed':True,'rows':len(rows),'columns':len(table['columns']),'hy4_larger_in_this_table':len(delta),'deltas':delta,'cross_metric_average':None,'reason':'Elo, pass@4, task scores and protocols differ; no single macro score manufactured','condition_notes':len(read(D/'benchmark-conditions.json')['notes']),'blind':blind,'blind_means':{'Hy4':'2.99/4','GLM5.3':'2.92/4','KimiK3':'2.94/4','expert_count':163,'task_count':203,'counts_are_not_independent_trials':True},'science_report_arithmetic':{'leakage_pp_change':str(F('4.8')-F('48.2')),'leakage_relative_reduction':str((F('48.2')-F('4.8'))/F('48.2')),'bound_increase':str(F('.41104')-F('.380799')),'relative_gap_to_conjecture':str((F('.41986')-F('.41104'))/F('.41986')),'not_proof_or_independent_reproduction':True},'no_quality_or_causal_claim':True})
print({'passed':True,'F':21,'S':57,'resources':len(resources),'benchmark_rows':46,'main_KV_conditional_GiB':87.75,'expert_subtotal':total_experts})
