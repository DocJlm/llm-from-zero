"""Original small standard-library checks, not neural inference or benchmark reproduction."""
from pathlib import Path
from decimal import Decimal as Q
from collections import Counter
from itertools import combinations,permutations
import json,math,re,sys,hashlib
from common import ROOT,load
from spatial_math import camera,scenario,metrics,auc
D=ROOT
data=load(D/'numeric-anchors.json');tables=data['tables'];out=[]
def rows(key):return {r['label']:[Q(x) for x in r['values']] for r in tables[key]['rows']}
def add(name,details):out.append({'name':name,'passed':True,**details})
def near(a,b,eps=1e-10):assert abs(a-b)<eps,(a,b)
def mean(xs):return sum(xs)/len(xs)
def clean(x):
    if isinstance(x,Q):return str(x)
    if isinstance(x,dict):return {k:clean(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)):return [clean(v) for v in x]
    return x

# Prior source/row correspondence was checked in the reading batch; no PDF is bundled.
assert hashlib.sha256((D/'numeric-anchors.json').read_bytes()).hexdigest()=='06fe16d327e4f9c49ece5dc332ff971bcb32d44325507823fe00d7518238e464'
anchors=[{'section':key,'page':t['page'],'cells':sum(len(r['values']) for r in t['rows'])} for key,t in tables.items()]
assert sum(a['cells'] for a in anchors)==data['numeric_cells']==498
add('preserved_selected_numeric_fixture',{'sections':len(anchors),'numeric_cells':498,'anchors':anchors,'scope':'Fixed original-page transcription identity, not a new PDF reading or source occurrence check.'})

g=rows('s1_geometry');s=g['Seed3D1.0'];assert all(s[i]>max(v[i] for k,v in g.items() if k!='Seed3D1.0') for i in [0,2,4,6])
p=rows('s1_pbr');normal=p['Seed3D1.0'];oracle=p['Seed3D1.0_GT_MV'];directions=[-1,-1,1,-1]
assert all(d*(o-n)>0 for n,o,d in zip(normal,oracle,directions))
add('seed3d1_comparison_scope',{'geometry_mean_gaps_to_best_baseline':[s[i]-max(v[i] for k,v in g.items() if k!='Seed3D1.0') for i in [0,2,4,6]],'pbr_GT_input_directional_improvement':[d*(o-n) for n,o,d in zip(normal,oracle,directions)],'spread_is_not_assumed_confidence_interval':True,'GT_input_row_is_not_end_to_end_or_proven_universal_upper_bound':True})

prefs=rows('s2_preferences');assert all(0<=v<=100 for r in prefs.values() for v in r)
commercial=[v for k,v in prefs.items() if k!='Seed3D1.0'];assert min(v[1] for v in commercial)==Q('69.0') and max(v[1] for v in commercial)==Q('89.9')
add('seed3d2_preference_denominator',{'commercial_baselines':5,'including_previous_seed_version':6,'printed_win_cells':12,'textured_commercial_range':[min(v[1] for v in commercial),max(v[1] for v in commercial)],'unknown':['exact per-comparison prompt count','raw votes','tie aggregation','confidence intervals'],'no_vote_counts_backfilled':True})

