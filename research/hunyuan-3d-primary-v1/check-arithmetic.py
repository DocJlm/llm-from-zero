from pathlib import Path
from fractions import Fraction as F
import json,math
D=Path(__file__).resolve().parent;rows=[]
def record(name,values):rows.append({'name':name,**values})
# Original arithmetic derived from explicitly read formulas, not upstream model execution.
schedule=[]
for t in [0,250,500,750,1000]:
    w=F(2)+16*F(t,1000)**5;schedule.append({'t':t,'front':float(w),'back':float(w/2)})
assert schedule[0]['front']==2 and schedule[2]['front']==2.5 and schedule[-1]['front']==18
assert all(a['front']<b['front'] for a,b in zip(schedule,schedule[1:]))
record('3d1_view_guidance',{'rows':schedule,'inference_direction':'decreasing diffusion t, guidance decreases'})
low=3*64**2*1024;high=3*256**2*120
assert high/low==1.875 and (256**2/64**2)**2==256
record('3d1_triplane_storage_and_attention',{'low_elements':low,'high_elements':high,'feature_element_ratio':high/low,'hypothetical_high_grid_attention_pair_ratio':256,'not_measured_memory_or_speed':True})
assert 3*320==960 and 2*320==640 and 3*512==1536 and 2*512==1024
record('3d1_view_grid',{'views':6,'lite':[960,640],'standard':[1536,1024]})
def iou(a,b):return F(len(a&b),len(a|b)) if a|b else F(1)
truth=set(range(8));prediction=set(range(6))|{8,9}
assert iou(truth,prediction)==F(3,5)
record('occupancy_iou_counterexample',{'intersection':6,'union':10,'IoU':float(iou(truth,prediction)),'not_semantic_similarity':True})
cover={'front':{0,1,2},'side':{2,3,4},'back':{4,5,6},'top':{1,4,7},'redundant':{0,1}}
selected={'front'};union=cover['front'];gains={k:len(v-union) for k,v in cover.items() if k not in selected}
assert gains=={'side':2,'back':3,'top':2,'redundant':0}
record('3d2_new_UV_coverage',{'gains':gains,'selected_next':'back','count_not_camera_angle':True,'illustrative_texels':True})
for a in cover.values():
    for b in cover.values():assert a-(a&b)==a-b
record('3d2_coverage_set_identity',{'all_set_pairs':25,'identity':'A minus (A intersect B) equals A minus B'})
x0=F(-2);x1=F(3);velocity=x1-x0;x=x0
for _ in range(4):x+=F(1,4)*velocity
assert x==x1
record('3d2_affine_flow_direction',{'noise':float(x0),'data':float(x1),'velocity':float(velocity),'euler_final':float(x),'constant_reference_not_learned_model':True})
# 2.1 paper sign(winding) is insufficient: exact outside winding zero would return zero distance.
inside_sign=-1 if 1>F(1,2) else 1;outside_sign=-1 if 0>F(1,2) else 1
assert inside_sign==-1 and outside_sign==1
record('3d21_SDF_sign_contract',{'convention':'negative inside, positive outside','correct_inside':-0.25,'correct_outside':0.25,'literal_sign_winding_outside':0.0,'literal_formula_failure_is_document_issue':True})
points=[(0.,0.,0.),(2.,0.,0.),(2.,1.,0.)]
centroid=tuple(sum(p[i] for p in points)/3 for i in range(3));box=(1.,.5,0.)
assert centroid!=box
record('3d21_normalization_counterexample',{'centroid':centroid,'AABB_center':box,'same_transform':False,'both_preserve_aspect_only_with_uniform_scale':True})
assert 4*24==96 and 124928*2==249856 and 249856*2==499712
record('3d21_sampling_counts',{'texture_views_per_asset':96,'shape_condition_cameras':150,'two_surface_groups':249856,'two_SDF_groups_if_intended':499712,'pseudocode_missing_uniform_assignment_not_repaired_by_count':True})
# Same correspondence weights, different values => aligned lookup need not mean equal materials.
attn=[[F(3,4),F(1,4)],[F(1,4),F(3,4)]];albedo=[F(1),F(0)];mr=[F(0),F(1)]
apply=lambda v:[sum(a*b for a,b in zip(row,v)) for row in attn]
a=apply(albedo);b=apply(mr);assert a!=b and a==[F(3,4),F(1,4)]
record('3d25_shared_attention_not_equal_output',{'weights':[[float(v) for v in r] for r in attn],'albedo':[float(v) for v in a],'MR':[float(v) for v in b]})
assert F(768**2,512**2)==F(9,4)
record('3d25_resolution',{'pixel_ratio':2.25,'hypothetical_full_attention_pair_ratio':5.0625,'not_full_UNet_memory_prediction':True})
better=F('72.25');same=F('19.48');inferior=100-better-same
assert inferior==F('8.27')
record('3d25_preference_denominator',{'better_percent':float(better),'same_percent':float(same),'inferior_percent':float(inferior),'better_to_inferior_ratio':float(better/inferior),'not_quality_multiplier':True})
assert F('.0771')<F('.0799') and F('.1303')<F('.1308') and F('.1306')<F('.1308')
record('reported_metric_exceptions',{'3d2_ULIP_T_not_best':True,'3d2_ULIP_I_not_best':True,'3d25_ULIP_I_not_best':True,'3d25_Uni3D_I_tie':F('.3151')==F('.3151')})
result={'passed':True,'groups':len(rows),'checks':rows,'neural_calls':0,'optimizer_updates':0,'GPU':0,'implementation_scope':'original standard-library arithmetic; not upstream-code or model reproduction'}
with (D/'arithmetic-results.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'groups':len(rows),'neural_calls':0}))
