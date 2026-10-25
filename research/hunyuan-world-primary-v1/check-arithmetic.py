"""Original deterministic arithmetic examples, NOT HY-World inference or a benchmark."""
from pathlib import Path
from fractions import Fraction as F
import json, math, statistics
D=Path(__file__).resolve().parent; rows=[]
def record(name, **values): rows.append({'name':name,**values})
def near(a,b): assert math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-10),(a,b)
def project(p,c=(0,0,0),f=100,cx=50,cy=50):
    x,y,z=(p[i]-c[i] for i in range(3));return (f*x/z+cx,f*y/z+cy)
near_view=[project(p) for p in [(0,0,2),(0,0,8)]]
shifted=[project(p,(1,0,0)) for p in [(0,0,2),(0,0,8)]]
assert near_view[0]==near_view[1] and shifted[0]!=shifted[1]
record('single_center_does_not_determine_parallax',same_pixel=near_view,translated_pixels=shifted)
points=[(1,2,5),(-2,1,9),(3,-2,8)];cams=[(0,0,0),(1,0,0),(0,1,1)]
for s in [0.5,3,7]:
    for p in points:
        for c in cams:
            q=project(p,c);r=project(tuple(s*v for v in p),tuple(s*v for v in c))
            for a,b in zip(q,r):near(a,b)
record('fixed_intrinsics_global_scale_ambiguity',projections_compared=27,scales=[.5,3,7],K_unchanged=True)
# A reference pixel at(50,50),depth2 with reference camera origin maps to world(0,0,2).
# Target camera at(1,0,0) sees it at u=0, not reference pixel50.
assert project((0,0,2),(1,0,0))==(0.,50.)
record('reference_to_target_warp_requires_both_frames',reference_pixel=[50,50],target_pixel=[0,50],not_an_execution_of_paper_eq1=True)
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(v):return tuple(x/math.sqrt(sum(y*y for y in v)) for x in v)
tri=[(0,0,2),(1,0,2.2),(0,1,2.3)];normal=unit(cross(sub(tri[1],tri[0]),sub(tri[2],tri[0])))
for s in [.1,2,10]:
    t=[tuple(s*x for x in p) for p in tri]; n=unit(cross(sub(t[1],t[0]),sub(t[2],t[0])))
    for a,b in zip(n,normal):near(a,b)