pose=rows('d3_pose');geo=rows('d3_geometry');a=pose['DA3-Giant'][1:];b=pose['VGGT'][1:]
pose_gains=[(a[i]-b[i])/b[i]*100 for i in range(0,10,2)]
def geogain(ref):return [(geo['DA3-Giant'][i]-ref[i])*(Q(-1) if i==4 else Q(1))/ref[i]*100 for i in range(0,10,2)]
geo_gains=geogain(geo['VGGT']);assert mean(pose_gains).quantize(Q('.1'))==Q('44.3');assert mean(geo_gains).quantize(Q('.1'))==Q('25.1')
assert mean(geogain(geo['Pi3'])).quantize(Q('.1'))==Q('21.5')
add('DA3_abstract_table_reconciliation',{'AUC3_five_dataset_relative_gains_percent':pose_gains,'AUC3_mean_relative_gain_percent':mean(pose_gains),'no_pose_geometry_direction_correct_relative_gains_percent':geo_gains,'geometry_mean_relative_gain_percent':mean(geo_gains),'geometry_vs_Pi3_mean_percent':mean(geogain(geo['Pi3'])),'printed_PDF_abstract':[35.7,23.6],'captured_arxiv_abstract_HTML':[44.3,25.1],'finding':'Rounded selected-table recomputation matches abs HTML and body geometry statement, not the PDF abstract. Cause of mismatch remains unconfirmed. This is an explicit unweighted mean of per-dataset relative changes, not pooled evaluation.'})
baselines=['DUSt3R','Fast3R','MapAnything','Pi3','VGGT'];family=['DA3-Giant','DA3-Large','DA3-Base','DA3-Small']
counts={};details={}
for who in [['DA3-Giant'],family]:
    wins=[]
    for task,rs,cols,signs in [('pose',{k:v[1:] for k,v in pose.items()},tables['d3_pose']['columns'][1:],[1]*10),('geometry',geo,tables['d3_geometry']['columns'],[1,1,1,1,-1,-1,1,1,1,1])]:
        for i,(col,sign) in enumerate(zip(cols,signs)):
            old=max(sign*rs[k][i] for k in baselines);new=max(sign*rs[k][i] for k in who);wins.append({'task':task,'column':col,'strictly_better':new>old})
    label='giant_only' if len(who)==1 else 'best_family_variant_per_column';counts[label]=sum(x['strictly_better'] for x in wins);details[label]=wins
assert counts=={'giant_only':17,'best_family_variant_per_column':18}
add('DA3_twenty_setting_claim_scope',{'total':20,'counts':counts,'details':details,'finding':'18/20 is attainable by selecting the best family variant per column; Giant alone beats all five non-DA3 baselines in 17/20. Do not call the family envelope one deployed model.'})

ab=rows('d3_ablation');targets=rows('d3_targets');pc=rows('d3_pose_condition');signs=[1,1,1,1,1,-1,1,1,1,1]
ratios=[v/base if sign>0 else base/v for v,base,sign in zip(ab['VGGT_Style'],ab['Proposed'],signs)]
gain_cam=[i for i,s in enumerate(signs) if s*(targets['depth_ray_cam'][i]-targets['depth_ray'][i])>0]
assert gain_cam==[4,5,6,9]
assert pc['with_pose'][3]<pc['without_pose'][3] and ab['without_DualDPT'][7]>ab['Proposed'][7]
add('DA3_ablation_counterexamples',{'added_camera_head_improves_columns':[tables['d3_targets']['columns'][i] for i in gain_cam],'pose_condition_7Scenes_F1_change':pc['with_pose'][3]-pc['without_pose'][3],'without_dualDPT_7Scenes_F1_change':ab['without_DualDPT'][7]-ab['Proposed'][7],'VGGT_style_explicit_mean_direction_normalized_retention_percent':mean(ratios)*100,'corresponding_decrease_percent':(1-mean(ratios))*100,'reported_text':'drops to 79.8%','scope':'This explicit averaging convention is a diagnostic, not an asserted official aggregation method.'})

speed=rows('d3_speed');totals={k:sum(v[2:5]) for k,v in speed.items()};assert totals['DA3-Giant']==Q('1.198') and totals['DA3-Giant']!=pose['DA3-Giant'][0]
mono=rows('d3_monocular');rank_variants={}
for method in ['dense','competition','average']:
    sums={k:Q(0) for k in mono}
    for i in range(5):
        vals=[v[i] for v in mono.values()]
        for k,v in mono.items():
            gt=sum(x>v[i] for x in vals);eq=sum(x==v[i] for x in vals)
            rank=1+len({x for x in vals if x>v[i]}) if method=='dense' else 1+gt if method=='competition' else Q(1+gt)+Q(eq-1)/2
            sums[k]+=rank
    rank_variants[method]={k:v/5 for k,v in sums.items()}
