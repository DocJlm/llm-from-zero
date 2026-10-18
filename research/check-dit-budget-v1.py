"""Integer/decimal arithmetic for DiT costs and protocol differences; never allocate models."""
from pathlib import Path
from datetime import datetime,timezone
from decimal import Decimal
from fractions import Fraction
import hashlib
import json
import math
import platform

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/dit-budget-check-v1.json'
assert not OUT.exists()
report={'started_at':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),
        'scope':'finite integer/decimal budgets, not profiler measurements or generated image scores',
        'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'checks':[],'model_instances':0,'training_updates':0,'gpu_used':False,'actual_cost_or_time':None}
def record(name,result):report['checks'].append({'name':name,'passed':True,'result':result})

def counts(d,L,p,I,C=4,K=1000,f=256):
    assert all(isinstance(x,int) and x>0 for x in [d,L,p,I,C,K,f]) and I%p==0
    T=(I//p)**2;O=2*C
    # Enumerate weight/bias shapes independently from the collapsed expression below.
    linear=lambda ni,no:ni*no+no
    block=linear(d,3*d)+linear(d,d)+linear(d,4*d)+linear(4*d,d)+linear(d,6*d)
    parts={'patch':linear(p*p*C,d),'time_mlp':linear(f,d)+linear(d,d),
           'class_table':(K+1)*d,'blocks':L*block,'final_modulation':linear(d,2*d),
           'output_head':linear(d,p*p*O)}
    total=sum(parts.values())
    closed=L*(18*d*d+15*d)+(p*p*C*d+d)+(f*d+d*d+2*d)+(K+1)*d+(2*d*d+2*d)+p*p*O*(d+1)
    assert total==closed
    mac={'patch':T*p*p*C*d,'time_mlp':f*d+d*d,
         'block_qkv':L*3*T*d*d,'block_qk':L*T*T*d,'block_av':L*T*T*d,
         'block_output':L*T*d*d,'block_mlp':L*8*T*d*d,
         'block_condition':L*6*d*d,'final_condition':2*d*d,'output_head':T*d*p*p*O}
    return {'depth':L,'hidden':d,'latent_side':I,'patch':p,'tokens':T,
            'trainable_params':total,'fixed_position_values':T*d,'parameter_parts':parts,
            'principal_macs':sum(mac.values()),'two_ops_per_mac_flops':2*sum(mac.values()),'mac_parts':mac}

try:
    tiny=counts(16,2,2,4,C=2,K=3)
    assert tiny['trainable_params']==15104 and tiny['fixed_position_values']==64 and tiny['principal_macs']==35072
    record('tiny_shape_arithmetic_matches_prior_observed_parameter_count',tiny)

    # Author table4 figures, not computed/measured by this project.
    author={'S':[(.36,153.60),(1.41,100.41),(6.06,68.40)],
            'B':[(1.42,122.74),(5.56,68.38),(23.01,43.47)],
            'L':[(5.01,118.87),(19.70,45.64),(80.71,23.33)],
            'XL':[(7.39,106.41),(29.05,43.01),(118.64,19.47)]}
    rows=[]
    for name,d,L in [('S',384,12),('B',768,12),('L',1024,24),('XL',1152,28)]:
        for p,(g,fid) in zip([8,4,2],author[name]):
            row=counts(d,L,p,32);row.update(name=f'DiT-{name}/{p}',
                author_reported_gflops=g,author_reported_fid50k_at_400k_no_guidance=fid,
                author_source='ICCV2023 supplementary table4, ft-MSE decoder; not our measurement')
            rows.append(row)
    xl2=next(r for r in rows if r['name']=='DiT-XL/2')
    assert xl2['trainable_params']==674834720 and xl2['principal_macs']==118621421568
    record('twelve_model_shape_budgets',{'rows':rows,'mac_convention':'one multiply-accumulate counts one MAC',
        'omitted_operations':['bias additions','normalization','nonlinearities','softmax','condition elementwise gates',
                              'position and timestep trigonometry','embedding lookup/memory traffic','VAE'],
        'paper_counting_caveat':'near agreement of G-MACs with reported Gflops is a cross-check, not proof of every author operator convention'})

    xl4=next(r for r in rows if r['name']=='DiT-XL/4')
    assert xl4['trainable_params']-xl2['trainable_params']==165984
    assert xl2['fixed_position_values']-xl4['fixed_position_values']==221184
    record('patch_size_affects_small_heads_and_fixed_position_storage',
        {'p4_trainable':xl4['trainable_params'],'p2_trainable':xl2['trainable_params'],
         'trainable_delta_p2_minus_p4':-165984,'fixed_values_delta_p2_minus_p4':221184,
         'all_registered_values_delta_p2_minus_p4':55200})

    high=counts(1152,28,2,64)
    assert high['trainable_params']==xl2['trainable_params'] and high['tokens']==4*xl2['tokens']
    assert high['principal_macs']>4*xl2['principal_macs']
    record('resolution_increases_tokens_not_trainable_parameters',
           {'image512':high,'principal_macs_ratio':str(Fraction(high['principal_macs'],xl2['principal_macs'])),
            'author_reported_512_gflops':524.60})

    budget=Decimal('29.05')*400000
    steps=int(budget//Decimal('118.64'))
    assert Decimal('118.64')*steps<=budget<Decimal('118.64')*(steps+1)
    record('equal_update_and_equal_paper_compute_differ',
           {'reference_XL4_updates':400000,'XL2_updates_with_same_forward_budget':steps,
            'reference_budget_paper_gflops_per_sample':str(budget),
            'unused_paper_gflops_per_sample':str(budget-Decimal('118.64')*steps),
            'same_batch':256,'backward_multiplier_assumed_equal':3,'actual_fid':None})

    costs={str(s):str(Decimal('118.64')*256*s*3) for s in [400000,7000000]}
    assert Decimal(costs['7000000'])/Decimal(costs['400000'])==Decimal('17.5')
    record('paper_training_budget_is_estimate_not_metered_compute',
           {'unit':'paper Gflops','XL2_by_steps':costs,'backward_plus_forward_multiplier':3,
            'vae_preprocessing_evaluation_not_included':True})

    N,b,W,steps=50000,32,4,250
    global_b=b*W;generated=math.ceil(N/global_b)*global_b;loops=generated//global_b
    inference={'requested':N,'generated':generated,'discarded_after_generation':generated-N,
               'per_rank_batch':b,'world_size':W,'iterations_per_rank':loops,'steps':steps,
               'cfg_branch_sample_evaluations':generated*steps*2,'cfg1_branch_sample_evaluations':generated*steps,
               'network_api_calls_all_ranks':loops*steps*W,'network_api_calls_per_rank':loops*steps,
               'decoded_images':generated,'scored_images':N,
               'uint8_array_256_bytes':N*256*256*3,'uint8_array_512_bytes':N*512*512*3}
    assert (generated,loops,inference['cfg_branch_sample_evaluations'],inference['network_api_calls_all_ranks'])==(50048,391,25024000,391000)
    record('sample_ddp_rounding_and_explicit_count_units',inference)

    P=xl2['trainable_params'];T=xl2['tokens'];d=1152
    state=20*P+8*T*d
    assert state==13499053696
    attention_small=2*16*256*256*2;attention_large=2*16*1024*1024*2
    assert (attention_small,attention_large)==(4194304,67108864)
    record('specified_array_storage_is_not_peak_memory',
           {'model_grad_adam_m_v_ema_fp32_bytes':20*P,'two_fixed_position_tables_fp32_bytes':8*T*d,
            'sum_bytes':state,'one_attention_matrix_B2_heads16_two_byte_values_T256':attention_small,
            'one_attention_matrix_B2_heads16_two_byte_values_T1024':attention_large,
            'actual_peak_memory':None,'excluded':['VAE','activations','optimizer temporaries','communication buffers','allocator reserve']})

    c=[Fraction(x) for x in [1,2,3,4]];u=[Fraction(x,2) for x in [1,2,3,4]]
    three=[u[i]+Fraction(3,2)*(c[i]-u[i]) if i<3 else c[i] for i in range(4)]
    four=[u[i]+Fraction(11,8)*(c[i]-u[i]) for i in range(4)]
    assert three==[Fraction(5,4),Fraction(5,2),Fraction(15,4),Fraction(4)] and three!=four
    record('empirically_similar_cfg_settings_are_not_vector_identity',
           {'three_channels_scale_1_5':list(map(str,three)),'four_channels_scale_1_375':list(map(str,four))})

    vals=[-1,-.5,0,.5,1]
    historical=[int(min(255,max(0,127.5*x+128))) for x in vals]
    alternative=[int(min(255,max(0,127.5*(x+1)))) for x in vals]
    assert historical==[0,64,128,191,255] and alternative==[0,63,127,191,255]
    record('uint8_quantization_offset_changes_pixels',{'input':vals,'sample_ddp_rule':historical,'alternative_floor_rule':alternative})
    report['passed']=True
except Exception as exc:
    report['passed']=False;report['failure']=repr(exc)
finally:
    report['finished_at']=datetime.now(timezone.utc).isoformat()
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':report['passed'],'checks':len(report['checks']),'report':OUT.relative_to(ROOT).as_posix()}))
if not report['passed']:raise SystemExit(1)
