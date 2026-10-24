"""Original, non-neural teaching checks. No upstream runtime code is executed."""
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as Q
import json,hashlib,math,argparse
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-primary-v1'
parser=argparse.ArgumentParser();parser.add_argument('--output',default='teaching-arithmetic-v1.json');args=parser.parse_args()
out=D/args.output
assert not out.exists(),out
checks=[]
def check(name,condition):
    assert condition,name
    checks.append(name)
def mean(xs):return sum(xs)/len(xs)
def load(p):return json.loads((C/p).read_bytes())
def frac(x):return {'exact':str(x),'decimal':float(x)}
groups={}
# 1. A hierarchical average is not the same as pooling unequal groups.
weights=list(map(lambda x:F(x,100),[5,20,5,10,20,10,20]))
check('table2_seven_weights_total_90_percent',sum(weights)==F(9,10))
toy_rates=[F(4,5)]*7
raw=sum(w*r for w,r in zip(weights,toy_rates));renorm=raw/sum(weights)
check('same_80_percent_categories_give_72_raw',raw==F(18,25))
check('renormalized_seven_category_example_is_80',renorm==F(4,5))
toy_categories=[[F(1)],[F(0)]*9]
hier=mean([mean(x) for x in toy_categories]);flat=mean(sum(toy_categories,[]))
check('hierarchical_counterexample_50_vs_10',hier==F(1,2) and flat==F(1,10))
check('paper_p14_example_79',sum(x*y for x,y in zip(map(F,['.3','.5','.2']),map(F,['.7','.8','.9'])))==F(79,100))
groups['category_weights']={'scope':'First weights are transcribed from DiT Table2. Scores are original counterexamples, not observed model results.','sum':frac(sum(weights)),'toy_same_rate_raw':frac(raw),'toy_same_rate_renormalized':frac(renorm),'toy_hierarchical':frac(hier),'toy_flat':frac(flat),'unresolved':'Original external-test renormalization and combination of four dimensions into overall are not specified sufficiently to reconstruct the reported 59%.'}
# 2. A four-way human comparison retains ties; net pp and conditional win differ.
gsb_inputs={
'image21_vs_seedream3':['22.20','23.56','35.62','18.62'],
'image21_vs_qwenimage':['33.48','30.59','18.02','17.90'],
'image30_vs_nanobanana':['23.00','20.36','40.81','15.83'],
'image30_vs_seedream4':['20.01','18.84','39.30','21.85']}
gsb={}
for name,values in gsb_inputs.items():
    w,l,tg,tb=map(Q,values);total=w+l+tg+tb
    check(name+'_display_total_rounding',abs(total-Q(100))<=Q('.01'))
    net=w-l;conditional=w/(w+l)*100
    check(name+'_net_is_not_win_rate',net!=w and net!=conditional)
    gsb[name]={'better_percent':str(w),'worse_percent':str(l),'equally_good_percent':str(tg),'equally_poor_percent':str(tb),'display_total_percent':str(total),'net_percentage_points':str(net),'conditional_win_percent_derived_from_rounded_values':str(conditional)}
check('net_image21_seedream3_minus_1_36',gsb['image21_vs_seedream3']['net_percentage_points']=='-1.36')
check('net_image21_qwen_2_89',gsb['image21_vs_qwenimage']['net_percentage_points']=='2.89')
check('net_image30_nano_2_64',gsb['image30_vs_nanobanana']['net_percentage_points']=='2.64')
check('net_image30_seedream4_1_17',gsb['image30_vs_seedream4']['net_percentage_points']=='1.17')
groups['gsb']={'scope':'Arithmetic on author-displayed percentages. Not an independent evaluation or a reconstructed vote file.','rows':gsb,'instruct_net_pp_separate_population':{'nano_pro':[-1.43,-2.60],'seedream45':[7.13,10.48],'qwen_edit_2511':[23.59,34.71]},'intervals':'No paired vote-level observations; no confidence intervals invented.'}
# 3. Two images with unequal checkpoint counts.
points=[{'passed':1,'total':1},{'passed':0,'total':9}]
macro=mean([F(x['passed'],x['total']) for x in points]);micro=F(sum(x['passed'] for x in points),sum(x['total'] for x in points))
check('SSAE_toy_macro_50_micro_10',macro==F(1,2) and micro==F(1,10))
groups['ssae_denominators']={'scope':'Original two-image fixture, not the author 500-prompt/3500-point dataset.','images':points,'mean_per_image':frac(macro),'global_per_point':frac(micro)}
# 4. Latent positions, scalar counts and assumed payload bytes.
base=load('hf/HunyuanImage-2.1/vae/vae_2_1/config.json')
ref=load('hf/HunyuanImage-2.1/vae/vae_refiner/config.json')
im3=load('hf/HunyuanImage-3.0/config.json')
vae_inputs=[('image21_base',base['ffactor_spatial'],base['latent_channels'],base['scaling_factor']),('image21_refiner',ref['spatial_compression_ratio'],ref['latent_channels'],ref['scaling_factor']),('image30',im3['vae']['ffactor_spatial'],im3['vae']['latent_channels'],im3['vae']['scaling_factor'])]
vae=[]
rgb_bytes=2048*2048*3
for name,s,c,scale in vae_inputs:
    h=w=2048//s;positions=h*w;scalars=positions*c;latent_bytes=scalars*2
    check(name+'_exact_spatial_divisibility',2048%s==0)
    check(name+'_spatial_vs_scalar_not_equal',positions!=scalars)
    vae.append({'name':name,'image_hw':[2048,2048],'latent_hw':[h,w],'channels':c,'spatial_positions':positions,'scalars':scalars,'assumed_fp16_payload_bytes':latent_bytes,'assumed_RGB_uint8_to_latent_payload_ratio':frac(F(rgb_bytes,latent_bytes)),'scale':scale})
