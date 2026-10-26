"""Finite arithmetic and original discrete counterexamples; no speech models or media."""
from pathlib import Path
from decimal import Decimal as Q, ROUND_HALF_UP
from fractions import Fraction as F
from collections import Counter
from statistics import mean
import hashlib,itertools,json,math,re

if not __debug__:
    raise SystemExit('Run without -O: assertions are required evidence gates.')
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
raw=(D/'numeric-anchors.json').read_bytes();a=json.loads(raw);out={}
def add(k,v):
    assert k not in out;out[k]=v
def row(g,k):return list(map(Q,a['pdf_groups'][g]['rows'][k]))
def dec(v):return str(v)
def drop(old,new):return (old-new)/old*100
def pct(v):return str(v.quantize(Q('.01'),rounding=ROUND_HALF_UP))

# Text confirms numeric occurrence only; row/column identity was checked on original images.
anchors=0;missing=[]
for name,g in a['pdf_groups'].items():
    text='\n'.join((R/'.references'/D.name/'text'/g['source']/f'page-{p:03}.txt').read_text('utf8') for p in g['pages'])
    values=Counter(Q(s.replace(',','')) for s in re.findall(r'(?<![\w.])\d+(?:,\d{3})*(?:\.\d+)?(?![\w.])',text))
    for key,vs in g['rows'].items():
        assert len(vs)==len(g['columns'])
        for v,n in Counter(map(Q,vs)).items():
            if values[v]<n:missing.append((name,key,str(v),g['pages']))
        anchors+=len(vs)
assert not missing,missing
chart_count=sum(len(v) for g in a['chart_groups'].values() for v in g['rows'].values())
charts={x['path'].split('/')[-1]:x for x in json.loads((D/'chart-acquisition.json').read_bytes())['files']}
for g in a['chart_groups'].values():
    x=charts[g['file']];assert hashlib.sha256((R/x['path']).read_bytes()).hexdigest()==x['sha256']
    assert all(len(v)==len(g['columns']) for v in g['rows'].values())
add('selected_source_cells',{'pdf_numeric_cells':anchors,'chart_numeric_cells':chart_count,'pdf_numeric_occurrence_checked':True,'row_identity_checked_by_original_image_reading':True,'chart_values_manual_no_OCR':True,'all_tables_transcribed':False})

en,zh=row('tts_table1','seed_en'),row('tts_table1','seed_zh')
de,dz=row('tts_table10','dit_en'),row('tts_table10','dit_zh')
assert de[0]<en[0] and dz[0]>zh[0] and de[1]>en[1] and dz[1]>zh[1]
gaps=[s-r for s,r in zip(row('tts_table2','synthetic'),row('tts_table2','real'))]
assert gaps==[Q('.33'),Q('1.81'),Q('.31'),Q('1.60')]
rl=row('tts_table9','RL');sft=row('tts_table4','SFT');ift=row('tts_table4','IFT')
assert all(x>y for x,y in zip(rl,sft)) and all(x<y for x,y in zip(rl,ift))
lat,rtf=row('tts_table5','deployment')
add('tts_objective_tradeoffs',{'synthetic_minus_real_WER_pp':list(map(dec,gaps)),'DiT_EN_WER_better_ZH_worse':True,'RL_SER_all_above_SFT_below_IFT':True,'source_text_SFT_claim_not_silently_corrected':True,'relative_latency_reduction_percent':pct((1-lat)*100),'relative_RTF_reduction_percent':pct((1-rtf)*100),'absolute_hardware_latency_unknown':True})

# Original integer feature example, not neural encoder output.
frames=[[10*i+j for j in range(3)] for i in range(12)]
spliced=[sum(frames[i:i+4],[]) for i in range(0,12,4)]
assert len(spliced)==3 and all(len(x)==12 for x in spliced)
assert spliced[1]==[40,41,42,50,51,52,60,61,62,70,71,72]
assert F(1000,40)==25 and F(1000,160)==F(25,4)
add('asr_frame_splicing',{'input_shape':[12,3],'spliced_shape':[3,12],'position_rate_Hz':6.25,'not_mean_pooling':True,'160ms_not_end_to_end_latency':True,'unpublished_projection_weights_not_simulated':True})

# Exact rational probability mixture with an explicitly chosen teaching-only acoustic threshold.
p0=[F(8,10),F(19,100),F(1,100)];pc=[F(1,10),F(2,10),F(7,10)];alpha=F(9)
joint=[(alpha*c+b)/(1+alpha) for b,c in zip(p0,pc)]
assert sum(joint)==1 and joint.index(max(joint))==2
allowed=[i for i,x in enumerate(p0) if x>=F(1,20)]
winner=max(allowed,key=lambda i:joint[i]);assert winner==1 and 2 not in allowed
add('context_probability_and_pruning',{'joint':list(map(str,joint)),'before_prune_winner':2,'after_prune_winner':winner,'acoustic_threshold_is_original_toy':True,'paper_threshold_unknown':True,'probability_not_logit_mixture':True})