assert all(any(r[k]!=mono[k][5] for k in mono) for r in rank_variants.values())
student=rows('d3_student');change=student['MonoStudent'][2]-student['DA2'][2];assert change==Q('5.1')
add('DA3_accounting_and_metric_limits',{'table8_summed_parameters_B':totals,'table2_parameters_B':{k:v[0] for k,v in pose.items()},'table8_speed_condition':'80GB A100 capacity; average FPS over 32 images at 504x336; not local hardware measurements.','common_rank_recomputations':rank_variants,'published_ranks':{k:v[5] for k,v in mono.items()},'rank_rule_unknown':True,'SINTEL_student_gain_percentage_points':change,'SINTEL_relative_gain_percent':change/student['DA2'][2]*100,'retained_source_anomaly':rows('d3_metric_selected')['Metric3Dv2'][8],'table1_benchmark_scenes':sum(v[0] for v in rows('d3_scenes').values()),'HiRoom_body_count':30})

def mv(a,x):return [sum(p*q for p,q in zip(row,x)) for row in a]
def transpose(a):return list(map(list,zip(*a)))
def sub(a,b):return [x-y for x,y in zip(a,b)]
def norm(a):return math.sqrt(sum(x*x for x in a))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
Rz=[[0,-1,0],[1,0,0],[0,0,1]];K=[[2,0,0],[0,3,0],[0,0,1]];Ki=[[.5,0,0],[0,1/3,0],[0,0,1]];t=[2,-1,3];pixel=[2,3,1]
d=mv(Rz,mv(Ki,pixel));z=2;P=[tt+z*dd for tt,dd in zip(t,d)];wrong=[tt+z*dd/norm(d) for tt,dd in zip(t,d)]
back=mv(K,mv(transpose(Rz),sub(P,t)));back=[x/back[2] for x in back];assert back==pixel and norm(sub(P,wrong))>1
Hwrong_pixel=mv(K,mv(Rz,pixel));assert norm(cross(Hwrong_pixel,d))>1
inverse_H_times_ray=mv(K,mv(transpose(Rz),d));assert inverse_H_times_ray==pixel
add('depth_ray_coordinate_counterexample',{'pixel':pixel,'camera_Z_depth':z,'unnormalized_ray':d,'world_point':P,'range_from_camera':norm(sub(P,t)),'incorrect_unit_ray_point':wrong,'roundtrip_pixel':back,'paper_H_KR_cross_ray_error':norm(cross(Hwrong_pixel,d)),'correct_inverse_mapping_K_Rtranspose_times_ray':inverse_H_times_ray,'finding':'Under the stated c2w convention, pixel->world ray is R K^-1, whose inverse is K R^T. This checks algebra, not upstream ray-pose implementation.'})

# Similarity gauge changes the world coordinates and camera centers together, preserving images.
gauge=[]
for scale in [.5,2,7]:
    offset=[3,-5,2];PP=[scale*p+q for p,q in zip(P,offset)];tt=[scale*p+q for p,q in zip(t,offset)]
    c=mv(transpose(Rz),sub(PP,tt));p=mv(K,c);p=[x/p[2] for x in p]
    assert all(abs(x-y)<1e-12 for x,y in zip(p,pixel));gauge.append({'scale':scale,'raw_point_error':norm(sub(PP,P)),'reprojected_pixel':p})
def affine_fit(x,y):
    if len(x)<2 or len(x)!=len(y):raise ValueError('Need paired observations')
    mx,my=mean(x),mean(y);den=sum((v-mx)**2 for v in x)
    if den==0:raise ValueError('Unidentifiable constant relative depth')
    s=sum((a-mx)*(b-my) for a,b in zip(x,y))/den
    if s<=0:raise ValueError('Nonpositive scale')
    return s,my-s*mx
x=[1,2,3,4,5];y=[3,5,7,9,99];candidates=[]
for ids in combinations(range(5),2):
    s,bias=affine_fit([x[i] for i in ids],[y[i] for i in ids]);good=[i for i in range(5) if abs(s*x[i]+bias-y[i])<.01];candidates.append((len(good),good))