check('base_positions4096_scalars262144',vae[0]['spatial_positions']==4096 and vae[0]['scalars']==262144)
check('refiner_positions16384_scalars524288',vae[1]['spatial_positions']==16384 and vae[1]['scalars']==524288)
check('same_geometry_different_scale',vae[1]['scalars']==vae[2]['scalars'] and vae[1]['scale']!=vae[2]['scale'])
groups['vae_shapes']={'scope':'One static 2048-square image, no batch/time padding, assumed 2 bytes per latent scalar. No encoding/decoding or memory measurement.','rows':vae,'unknown':'Transformer patch size, runtime layout, reconstruction quality and peak memory are separate; no latent compatibility inferred.'}
# 5. README ratio names are labels, pixel counts are exact.
ratio_rows=[]
for label,w,h in [('16:9',2560,1536),('4:3',2304,1792),('1:1',2048,2048),('3:4',1792,2304),('9:16',1536,2560)]:
    nominal=F(*map(int,label.split(':')));actual=F(w,h);ratio_rows.append({'label':label,'width':w,'height':h,'exact_ratio':str(actual),'nominal_equals_exact':nominal==actual})
check('only_square_label_is_exact',sum(x['nominal_equals_exact'] for x in ratio_rows)==1)
check('landscape_16_9_label_is_5_3',ratio_rows[0]['exact_ratio']=='5/3')
groups['ratio_labels']=ratio_rows
# 6. Centered interpolation follows the paper one-based coordinate convention.
def centered(h,w,S):
    assert h>=w>0
    return ([F(S,2)+F(S,h)*(i-F(h,2)) for i in range(1,h+1)],
            [F(S,2)+F(S,h)*(j-F(w,2)) for j in range(1,w+1)])
ys,xs=centered(4,2,8)
check('CIP_long_axis_2_4_6_8',ys==list(map(F,[2,4,6,8])))
check('CIP_short_axis_4_6',xs==list(map(F,[4,6])))
check('CIP_common_spacing',ys[1]-ys[0]==xs[1]-xs[0]==2)
check('CIP_not_separate_axis_stretch',xs!=[F(4),F(8)])
check('CIP_square_axes_identical',centered(4,4,8)[0]==centered(4,4,8)[1])
groups['centered_coordinates']={'scope':'DiT paper Eq2 using its one-based index, h>=w. Not yet compared with current repository indexing.','h':4,'w':2,'S':8,'long_axis':[str(x) for x in ys],'short_axis':[str(x) for x in xs],'separate_axis_stretch':[4,8],'index_caution':'A zero-based implementation requires an explicit offset conversion; do not silently compare arrays with different conventions.'}
# 7. Duplicated text coordinates preserve 1-D phase when pair frequencies match.
vec=[.2,-.3,.5,.7,-.1,.8,1.2,-.6];freqs=[1.,.1,.01,.001]
def rotate(v,positions):
    out=[]
    for i,(pos,freq) in enumerate(zip(positions,freqs)):
        a,b=v[2*i:2*i+2];ang=pos*freq
        out.extend([a*math.cos(ang)-b*math.sin(ang),a*math.sin(ang)+b*math.cos(ang)])
    return out
for t in [0,1,7,31]:
    one=rotate(vec,[t]*4);two=rotate(vec,([t,t]*2))
    check(f'text_2D_diagonal_phase_at_{t}',one==two)
image_xy=(3,6);check('image_non_diagonal_changes_phase',rotate(vec,[image_xy[i%2] for i in range(4)])!=rotate(vec,[3]*4))
groups['text_rope_compatibility']={'scope':'Original four-pair scalar rotation example; equal per-pair frequencies and duplicated text coordinate are assumptions. No author kernel, interleaving implementation or trained output tested.','text_positions_checked':[0,1,7,31],'image_xy':[3,6],'same_coordinate_text_preserved':True}
# 8. Illustrative block mask makes the old Gen hole visible.
tokens=['Text0','Gen1.a','Gen1.b','Cond1.a','Cond1.b','Text1','Gen2.a','Gen2.b']
blocks=[0,1,1,2,2,3,4,4];kinds=['Text','Gen','Gen','Cond','Cond','Text','Gen','Gen']
mask=[]
for q in range(len(tokens)):
    mask.append([int(blocks[k]<=blocks[q] and not(kinds[k]=='Gen' and blocks[k]<blocks[q])) for k in range(len(tokens))])