record('normal_cannot_recover_global_positive_scale',normal=normal,scales=[.1,2,10])
def centers(n):return [F(2*i+1,n)-1 for i in range(n)]
c8,c16=centers(8),centers(16)
assert min(c16)<min(c8) and max(c16)>max(c8) and min(c16)>-1 and max(c16)<1
record('normalized_grid_vs_sampled_center_hull',centers8=[float(min(c8)),float(max(c8))],centers16=[float(min(c16)),float(max(c16))])
assert centers(2)[1]-centers(2)[0]==1 and centers(4)[1]-centers(4)[0]==F(1,2)
record('separate_axis_normalization',shape=[2,4],vertical_step=1,horizontal_step=.5,not_metric_isotropy=True)
periods=[100**(2*i/4) for i in range(2)]
assert periods==[1.,10.]
record('normalized_rope_periods',head_dim=8,periods=periods,phase_coordinate_half=[math.pi/p for p in periods])
budget=8192;cap=64;alloc=[{'tokens_per_image':t,'views':min(cap,budget//t)} for t in [256,1024]]
assert [a['views'] for a in alloc]==[32,8]
record('patch_token_budget',allocation=alloc,patch_budget=budget,excludes_special_tokens_and_buffers=True)
assert (1024/256)**2==16
record('within_view_attention_pairs',pixel_token_ratio=4,dense_pair_ratio=16,not_measured_memory=True)
assert 1+16//4==5
record('keyframe_slots',video_frames=17,compressed_temporal_slots=5,independent_images_in_same_slots=5,temporal_spacing_not_coverage=True)
depths=[F(1),F(2),F(4)];aligned=[1/(2/d+F(1,4)) for d in depths]
assert aligned==[F(4,9),F(4,5),F(4,3)] and aligned[1]!=2*depths[1]+F(1,4)
record('inverse_depth_affine_is_not_depth_affine',input_depths=list(map(float,depths)),aligned=list(map(float,aligned)),wrong_depth_affine_at2=4.25)
# OLS line y=-2x+1 for x0,1. Clipping slope to0 retains wrong intercept1.
clipped_sse=sum((y-1)**2 for y in [1,-1]);optimal_boundary_sse=sum(y*y for y in [1,-1])
assert clipped_sse==4 and optimal_boundary_sse==2
record('postfit_clipping_not_joint_constrained_fit',boundary_slope=0,clipped_intercept=1,optimal_intercept=0,clipped_sse=4,optimal_sse=2)
effects=[.2,1,1,1,1.8];median=statistics.median(effects)
signed=[(x-median)/median for x in effects];absolute=[abs(x-median)/abs(median) for x in effects]
near(absolute[0],absolute[-1]);assert signed[0]<0<signed[-1]
record('signed_vs_absolute_outlier_score',effects=effects,signed=signed,absolute=absolute)
def quantile(values,q):
    v=sorted(values);i=(len(v)-1)*q;l=math.floor(i);h=math.ceil(i);return v[l]+(v[h]-v[l])*(i-l)
threshold=quantile([.5]*10,.9);excluded=sum(v>threshold for v in [.5]*10)
assert excluded==0
record('percentile_ties_not_exact_ten_percent',n=10,threshold=threshold,excluded=excluded)
def anchors(lo,med,hi):
    far=min(8*med,hi);v=[lo,lo+(med-lo)*.25,lo+(med-lo)*.5,lo+(med-lo)*.75,med]
    for k in [1.5,2,3,4]:
        if med*k>=hi:break
        v.append(med*k)
    mid=(v[-1]+far)/2
    if mid<far and mid<hi:v.append(mid)
    v.append(far);return v
a=anchors(1,2,20);assert len(a)==11 and a==[1,1.25,1.5,1.75,2,3,4,6,8,12,16]
record('code_anchors_not_fixed_nine',minimum=1,median=2,maximum=20,anchors=a)
# Front red alpha.8 is masked off, back blue alpha.5 should contribute .5.
correct_blue=(1-0*.8)*.5;incorrect_blue=(1-.8)*.5
near(correct_blue,.5);near(incorrect_blue,.1)
record('mask_must_change_transmittance',correct_blue=correct_blue,only_mask_color_wrong_blue=incorrect_blue)
def color(m,a):return m*a*1+(1-m*a)*.25
eps=1e-6;dm=(color(eps,.8)-color(-eps,.8))/(2*eps);da=(color(0,.8+eps)-color(0,.8-eps))/(2*eps)
near(dm,.6);near(da,0)
record('masked_primitive_mask_vs_alpha_gradient',at_mask=0,dcolor_dmask=dm,dcolor_dalpha=da,analytic_finite_difference_not_cuda_backward=True)
mask=[0,1,0,1];sqmean=(sum(mask)/4)**2;meansq=sum(v*v for v in mask)/4
assert sqmean==.25 and meansq==.5
record('square_of_mean_not_mean_of_square',mask=mask,square_of_mean=sqmean,mean_of_square=meansq)
never_alive=.9**10;assert .34<never_alive<.35
record('stochastic_pruning_uncertainty',keep_probability=.1,independent_samples=10,never_alive_probability=never_alive,not_utility_truth=True)
table5=[('SEVA_TT',33.59,35.34,36.73),('Gen3C_TT',46.73,25.51,31.24),('Lyra_TT',50.38,28.67,32.54),('Flash_TT',26.58,20.72,22.29),('WS2_TT',43.62,41.02,41.43),('DMD_TT',40.41,44.41,43.16),('SEVA_M',22.38,55.63,28.75),('Gen3C_M',23.28,75.37,35.26),('Lyra_M',30.02,58.60,36.05),('Flash_M',35.97,53.77,42.60),('WS2_M',43.19,65.32,51.27),('DMD_M',42.34,64.83,50.52)]
violations=[{'row':n,'P':p,'R':r,'F1':f,'arithmetic_mean_bound':(p+r)/2,'excess':f-(p+r)/2} for n,p,r,f in table5 if f>(p+r)/2+.02]
assert [v['row'] for v in violations]==['SEVA_TT','DMD_TT']
# Bound also holds for common weighted macro-average, so macro alone cannot explain violation.
pr=[(F(1,10),F(9,10)),(F(7,10),F(2,10))];weights=[F(1,3),F(2,3)]
macro=sum(w*2*p*r/(p+r) for w,(p,r) in zip(weights,pr));bound=sum(w*(p+r)/2 for w,(p,r) in zip(weights,pr));assert macro<=bound
record('reported_F1_consistency_question',rows_checked=12,violations=violations,same_weights_macro_bound_holds=True,evaluator_or_author_clarification_pending=True)
times=[15,182,286,102,127];assert sum(times)==712
record('reported_stage_runtime_sum',seconds=times,total=712,minutes=11,remaining_seconds=52,not_own_hardware_measurement=True)
memdrop=(59.26-41.73)/59.26;speedup=18/5.6;gpu_seconds=4*5.6
assert .295<memdrop<.297 and gpu_seconds>18 and 4*42.71>59.26
record('reported_per_gpu_memory_and_latency',BF16_reduction128=memdrop,latency_speedup=speedup,baseline_gpu_seconds=18,four_gpu_seconds=gpu_seconds,four_gpu_sum_GB=4*42.71,not_monetary_cost=True)
reduction=1-1.381/6;assert .769<reduction<.771 and 25.023<25.176 and .215>.209
record('reported_GS_tradeoff',count_reduction=reduction,PSNR_before=25.176,PSNR_after=25.023,LPIPS_before=.209,LPIPS_after=.215)
assert .316>.296 and .052>.036 and .072>.041 and .165>.156
record('reported_DMD_not_all_columns_improve',camera_errors_before=[.296,.036,.041],after=[.316,.052,.072],LPIPS_before=.156,LPIPS_after=.165)
score=[1.,1.,0.];valid=[True,True,False];validmean=sum(s for s,m in zip(score,valid) if m)/sum(valid)
assert validmean==1 and sum(score)/len(score)<1
record('masked_metric_requires_coverage',valid_score=validmean,valid_fraction=2/3,all_pixel_score=sum(score)/3)
assert 9+5+10+3+8==35
record('trajectory_upper_limits_not_guaranteed_outputs',max_counts=[9,5,10,3,8],sum=35)
result={'passed':True,'groups':len(rows),'examples':rows,'new_neural_calls':0,'new_autograd_calls':0,'new_optimizer_updates':0,'full_model_runs':0}
out=D/'arithmetic-results.json'
with out.open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'groups':len(rows),'output':str(out)}))