ids=max(candidates)[1];s,bias=affine_fit([x[i] for i in ids],[y[i] for i in ids]);near(s,2);near(bias,1)
rejections=0
for xx,yy in [([],[]),([1,1],[2,3]),([1,2],[4,2])]:
    try:affine_fit(xx,yy)
    except ValueError:rejections+=1
assert rejections==3
add('gauge_and_sparse_scale_alignment',{'similarity_examples':gauge,'robust_toy_fit':{'s':s,'shift':bias,'inliers':ids},'ordinary_LS_with_outlier':affine_fit(x,y),'rejected_degenerate_cases':rejections,'scope':'Original exhaustive two-point consensus with fixed .01 threshold, not the paper RANSAC implementation or threshold.'})

focal_rows=[]
for focal in [150,300,600,1200]:
    truth=4;net=truth*300/focal;restored=focal*net/300;near(restored,truth);focal_rows.append({'focal':focal,'canonical_output':net,'metric_depth':restored})
add('canonical_focal_roundtrip',{'cases':focal_rows,'already_metric_double_scaling_example':{'focal':600,'correct_nested_depth':4,'incorrect_rescaled_depth':8},'scope':'README conversion algebra, not a model call.'})

def sphere(p):return norm(sub(p,[.25,.25,.25]))-.10
coarse=[sphere([x/2,y/2,z/2]) for x in range(3) for y in range(3) for z in range(3)]
fine=[sphere([x/20,y/20,z/20]) for x in range(21) for y in range(21) for z in range(21)]
assert min(coarse)>0 and min(fine)<0
dense={n:{'values':n**3,'float32_GiB':n**3*4/2**30} for n in [512,1024,1536]};assert dense[1536]['values']==27*dense[512]['values']
add('surface_sampling_and_grid_budget',{'coarse_samples':len(coarse),'fine_samples':len(fine),'coarse_min':min(coarse),'fine_min':min(fine),'dense_scalar_grid_hypothesis':dense,'finding':'A coarse all-positive sample set can miss a small surface; no guarantee of arbitrary thin-feature preservation follows from pruning alone. Dense scalar counts are arithmetic, not actual sparse allocation or measured memory.'})

G=[0,1,2];pred=[0,1];rg=[min(abs(x-y) for y in G) for x in pred];gr=[min(abs(x-y) for y in pred) for x in G];threshold=.5
precision=mean([v<threshold for v in rg]);recall=mean([v<threshold for v in gr]);F1=2*precision*recall/(precision+recall);near(F1,.8)
add('reconstruction_metric_denominators',{'ground_truth':G,'reconstruction':pred,'precision':precision,'recall':recall,'F1':F1,'symmetric_mean_distance':(mean(rg)+mean(gr))/2,'strict_threshold_boundary':abs(.5-0)<threshold,'finding':'Precision alone can be perfect for an incomplete reconstruction. Original 1D example uses absolute Euclidean distance, not any hidden benchmark implementation.'})

def attention(keys,values):
    weights=[math.exp(k-max(keys)) for k in keys];return sum(w*v for w,v in zip(weights,values))/sum(weights)
keys=[-.4,.2,1.1];values=[2,-3,5];a=attention(keys,values);checked=0
for ids in permutations(range(3)):
    near(attention([keys[i] for i in ids],[values[i] for i in ids]),a);checked+=1
assert abs(attention(list(reversed(keys)),values)-a)>.1
add('joint_token_permutation_and_attention_budget',{'joint_key_value_permutations':checked,'joint_output':a,'only_keys_permuted_output':attention(list(reversed(keys)),values),'example_views':4,'tokens_per_view':16,'within_view_score_elements':4*16**2,'cross_view_score_elements':(4*16)**2,'finding':'Set-order invariance needs jointly permuted descriptors/coordinates. Fixed token count does not make all attention layouts equivalent; these are toy score counts.'})

