"""Finite source checks and original counterexamples, without model/GPU/media calls."""
from pathlib import Path
import sys
from decimal import Decimal as Q
from fractions import Fraction as F
from statistics import mean,median
import hashlib,itertools,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(n):return json.loads((D/n).read_bytes())
data=read('tables-extracted-v3.json');ts=data['tables'];anchors=read('numeric-anchors.json');results={}
def cells(t,r):return ts[str(t)]['rows'][r]['values']
def nums(t,r):return [Q(v.rstrip('%')) for v in cells(t,r)]
def record(name,value):assert name not in results;results[name]=value
manual_count=0
for a in anchors['anchors']:
    assert cells(a['table'],a['row'])==a['values'],a
    manual_count+=len(a['values'])
numeric_count=0;unsupported_count=0;bad=[]
for key,t in ts.items():
    k=int(key)
    for ri,row in enumerate(t['rows']):
        for ci,s in enumerate(row['values']):
            if s in ['–','−','-']:unsupported_count+=1;continue
            if k==25:assert s in ['✓','✗'];continue
            v=Q(s.rstrip('%'));assert v.is_finite();numeric_count+=1
            lo,hi=Q(1),Q(5)
            if s.endswith('%'):lo,hi=Q(0),Q(100)
            elif k==24 and ci in [0,4]:hi=Q(3)
            elif k==26 and ci%2==0:hi=Q(3)
            elif k==27 and ci in [0,3]:hi=Q(3)
            elif k==28 and ci in [0,3,5]:hi=Q(3)
            if not lo<=v<=hi:bad.append({'table':k,'row':ri,'column':ci,'label':row['label'],'value':s,'declared_scale':[str(lo),str(hi)]})
assert len(bad)==1 and (bad[0]['table'],bad[0]['row'],bad[0]['column'],bad[0]['value'])==(22,0,8,'0.56')
record('table_integrity',{'tables':28,'rows':sum(len(t['rows']) for t in ts.values()),'numeric_cells_checked':numeric_count,'independently_entered_numeric_anchors':manual_count,
 'unsupported_cells_preserved':unsupported_count,'source_scale_anomalies_preserved':bad,'all_cells_manually_retyped':False,'no_clipping_or_imputation':True})

thresholds=[];mean_bound_exceptions=[]
for ri in range(6):
    for ci in range(6):
        u,s,d=[nums(2,ri+k*6)[ci]/100 for k in range(3)]
        assert 0<=d<=s<=u<=1
        lo=1+2*u+s+d;hi=2+u+s+d;reported=nums(1,ri)[ci]
        # This bound assumes integer individual 1..5 ratings and identical denominators.
        if reported<Q(lo)-Q('.006') or reported>Q(hi)+Q('.006'):
            mean_bound_exceptions.append({'row':ri,'column':ci,'reported':str(reported),'integer_rating_bounds':[str(lo),str(hi)]})
        thresholds.append({'table':2,'model_row':ri,'dimension':ci,'at_3_only':str(u-s),'at_4_only':str(s-d),'at_5':str(d),'below_3':str(1-u)})
for ri in range(6):
    for ci in range(6):assert 0<=nums(10,ri+6)[ci]<=nums(10,ri)[ci]<=100
gain=[a-b for a,b in zip(nums(1,5),nums(1,4))]
assert sum(gain)/6==Q('5.14')/6
assert nums(1,5)[2]>nums(1,4)[2] and nums(2,5)[2]<nums(2,4)[2]
record('thresholds_and_mean',{'T2V_nested_triplets':36,'I2V_nested_pairs':36,'T2V_mean_gain':str(sum(gain)/6),'per_dimension_gains':list(map(str,gain)),
 'aesthetic_mean_increases_but_usability_drops_percentage_points':str(nums(2,5)[2]-nums(2,4)[2]),'conditional_integer_rating_mean_exceptions':mean_bound_exceptions,'derived_masses':thresholds,
 'assumption':'Integer individual ratings and common denominators are assumptions for bounds, not additional disclosures.'})