def softmax(z):
    e=[math.exp(x-max(z)) for x in z];return [x/sum(e) for x in e]
W=[0.,1.,3.];z=[.2,-.3,.8];N=len(z);baseline=mean(W)
def loss(z,b):return sum(p*(w-b) for p,w in zip(softmax(z),W))/N
p=softmax(z);expected=sum(pi*w for pi,w in zip(p,W))
grad=[pi*(w-expected)/N for pi,w in zip(p,W)]
eps=1e-5;errs=[]
for i in range(N):
    plus=z.copy();minus=z.copy();plus[i]+=eps;minus[i]-=eps
    fd=(loss(plus,baseline)-loss(minus,baseline))/(2*eps)
    fd0=(loss(plus,0)-loss(minus,0))/(2*eps)
    errs.extend([abs(fd-grad[i]),abs(fd0-grad[i])])
assert max(errs)<1e-9 and abs(sum(grad))<1e-15
add('mwer_centering_gradient',{'max_finite_difference_error':max(errs),'extra_1_over_N_preserved':True,'baseline_changes_loss_not_gradient_for_fixed_candidates':True,'CE_and_WWER_weights_unknown_not_fabricated':True})

macro=row('asr_table3','Seed');assert mean(macro[:6]).quantize(Q('.01'),rounding=ROUND_HALF_UP)==macro[6]
old=row('asr_table5','finetuned_Whisper_Medium_v2')[0];new=row('asr_table5','Seed')[0]
gain=[b-a for a,b in zip(row('asr_table7','no_context'),row('asr_table7','joint'))]
assert gain==[Q('15.18'),Q('4.56')]
assert row('asr_table9','full')[2]<row('asr_table9','without_RL')[2]
assert row('asr_table9','full')[2]>row('asr_table9','without_context_SFT')[2]
add('asr_metric_denominators',{'six_public_set_macro_WER':str(mean(macro[:6])),'not_seven_domain_weighted_WER':True,'dialect_relative_WER_drop_percent':pct(drop(old,new)),'source_prose_19_2_and_11_4_not_table_19_09':True,'context_recall_gains_pp':list(map(dec,gain)),'ablation_accent_attribution_qualified':True})

t=a['clasi_table2']
def seconds(s):m,s=s.split(':');return int(m)*60+int(s)
totals={}
for lang in ['zh','en']:
    vals=t[lang+'_times'];assert len(vals)==10 and sum(map(seconds,vals))==seconds(t[lang+'_total'])
    assert sum(t[lang+'_segments'])==t[lang+'_total_segments']
    totals[lang]={'seconds':sum(map(seconds,vals)),'segments':sum(t[lang+'_segments'])}
for k in a['pdf_groups']['clasi_table7']['rows']:
    r,p,f=row('clasi_table7',k);assert abs(2*r*p/(r+p)-f)<Q('.1')
assert row('clasi_table3','four_zh')!=row('clasi_table3','ten_zh')
add('clasi_cohort_and_counts',{'duration_segment_totals':totals,'headline_domains':4,'full_domains':10,'not_matched_human_baseline':True,'ICL_F1_consistent_with_rounded_precision_recall':True,'appendix_Figure5_valid':24,'appendix_Figure5_total':29,'appendix_VIP_percent':pct(Q(24)/29*100)})

ends=[2,5,9];previous=[];states=[]
for tnow in [0,2,3,5,6,9,10]:
    committed=[i for i,e in enumerate(ends) if e<tnow]
    assert committed[:len(previous)]==previous
    states.append({'received_until':tnow,'committed_ids':committed,'new_ids':committed[len(previous):]});previous=committed
assert states[1]['committed_ids']==[] and states[-1]['committed_ids']==[0,1,2]
add('semantic_prefix_commit',{'states':states,'strict_less_than_report_boundary_preserved':True,'fixed_receive_chunks_do_not_force_translation_boundaries':True,'original_discrete_example_no_speech':True})

def svip(vip,scores):
    assert vip in [0,1] and len(scores)==4 and all(s in range(1,6) for s in scores)
    if vip==0 or 1 in scores:return 'invalid'
    if min(scores)>=3:return 'valid'
    return 'human_sentence_comprehension_required'
counts=Counter(svip(v,s) for v in [0,1] for s in itertools.product(range(1,6),repeat=4))
assert counts=={'invalid':994,'valid':81,'human_sentence_comprehension_required':175}
add('svip_decision_branch',{'exhaustive_discrete_inputs':1250,'results':dict(counts),'latency_bin_9_to_10_gap_preserved':True,'5_and_7_boundary_conventions_undisclosed':True,'not_audio_scoring':True})