a1,l1=.4,.5;a2,l2=.2,1.;near(a1*l1,a2*l2);assert a1!=a2
confidence=[]
for error in [.1,1,4]:
    lam=.2;opt=lam/error;h=opt*1e-4;loss=lambda c:c*error-lam*math.log(c);derivative=(loss(opt+h)-loss(opt-h))/(2*h);assert abs(derivative)<1e-6;confidence.append({'absolute_error':error,'lambda':lam,'unconstrained_optimal_confidence':opt,'derivative':derivative})
add('material_and_confidence_nonidentifiability',{'same_observed_intensity':a1*l1,'two_albedo_light_pairs':[[a1,l1],[a2,l2]],'new_unit_light_intensities':[a1,a2],'confidence_loss_examples':confidence,'finding':'Appearance can confound material and lighting. A loss confidence weight may exceed one; no calibrated probability interpretation is implied.'})

camera_cases=[]
for yaw in [-90,-30,0,45,90]:
 for fx in [1,2,4]:
  for u in [0,2,6]:
   args={'yaw':yaw,'fx':fx,'u':u,'v':2.25,'fy':3,'cx':.75,'cy':1.25,'tx':2,'ty':-1,'tz':3,'depth':2.5}
   value=camera(**args);near(value['roundtrip'][0],u);near(value['roundtrip'][1],2.25)
   camera_cases.append({'input':args,'expected':value})
assert camera()['range']==3 and camera()['camera']==[2,1,2]
add('camera_reference_grid',{'cases':camera_cases,'count':len(camera_cases),'default':camera()})
metric_cases=[]
for scale in [.5,1,2]:
 for yaw in [0,30,90]:
  for observation in ['complete','missing','extra','invalid','empty']:
   args={'scale':scale,'yaw':yaw,'observation':observation};value=scenario(**args)['metrics']
   if observation=='complete':near(value['f1'],1)
   if observation=='missing':near(value['f1'],.8);near(value['recall'],2/3)
   if observation=='extra':near(value['precision'],.75)
   if observation in ['invalid','empty']:assert value['status']=='failed' and value['f1'] is None
   metric_cases.append({'input':args,'expected':value})
assert metrics([[0,0,0]],[[.25,0,0]],.25)['f1']==0
add('reconstruction_reference_grid',{'cases':metric_cases,'count':len(metric_cases),'strict_endpoint':True})
auc_cases=[]
for threshold in [3,5,30]:
 for error in [0,threshold-.0001,threshold,threshold+.0001]:
  args={'rotation':[error,.4,2.6],'translation':[.3,2.1,.2],'threshold':threshold}
  auc_cases.append({'input':args,'expected':auc(**args)})
near(auc([0,.9999,1,2.9999,3,3.0001,10],[0]*7,3)['binned'],10/21)
add('binned_auc_reference_grid',{'cases':auc_cases,'count':len(auc_cases),'comparison_not_continuous_AUC':True})
rejected=0
for args in [{'fx':0},{'fy':-1},{'depth':0},{'u':float('nan')},{'tx':float('inf')}]:
 try:camera(**args)
 except ValueError:rejected+=1
assert rejected==5
assert auc([float('nan')],[0])['status']=='failed'
add('invalid_inputs_do_not_shrink_denominators',{'camera_rejections':5,'AUC_invalid_status':'failed','empty_and_invalid_point_sets_checked_above':True})

result={'passed':True,'groups':len(out),'numeric_cells':498,'checks':clean(out),
        'actual_execution':{'standard_library_only':True,'neural_model_calls':0,'training_updates':0,'upstream_code_execution':0,'GPU_calls':0,'cloud_fees':0},
        'scope':'Original finite arithmetic and historical selected values, not model reproduction or measured reconstruction quality.'}
with Path(sys.argv[1]).open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
print(json.dumps({'passed':True,'groups':len(out),'numeric_cells':498,'camera_cases':45,'metric_cases':45,'AUC_cases':12}))
