"""Original arithmetic/finite counterexamples; no model, dataset benchmark, or training."""
from pathlib import Path
import itertools,json,math
D=Path(__file__).parent
rows=[]
def record(name,value):rows.append({'name':name,'result':value})
def kl(p,q):
    assert len(p)==len(q) and math.isclose(sum(p),1) and math.isclose(sum(q),1)
    return sum(a*math.log(a/b) for a,b in zip(p,q) if a)
t=[.49,.49,.02];s=[.98,.01,.01]
assert kl(t,t)==0 and kl(t,s)>kl(s,t)>0
record('KL_direction',{'teacher_to_student':kl(t,s),'student_to_teacher':kl(s,t),'identical':kl(t,t)})
# An unseen student prefix can remain wrong under a teacher-only prefix distribution.
teacher_prefix={'correct':1.0,'mistake':0.0};student_prefix={'correct':.75,'mistake':.25}
record('prefix_distribution',{'teacher_only_wrong_prefix_mass':teacher_prefix['mistake'],'student_wrong_prefix_mass':student_prefix['mistake']})
def reward(score,ref_len,out_len):
    if ref_len<=0 or out_len<0 or not 0<=score<=100:raise ValueError('invalid score or length')
    return max(score/100-min(.5*abs(ref_len-out_len)/ref_len,.5),0)
assert math.isclose(reward(80,20,10),.55) and math.isclose(reward(80,20,40),.3)
assert reward(0,20,20)==0 and reward(100,20,20)==1
record('length_penalty',[{'score':80,'reference':20,'output':n,'reward':reward(80,20,n)} for n in [0,10,20,30,40,80]])
try:reward(80,0,0)
except ValueError:record('zero_reference_rejected',True)
else:raise AssertionError('undefined denominator accepted')
# Every exactly-one-zero four-weight ternary block has one unique five-bit code.
def pack(block):
    if len(block)!=4 or block.count(0)!=1 or any(x not in [-1,0,1] for x in block):raise ValueError('not the sparse alphabet')
    pos=block.index(0);signs=[int(x>0) for x in block if x]
    return (pos<<3)|sum(b<<i for i,b in enumerate(signs))
def unpack(code):
    if not 0<=code<32:raise ValueError('not five bits')
    pos=code>>3;signs=iter([1 if code&(1<<i) else -1 for i in range(3)])
    return tuple(0 if i==pos else next(signs) for i in range(4))
blocks=[b for b in itertools.product([-1,0,1],repeat=4) if b.count(0)==1]
assert len(blocks)==32 and {pack(b) for b in blocks}==set(range(32))
assert all(unpack(pack(b))==b for b in blocks)
record('sparse_ternary_32_roundtrips',{'states':32,'bits_per_weight':5/4,'unrestricted_states':3**4,'unrestricted_fixed_bits':math.ceil(math.log2(3**4))})
rejected=0
for b in [(0,0,1,1),(1,1,1,1),(0,1,1,2)]:
    try:pack(b)
    except ValueError:rejected+=1
assert rejected==3;record('invalid_sparse_blocks_rejected',rejected)
for name,a,b,total in [('7B',89.73,72.67,83.14),('30B',90.20,75.94,84.69)]:
    weighted=(a*4506+b*2838)/7344
    assert abs(weighted-total)<.01
    record('IFMT_weighted_'+name,{'weighted_from_rounded_columns':weighted,'unweighted':(a+b)/2,'published_total':total})
base=.5308;new=.6159
assert math.isclose((new-base)*100,8.51)
record('points_versus_relative',{'raw_difference':new-base,'hundred_scale_points':(new-base)*100,'relative_score_percent':100*(new-base)/base})
record('human_average_not_macro',{'one_point_five_published':2.74,'two_direction_macro':(3.01+2.61)/2,'missing_weights':True})
langs=33;zh={(i,j) for i in range(langs) for j in range(langs) if i!=j and (i==0 or j==0)};en={(i,j) for i in range(langs) for j in range(langs) if i!=j and (i==1 or j==1)}
assert len(zh)==len(en)==64 and len(zh&en)==2 and langs*(langs-1)==1056
record('overlapping_language_groups',{'all_directed':1056,'zh':64,'en':64,'intersection':2,'union':len(zh|en)})
record('ideal_weight_payload_bytes',{'1_8B_at_1_25bit':int(1.8e9*1.25/8),'1_8B_at_4bit':int(1.8e9*4/8),'excludes_scales_unquantized_tensors_container_and_runtime':True})
record('quantization_IFMT_point_drops',{'1_8B_Q4':69.36-63.47,'1_8B_2bit':69.36-58.99,'7B_Q4':83.14-75.11})
record('generation_budget',{'six_candidates_plus_fusion_sequences':7,'six_by_40_plus_fusion_42_output_tokens':6*40+42,'single_output_42':42,'no_latency_inference':True})
# Failure-denominator example and joint criterion counterexample, entirely constructed.
semantics=[True,True,False,False];structure=[True,False,True,False]
assert sum(a and b for a,b in zip(semantics,structure))==1
record('joint_success_counterexample',{'semantic_rate':.5,'structure_rate':.5,'joint_rate':.25,'missing_output_counts_as_failure':True})
result={'passed':True,'groups':len(rows),'scope':'original scalar arithmetic and exhaustive finite encoding only','neural_forward':0,'autograd':0,'optimizer_updates':0,'model_inference':0,'items':rows}
with (D/'explanation-checks-v2.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
