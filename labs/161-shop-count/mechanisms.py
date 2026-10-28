"""Original finite formulas and structural examples, no trained network or library model."""
from fractions import Fraction as F
import math
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def matvec(a,x):return [dot(row,x) for row in a]
def softmax(x):
 ex=[math.exp(v-max(x)) for v in x];return [v/sum(ex) for v in ex]
def image_geometry(h,w):
 if type(h) is not int or type(w) is not int or h<=0 or w<=0 or h%28 or w%28:
  raise ValueError('positive dimensions aligned to 28 are required')
 mh,mw=h//28,w//28
 return {'height':h,'width':w,'raw_patches':(h//14)*(w//14),'image_vectors':mh*mw,'language_tokens':mh*(mw+1),'IMG_BREAK':mh-1,'IMG_END':1}
def report():
 groups=[]
 def add(name,**data):groups.append({'name':name,**data})
 # Importance order is not execution order.
 x=[1,2];layer0=[[1,2],[0,1]];layer1=[[1,0],[1,1]]
 normal=matvec(layer1,matvec(layer0,x));wrong=matvec(layer0,matvec(layer1,x))
 add('layer_order',importance_selected=[1,0],execution_order=[0,1],output=normal,reordered_output=wrong)
 # Positive magnitudes chosen so taking reciprocal changes ranking.
 ratios=[F(6,5),F(2),F(1,2)];reciprocal=[1/x for x in ratios]
 add('layer_score_direction',output_over_input=[float(x) for x in ratios],selected=sorted(range(3),key=lambda i:-ratios[i])[:2],
     inverse_selected=sorted(range(3),key=lambda i:-reciprocal[i])[:2],zero_norm_floor=1e-12)
 x=[1.,-2.];gate=[[1.,0.],[0.,1.],[1.,1.]];up=[[2.,1.],[1.,-1.],[1.,0.]];down=[[1.,2.,3.],[-1.,0.,2.]]
 hidden=[a/(1+math.exp(-a))*b for a,b in zip(matvec(gate,x),matvec(up,x))];keep=[2,0]
 pruned=matvec([[row[i] for i in keep] for row in down],[hidden[i] for i in keep])
 wrong=matvec([[row[i] for i in reversed(keep)] for row in down],[hidden[i] for i in keep])
 add('SwiGLU_axes',kept_channels=keep,original=matvec(down,hidden),pruned=pruned,
     masked=matvec(down,[v if i in keep else 0. for i,v in enumerate(hidden)]),mismatched_down=wrong,formula_evaluations=4)
 u=[[F(3,5),F(-4,5)],[F(4,5),F(3,5)]];g=[F(2),F(1)];x=[F(1),F(2)]
 rotate_then_gain=[a*b for a,b in zip(g,matvec(u,x))];gain_then_rotate=matvec(u,[a*b for a,b in zip(g,x)])
 add('shared_basis_norm_boundary',orthogonal_gram=[[float(dot([row[i] for row in u],[row[j] for row in u])) for j in range(2)] for i in range(2)],
     diagonal_gain_after_rotation=[float(v) for v in rotate_then_gain],rotation_after_diagonal_gain=[float(v) for v in gain_then_rotate],lossless_RMSNorm_claim=False)
 teacher=[.6,.3,.1];student=softmax([.5,-.25,.1]);soft_grad=[q-p for q,p in zip(student,teacher)];hard_grad=[student[0]-1,*student[1:]]
 kl=sum(p*math.log(p/q) for p,q in zip(teacher,student));ce=-sum(p*math.log(q) for p,q in zip(teacher,student));entropy=-sum(p*math.log(p) for p in teacher)
 add('soft_teacher_tail',teacher=teacher,student=student,forward_KL=kl,soft_CE=ce,teacher_entropy=entropy,soft_gradient=soft_grad,hard_gradient=hard_grad,training_steps=0)
 add('cascade_identity',stages=[{'student':'medium','init':'teacher-pruned','teacher':'teacher-fixed'},
     {'student':'small','init':'medium-recovered-pruned','teacher':'teacher-fixed'}],wrong_teacher='medium-recovered',source_checkpoint_is_not_teacher=True)
 positions=[0,16383,16384,32767,32768,262143]
 add('position_temperature',positions=positions,query_scale=[1+.1*math.log1p(p//16384) for p in positions],key_scale=1.,value_scale=1.)
 # Index ordering is independently visible, not opaque tensor reshaping.
 image_grid=[[[100*c+10*h+w for c in range(2)] for w in range(4)] for h in range(2)]
 merged=[[image_grid[h][w+base][c] for c in range(2) for h in range(2) for w in range(2)] for base in [0,2]]
 add('image_merge_order',original_grid=[2,4,2],merged_channel_then_patch=merged,
     packed_image_sizes=[4,2],visibility=[[int((i<4)==(j<4)) for j in range(6)] for i in range(6)])
 geom=[]
 for h,w in [(28,28),(224,448),(1540,1540)]:
  geom.append(image_geometry(h,w))
 rejected=False
 try:image_geometry(0,1540)
 except ValueError:rejected=True
 add('image_placeholders',cases=geom,invalid_zero_dimension_rejected=rejected)
 resources=[]
 for name,L,d,f in [('teacher',6,96,192),('medium',4,64,128),('small',2,48,96)]:
  attention=2*d*(4*16)+2*d*(2*16);parameters=L*(attention+3*d*f+2*d)+d+2*33*d
  resources.append({'name':name,'parameters':parameters,'FP32_optimizer_tensor_lower_bound_bytes':16*parameters,'KV_B1_FP32_T41_bytes':2*L*2*16*41*4})
 add('resource_budget',models=resources,DDP=[{'ranks':p,'micro':2,'accum':16//p,'global_batch':32} for p in [1,2,4,8]],
     teacher_attention_scores_micro4_T41_bytes=645504,logits_global32_bytes=4224,measured_peak_memory=False)
 add('answer_budget',context=262144,input_tokens=100,image_related_tokens=3080,requested_new_tokens=262144,
     safe_max_new_tokens=262144-100-3080,request_fits=False)
 return {'kind':'original_finite_formulas_not_training','groups':groups,'training_steps':0,'pretrained_weights':0,'GPU_calls':0}