rankings=[]
for t,expected in [(3,(29,1,0)),(4,(26,1,3)),(5,(23,5,2)),(6,(17,0,0)),(7,(16,1,0)),(8,(16,1,0))]:
    win=tie=loss=0;exceptions=[]
    for row in ts[str(t)]['rows']:
        vals=list(map(Q,row['values']));competitor=max(vals[:-1]);v=vals[-1]
        if v>competitor:win+=1
        elif v==competitor:tie+=1;exceptions.append({'label':row['label'],'outcome':'tie','seed':str(v),'best_other':str(competitor)})
        else:loss+=1;exceptions.append({'label':row['label'],'outcome':'loss','seed':str(v),'best_other':str(competitor)})
    assert (win,tie,loss)==expected,(t,win,tie,loss)
    rankings.append({'table':t,'strict_wins':win,'ties':tie,'losses':loss,'exceptions':exceptions})
record('macro_vs_subcategories',{'rankings':rankings,'strict_and_tied_first_are_separate':True})

support=[[int(s=='✓') for s in r['values']] for r in ts['25']['rows']]
assert support==anchors['table25_support_rows']
counts=[sum(r[i] for r in support) for i in range(4)];assert counts==[20,9,13,10]
exclusive=[i for i,r in enumerate(support) if r==[1,0,0,0]];assert len(exclusive)==7
record('capability_matrix',{'visible_rows':20,'support_cells_checked':80,'counts':dict(zip(['Seedance2','Kling3Omni','ViduQ2Pro','KlingO1'],counts)),
 'exclusive_visible_rows_0based':exclusive,'prose_denominator':22,'two_prose_only_all_unsupported_rows_not_added_to_visible_table':True,
 'prose_most_limited_KlingO1_not_supported_by_count':True,'current_service_capabilities_not_inferred':True})

mixed=nums(24,3);normalized=[(v-1)/(2 if i in [0,4] else 4) for i,v in enumerate(mixed)]
raw_average=sum(mixed)/5;normalized_average=sum(normalized)/5
original_toy_A=[Q(3),Q(3),None];original_toy_B=[Q('2.5')]*3
assert mean(v for v in original_toy_A if v is not None)>mean(original_toy_B)
assert sum(v or 0 for v in original_toy_A)/3<mean(original_toy_B)
assert cells(28,0)[5:]==['2.78','3.44'] and cells(28,6)[5:]==['1.93','3.28']
record('mixed_scales_and_scope',{'raw_mixed_scale_average_not_official_metric':str(raw_average),'range_normalized_average_is_explicit_teaching_choice':str(normalized_average),
 'normalized_dimensions':list(map(str,normalized)),'missing_as_zero_reverses_toy_ranking':True,
 'extension_comparison_scope':'Veo own-generated video versus Seedance arbitrary uploaded video; not a controlled identical-input experiment.'})

joint=[]
for t,r in [(2,5),(10,5)]:
    marg=[v/100 for v in nums(t,r)];lower=max(Q(0),sum(marg)-(len(marg)-1));upper=min(marg)
    assert 0<=lower<=upper<=1
    joint.append({'table':t,'lower_if_same_population':str(lower),'upper_if_same_population':str(upper),'not_an_observed_joint_rate':True})
# 100 original items, each of six dimensions passes 90%; failures can overlap or be disjoint.
universe=set(range(100));aligned=[universe-set(range(10)) for _ in range(6)]
disjoint=[universe-set(range(10*i,10*(i+1))) for i in range(6)]
assert all(len(s)==90 for s in aligned+disjoint)
assert len(set.intersection(*aligned))==90 and len(set.intersection(*disjoint))==40
record('joint_success_from_marginals',{'conditional_report_bounds':joint,'original_same_marginal_counterexample_joint_counts':[90,40],'individual_counts':[90]*6,'population':100})