check('Gen1_block_bidirectional',mask[1][2]==mask[2][1]==1)
check('later_text_cannot_read_old_noised_Gen',mask[5][1:3]==[0,0])
check('later_text_reads_clean_Cond',mask[5][3:5]==[1,1])
check('Gen2_reads_Cond_but_not_Gen1',mask[6][1:5]==[0,0,1,1])
check('no_future_block_attention',all(not mask[q][k] for q in range(8) for k in range(8) if blocks[k]>blocks[q]))
groups['training_hole_mask']={'scope':'Original illustrative eight-slot block model based on the paper diagram. Control tokens, padding, packed samples, actual Cond masks and KV cache are not implemented here. Not author-runtime verification.','tokens':tokens,'allow_1_block_0':mask}
# 9. Normalize each modality before comparing experts.
def preferences(v,t):
    sv,st=sum(v),sum(t);assert sv and st
    out=[]
    for a,b in zip(v,t):
        pv,pt=F(a,sv),F(b,st);out.append(None if pv+pt==0 else pv/(pv+pt))
    return out
v=[10,90,0];t=[100,900,0];pref=preferences(v,t);raw=F(v[0],v[0]+t[0])
check('identical_modality_distributions_are_balanced',pref==[F(1,2),F(1,2),None])
check('raw_counts_false_language_preference',raw==F(1,11) and raw!=pref[0])
check('modality_scaling_invariance',preferences([x*7 for x in v],t)==pref)
check('unequal_normalized_distribution',preferences([80,20],[20,80])==[F(4,5),F(1,5)])
groups['expert_preference']={'scope':'Original count fixture explaining the paper normalization. No real router observations.','image_counts':v,'text_counts':t,'normalized_preference':[None if x is None else frac(x) for x in pref],'raw_first_expert':frac(raw),'undefined_zero_zero':'null, not 0.5 or 0','KL':'Direction and smoothing/zero convention in the paper are unspecified; not reconstructed.'}
# 10. Fewer active parameters, fewer steps and a smaller stored model differ.
names=['HunyuanImage-3.0','HunyuanImage-3.0-Instruct','HunyuanImage-3.0-Instruct-Distil']
ids=[];gens=[]
for name in names:
    cfg=load(f'hf/{name}/config.json');g=load(f'hf/{name}/generation_config.json');gens.append(g)
    ids.append({k:cfg[k] for k in ['hidden_size','num_hidden_layers','num_experts','moe_topk','num_shared_expert']})
check('all_three_same_core_dimensions',ids[0]==ids[1]==ids[2])
distil=load('hf/HunyuanImage-3.0-Instruct-Distil/config.json')
check('distil_flags_not_parameter_pruning',distil['use_meanflow'] and distil['cfg_distilled'] and distil['num_experts']==64)
check('steps_50_50_8',[g['diff_infer_steps'] for g in gens]==[50,50,8])
weight_bytes=20_000_000_000*2;gib=F(weight_bytes,2**30)
check('20B_two_byte_payload_exceeds_24GiB',gib>24)
check('80_to_20_is_75_percent_parameters',(F(80)-20)/80==F(3,4))
check('step_ratio_50_over8_is_6_25',F(50,8)==F(25,4))
groups['resources_and_steps']={'scope':'Config comparison and hypothetical dense payload arithmetic, not loading weights or measuring latency.','core_dimensions':ids[0],'steps':[g['diff_infer_steps'] for g in gens],'step_count_ratio':frac(F(50,8)),'20B_at_2_bytes':{'bytes':weight_bytes,'decimal_GB':40,'GiB':frac(gib)},'pruning_parameter_reduction':frac(F(3,4)),'caution':'A 24GB claim needs quantization/offload or other deployment details; this bound does not refute an optimized pruned path. Active 13B is not the whole 80B checkpoint.'}
source_paths=['papers/dit-v1.pdf','papers/image30-v3.pdf','image21/README.md','image21/assets/gsb.png','image30/assets/gsb_instruct.png']+[f'hf/{n}/{f}' for n in names for f in ['config.json','generation_config.json']]+['hf/HunyuanImage-2.1/vae/vae_2_1/config.json','hf/HunyuanImage-2.1/vae/vae_refiner/config.json']
result={'passed':True,'groups':groups,'checks':checks,'check_count':len(checks),'source_hashes':{p:hashlib.sha256((C/p).read_bytes()).hexdigest() for p in source_paths},'neural_forwards':0,'backward_calls':0,'optimizer_steps':0,'GPU':0,'weights':0,'new_dependencies':0,'upstream_code_executed':False,'runtime_equivalence_claim':False}
with out.open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'groups':len(groups),'checks':len(checks),'result':out.name,'neural_forwards':0},ensure_ascii=False))