def time_reward(ratio,c=F(1,2)):return max(F(-1),min(F(1),1-max(F(0),ratio-1)/c))
ratios=list(map(F,['0','0.5','1','1.25','1.5','2','3']));rewards=[time_reward(x) for x in ratios]
assert rewards==list(map(F,[1,1,1,F(1,2),0,-1,-1]))
lag=[-max(F(2),d) for d in map(F,[0,1,2,3])];assert lag==list(map(F,[-2,-2,-2,-3]))
add('time_and_lag_reward_plateaus',{'ratios':list(map(str,ratios)),'reward':list(map(str,rewards)),'lag_reward':list(map(str,lag)),'c_and_l_chosen_for_toy':True,'zero_reference_duration_empty_K_zero_variance_require_explicit_policy':True})

factors={str(k):[str(1+k*e) for e in [F(-1,5),F(0),F(1,5)]] for k in map(F,[1,5,6])}
assert F(factors['5'][0])==0 and F(factors['6'][0])<0
assert not math.isclose(1+.2,math.exp(.2),rel_tol=1e-3)
add('adaptive_kl_positive_bound',{'multipliers':factors,'strict_positive_for_all_clipped_errors_requires_nonnegative_gain_less_than_5':True,'multiplicative_not_exact_exponential':True,'actual_gain_undisclosed':True})

changes={}
for lang in ['zh','en']:
    s=row('live_table5','SFT_'+lang);t=row('live_table5','time_'+lang);b=row('live_table5','both_'+lang)
    changes[lang]={'tokens_drop_percent':pct(drop(s[0],t[0])),'audio_drop_percent':pct(drop(s[1],t[1])),'time_only_BLEURT_change':dec(t[2]-s[2]),'both_BLEURT_change':dec(b[2]-s[2])}
    assert t[2]<s[2]
assert row('live_table4','SFT_speech_zh')[-1]==row('live_table4','RL_speech_zh')[-1]
assert row('live_table4','SFT_speech_en')[:2]==row('live_table4','RL_speech_en')[:2]
assert row('live_table6','single_zh')[0]>row('live_table6','both_zh')[0]
assert row('live_table6','multi_en')[-1]<row('live_table6','both_en')[-1]
add('rl_ablation_tradeoffs',{'time_only_changes':changes,'two_stage_not_all_columns_best':True,'some_sentence_metrics_tied':True,'not_reproduced_training':True})

means={}
for task in ['text','speech']:
    rows=[row('live_table1','ours_'+task+'_'+lang) for lang in ['zh','en']]
    means[task]={'quality':str(mean([r[0] for r in rows])),'FLAL':str(mean([r[2] for r in rows]))}
assert Q(means['text']['quality'])==Q('74.8') and Q(means['speech']['quality'])==Q('66.25')
I=mean(row('live_table1','I_speech_'+lang)[0] for lang in ['zh','en'])
S=mean(row('live_table1_partial','seamless_speech_'+lang)[0] for lang in ['zh','en'])
assert I==Q('4.3') and S==Q(9) and I<S
assert row('live_table1_partial','B_text_en')[1]<row('live_table1','ours_text_en')[2]
efficiency=Q(3)/Q(means['speech']['FLAL'])*100;assert efficiency>100
add('live_metric_and_chart_scope',{'direction_equal_means':means,'Commercial_I_SVIP_mean':str(I),'Seamless_SVIP_mean':str(S),'blog_scatter_order_disagrees_with_table':True,'S2S_response_efficiency_percent':pct(efficiency),'not_probability':True,'not_every_latency_best':True})

c=a['chart_groups'];di=c['duplex_industry']['rows'];dh=c['duplex_human']['rows']
dif=[x-y for x,y in zip(di['duplex'],di['half'])];assert dif==[8,2,12]
assert dh['duplex'][1]>dh['human'][1] and dh['duplex'][2]<dh['human'][2]
sc=c['scene_conditional']['rows'];assert all(0<=q<=u<=100 for u,q in sc.values())
langs=c['scene_languages']['rows'];assert sum(v[0]>4 for v in langs.values())==1 and sum(v[1]>4 for v in langs.values())==11
assert [k for k,v in langs.items() if v[0]<=3.5]==['VI']
add('official_chart_scale_and_tasks',{'industry_raw_score_gains':dif,'endpoint_relative_gain_if_ratio_scale_percent':pct(Q(8)/79*100),'normalization_not_disclosed_do_not_call_raw_points_percentage_points':True,'conditional_A2A_overall':[91,31],'scenario_rows_strictly_above_90':sum(u>90 for k,(u,q) in sc.items() if k!='overall'),'scenario_rows':9,'T2A_languages':12,'instruction_above_4':1,'naturalness_above_4':11,'text_to_timbre_gains_not_same_population_as_A2A':True})

result={'status':'passed_with_preserved_source_issues','groups':len(out),'pdf_selected_numeric_cells':anchors,'chart_selected_numeric_cells':chart_count,'fixture_sha256':hashlib.sha256(raw).hexdigest(),'results':out,'model_runs':0,'training_runs':0,'GPU_runs':0,'audio_listened':False,'video_viewed':False,'upstream_code_executed':False}
with (D/'finite-checks-v4.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in result.items() if k!='results'}))