vae=[]
for n in range(257):
    frames=4*n+1;latent_frames=n+1;h,w=720,1280
    latent=latent_frames*(h//16)*(w//16)*48;pixels=frames*h*w*3
    ratio=F(latent,pixels);asymptotic=F(1,64)
    assert ratio-asymptotic==F(3,64*(4*n+1))
    if n in [0,1,30,256]:vae.append({'pixel_frames':frames,'latent_frames':latent_frames,'scalar_ratio':str(ratio),'inverse_scalar_ratio':str(1/ratio)})
assert F(48,3*16*16)==F(1,16)
record('causal_first_frame_accounting',{'tested_frame_shapes':257,'C':48,'downsample':[4,16,16],'sample_shapes':vae,'noninitial_or_asymptotic_ratio':'1/64',
 'image_scalar_ratio':'1/16','no_dtype_or_model_quality_assumption':True,'source_formula_omits_plus_one':True})

tokens=list(itertools.product(range(3),range(4),range(4)))
spatial={q:{k for k in tokens if q[0]==k[0]} for q in tokens}
temporal={q:{k for k in tokens if q[1]//2==k[1]//2 and q[2]//2==k[2]//2} for q in tokens}
assert sum(map(len,spatial.values()))==768 and sum(map(len,temporal.values()))==576
for q in tokens:
    reached=set().union(*(temporal[k] for k in spatial[q]));assert reached==set(tokens)
zero_unknown={'conditioning_values':[0]*4,'mask':[0]*4}
known_black={'conditioning_values':[0]*4,'mask':[1,0,0,0]}
assert zero_unknown['conditioning_values']==known_black['conditioning_values'] and zero_unknown['mask']!=known_black['mask']
record('original_attention_and_condition_toy',{'tokens':48,'full_attention_pairs_per_layer':2304,'spatial_pairs':768,'windowed_temporal_pairs':576,
 'all_48_origins_reach_all_tokens_after_two_alternating_layers':True,'zero_values_require_explicit_condition_mask':True,
 'limits':'Original 3x4x4 toy with 2x2 windows; not disclosed Seedance layer shapes, FLOPs, or measured acceleration. Text branches not simulated.'})

visual=[('A',500),('B',1500),('A',2500)];audio=[('A',750),('B',1750),('A',2750)]
offset=median(a[1]-v[1] for a,v in zip(audio,visual));assert offset==250
assert sum(abs(a[1]-v[1])<=80 for a,v in zip(audio,visual))==0
assert sum(abs(a[1]-offset-v[1])<=80 and a[0]==v[0] for a,v in zip(audio,visual))==3
swapped=[('B',750),('A',1750),('A',2750)]
assert sum(abs(a[1]-offset-v[1])<=80 and a[0]==v[0] for a,v in zip(swapped,visual))==1
ref=[0,1,2,3];frozen=[0,0,0,0]
assert sum(abs(b-a) for a,b in zip(frozen,frozen[1:]))==0 and frozen!=ref
record('original_temporal_contract_toy',{'duration_ms_both':3000,'events':3,'delay_ms':offset,'tolerance_ms':80,'aligned_after_offset':3,'correct_speaker_after_swap':1,
 'motionless_is_not_motion_following':True,'no_media_generated_or_listened':True,'limits':'80ms is an original exercise tolerance, not a disclosed Seedance benchmark threshold.'})

before=Q(100)+Q(20)+Q(20);after=Q(100)/4+Q(20)/2+Q(20)
assert before/after==Q(140)/55 and before/after!=Q(4)*2
reported_rtf=Q('41.4')/5;assert reported_rtf==Q('8.28')
record('original_pipeline_cost_toy',{'component_times_original':[100,20,20],'optimized_times_original':[25,10,20],'speedup':str(before/after),
 'component_speedups_not_multiplied':True,'reported_1_0_L20_5s_1080p_latency_seconds':'41.4','derived_latency_per_output_second':'8.28',
 'limits':'Report-condition arithmetic only; no current service latency, throughput, cost or real-time claim.'})
assert len(results)==10
out={'status':'passed_with_preserved_source_issues','groups':len(results),'tables_numeric_cells_checked':numeric_count,'independent_manual_numeric_anchors':manual_count,'support_cells':80,
 'tables_fixture_sha256':hashlib.sha256((D/'tables-extracted-v3.json').read_bytes()).hexdigest(),'anchor_fixture_sha256':hashlib.sha256((D/'numeric-anchors.json').read_bytes()).hexdigest(),
 'results':results,'model_calls':0,'training_runs':0,'GPU_runs':0,'upstream_code_executed':0,'audio_listened':False,'video_viewed':False,'source_anomalies_resolved':False}
with Path(sys.argv[1]).open('x',encoding='utf8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in out.items() if k!='results'},ensure_ascii=False))
