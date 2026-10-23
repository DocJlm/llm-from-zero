"""Original strict scalar/CSR reference. This is not a vendor GPU kernel."""
import math
from common import integer,digest

def softmax(x):
    if not x or not all(type(v) in (int,float) and math.isfinite(v) for v in x):raise ValueError('finite nonempty logits required')
    m=max(x);e=[math.exp(v-m) for v in x];z=math.fsum(e)
    return [v/z for v in e]
def lse(x):
    p=softmax(x);m=max(x)
    return m+math.log(math.fsum(math.exp(v-m) for v in x))
def pick(scores,query_position,block_size,topk):
    if not integer(block_size,1) or not integer(topk,1) or not integer(query_position,0,len(scores)-1):raise ValueError('selection geometry')
    if not all(type(x) in (int,float) and math.isfinite(x) for x in scores):raise ValueError('nonfinite score')
    current=query_position//block_size
    maxima=[max(scores[b*block_size:min((b+1)*block_size,query_position+1)]) for b in range(current+1)]
    ordered=sorted(range(current),key=lambda b:(-maxima[b],b))
    return sorted([current]+ordered[:min(topk,current+1)-1])
def support(blocks,position,block_size):
    return [j for b in blocks for j in range(b*block_size,min((b+1)*block_size,position+1))]
def attention(scores,values,ids):
    if not ids or ids!=sorted(set(ids)) or not all(integer(i,0,len(scores)-1) for i in ids):raise ValueError('attention support')
    if len(values)!=len(scores) or not all(type(v) in (float,int) and math.isfinite(v) for v in values):raise ValueError('attention values')
    x=[scores[j] for j in ids];p=softmax(x)
    return math.fsum(w*values[j] for w,j in zip(p,ids)),lse(x)
def combine(parts):
    if not parts or not all(len(p)==2 and all(math.isfinite(v) for v in p) for p in parts):raise ValueError('partial outputs')
    z=lse([p[1] for p in parts]);return math.fsum(o*math.exp(s-z) for o,s in parts),z

def geometry(q_lengths,kv_lengths,offsets,block_size,topk):
    if not isinstance(q_lengths,list) or not q_lengths or not(len(q_lengths)==len(kv_lengths)==len(offsets)):raise ValueError('batch lengths')
    if not integer(block_size,1) or not integer(topk,1):raise ValueError('block/topk')
    for q,k,o in zip(q_lengths,kv_lengths,offsets):
        if not integer(q,1) or not integer(k,1) or not integer(o,0) or o+q>k:raise ValueError('invalid logical lengths/offset')
    counts=[(k+block_size-1)//block_size for k in kv_lengths]
    return [[b,k] for k in range(max(counts)) for b in range(len(counts)) if k<counts[b]]
def validate_selections(selections,q_lengths,kv_lengths,offsets,block_size,topk):
    rows=geometry(q_lengths,kv_lengths,offsets,block_size,topk)
    if len(selections)!=len(q_lengths) or not selections[0]:raise ValueError('selection batch/groups')
    groups=len(selections[0])
    for b,s in enumerate(selections):
        if len(s)!=groups:raise ValueError('group count')
        for g in s:
            if len(g)!=q_lengths[b]:raise ValueError('query count')
            for q,ids in enumerate(g):
                current=(q+offsets[b])//block_size
                if not isinstance(ids,list) or not ids or len(ids)>topk or not all(integer(i,0,current) for i in ids):raise ValueError('block range/budget')
                if ids!=sorted(set(ids)) or current not in ids:raise ValueError('duplicate/unsorted/missing current block')
    return rows,groups
def to_csr(selections,q_lengths,kv_lengths,offsets,block_size,topk):
    rows,groups=validate_selections(selections,q_lengths,kv_lengths,offsets,block_size,topk)
    pointers=[];payload=[]
    for g in range(groups):
        ptr=[0];qs=[]
        for b,k in rows:
            qs.extend(q for q in range(q_lengths[b]) if k in selections[b][g][q]);ptr.append(len(qs))
        pointers.append(ptr);payload.append(qs)
    return {'schema':'strict-csr-v1','q_lengths':q_lengths,'kv_lengths':kv_lengths,'offsets':offsets,'block_size':block_size,'topk':topk,'groups':groups,'row_keys':rows,'row_ptr':pointers,'query_indices':payload}
def from_csr(c):
    keys={'schema','q_lengths','kv_lengths','offsets','block_size','topk','groups','row_keys','row_ptr','query_indices'}
    if not isinstance(c,dict) or set(c)!=keys or c['schema']!='strict-csr-v1':raise ValueError('CSR schema')
    rows=geometry(c['q_lengths'],c['kv_lengths'],c['offsets'],c['block_size'],c['topk'])
    groups=c['groups']
    if not isinstance(c['row_keys'],list) or not all(isinstance(x,list) and len(x)==2 and all(integer(v,0) for v in x) for x in c['row_keys']):raise ValueError('CSR row identity types')
    if not integer(groups,1) or rows!=c['row_keys'] or len(c['row_ptr'])!=groups or len(c['query_indices'])!=groups:raise ValueError('CSR layout')
    sel=[[[[] for _ in range(n)] for _ in range(groups)] for n in c['q_lengths']]
    for g in range(groups):
        p=c['row_ptr'][g];qs=c['query_indices'][g]
        if len(p)!=len(rows)+1 or not all(integer(x,0,len(qs)) for x in p) or p[0]!=0 or p[-1]!=len(qs) or p!=sorted(p):raise ValueError('CSR pointers')
        for j,(b,k) in enumerate(rows):
            members=qs[p[j]:p[j+1]]
            if not all(integer(x,0,c['q_lengths'][b]-1) for x in members) or members!=sorted(set(members)):raise ValueError('CSR query range/order')
            for q in members:sel[b][g][q].append(k)
    validate_selections(sel,c['q_lengths'],c['kv_lengths'],c['offsets'],c['block_size'],c['topk'])
    return sel
def checkpoint(c):
    from_csr(c)
    return {'schema':'csr-checkpoint-v1','state':c,'sha256':digest(c)}
def restore(e):
    if set(e)!={'schema','state','sha256'} or e['schema']!='csr-checkpoint-v1' or digest(e['state'])!=e['sha256']:raise ValueError('checkpoint digest/schema')
    from_csr(e['state']);return e['state']
def teacher_distribution(head_logits,ids):
    if not head_logits:raise ValueError('teacher heads')
    ps=[softmax([row[i] for i in ids]) for row in head_logits]
    return [math.fsum(p[j] for p in ps)/len(ps) for j in range(len(ids))]
def kl_teacher_student(teacher,student_logits):
    if len(teacher)!=len(student_logits) or not teacher or not all(math.isfinite(p) and p>=0 for p in teacher) or abs(math.fsum(teacher)-1)>1e-10:raise ValueError('teacher distribution')
    z=lse(student_logits)
    return math.fsum(p*(math.log(p)-(x-z)) for p,x in zip(teacher,student_logits) if p>0)
