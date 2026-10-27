"""Original finite mechanism examples. No neural training or upstream imports."""
from fractions import Fraction
from itertools import combinations, permutations, product
import math
from common import require

def direct(q, window):
    return list(range(max(0,q-window+1),q+1))

def reach(q, window, layers):
    positions = {q}
    for _ in range(layers):
        positions = {k for p in positions for k in direct(p,window)}
    return sorted(positions)

class Ring:
    def __init__(self, capacity):
        self.capacity = capacity
        self.slots = [None]*capacity
        self.next = 0

    def append(self, value):
        self.slots[self.next % self.capacity] = (self.next,value)
        self.next += 1

    def valid(self):
        return sorted(x for x in self.slots if x is not None and x[0]>=self.next-self.capacity)

    def reset(self):
        self.slots = [None]*self.capacity
        self.next = 0

def weighted(q, rows):
    weights = [1+((q+1)*(position+2))%7 for position,value in rows]
    return sum((Fraction(w,sum(weights))*value for w,(_,value) in zip(weights,rows)),Fraction())

def chunked(values, window, sizes):
    # Read old cache before writing this chunk. Early queries need its old entries.
    ring = Ring(window); answer = []; start = 0
    for size in sizes:
        chunk = list(enumerate(values[start:start+size],start))
        available = ring.valid()+chunk
        for q,value in chunk:
            visible = [(p,v) for p,v in available if q-window<p<=q]
            answer.append(weighted(q,visible))
        for _,value in chunk: ring.append(value)
        start += size
    require(start==len(values), 'chunk partition')
    return answer

def softmax(xs):
    m=max(xs); exps=[math.exp(x-m) for x in xs]; total=sum(exps)
    return [x/total for x in exps]

def top2(logits, outputs):
    chosen=sorted(range(len(logits)),key=lambda i:(-logits[i],i))[:2]
    weights=softmax([logits[i] for i in chosen])
    mixed=[sum(w*outputs[i][j] for i,w in zip(chosen,weights)) for j in range(len(outputs[0]))]
    return chosen, weights, mixed

def generate_fixed(sequence, max_new_tokens, eos=2):
    generated=[]
    for value in sequence[:max_new_tokens]:
        generated.append(value)
        if value==eos: break
    return generated

def checks():
    mask_cases=reach_cases=0
    for n,w in product(range(1,25),range(1,9)):
        for q in range(n):
            # Independent cell-wise predicate vs interval enumeration.
            matrix_row=[k for k in range(n) if k<=q and q-k<w]
            require(matrix_row==direct(q,w),'direct mask')
            mask_cases+=1
            for layers in range(1,5):
                require(reach(q,w,layers)==list(range(max(0,q-layers*(w-1)),q+1)),'layer reach')
                reach_cases+=1
    ring_prefixes=0; chunk_cases=0
    for w in range(1,9):
        ring=Ring(w)
        for q in range(32):
            ring.append(100+q)
            require(ring.valid()==[(k,100+k) for k in direct(q,w)],'ring identity')
            require(ring.slots[q%w]==(q,100+q),'slot identity')
            ring_prefixes+=1
        ring.reset();require(ring.valid()==[],'reset identity')
        for length in range(1,25):
            values=[(i*3)%11-5 for i in range(length)]
            full=[weighted(q,[(k,values[k]) for k in range(length) if k<=q and q-k<w]) for q in range(length)]
            partitions=[[length],[1]*length]
            for cut in range(1,length): partitions.append([cut,length-cut])
            for parts in partitions:
                require(chunked(values,w,parts)==full,'chunk output')
                chunk_cases+=1
    rings=[Ring(3),Ring(3)]
    for ring,values in zip(rings,[[10,20,30,40],[100,200]]):
        for value in values:ring.append(value)
    require(rings[0].valid()==[(1,20),(2,30),(3,40)] and rings[1].valid()==[(0,100),(1,200)],'batch isolation')
    rows=[(4,2),(5,9),(6,-1)]
    base=weighted(7,rows)
    for p in permutations(rows):require(weighted(7,p)==base,'KV physical permutation')
    witness=Ring(3)
    for i in range(7):witness.append(100+i)
    logits=[3,1,-1,0,-2,2,-3,-4]
    outputs=[[1,0],[0,1],[2,1],[-1,2],[1,-2],[3,1],[-2,-1],[0,3]]
    chosen,weights,mixed=top2(logits,outputs)
    full_weights=softmax(logits);wrong_mass=sum(full_weights[i] for i in chosen)
    wrong=[sum(full_weights[i]*outputs[i][j] for i in chosen) for j in range(2)]
    require(chosen==[0,5] and abs(sum(weights)-1)<1e-14 and wrong_mass<1,'top2 normalization')
    require(top2([0]*8,outputs)[0]==[0,1],'teaching tie rule')
    # Nonlinearity makes gating before the expert different from gating its output.
    require((Fraction(1,4)*2)**2 != Fraction(1,4)*2**2,'input/output gate distinction')
    ordered=list(permutations(range(8),2));pairs=list(combinations(range(8),2))
    first_same=sum(a[0]==b[0] for a,b in product(ordered,repeat=2))
    intersect=sum(bool(set(a)&set(b)) for a,b in product(pairs,repeat=2))
    exact=sum(a==b for a,b in product(pairs,repeat=2))
    require(Fraction(first_same,len(ordered)**2)==Fraction(1,8),'first-choice denominator')
    require(Fraction(intersect,len(pairs)**2)==Fraction(13,28),'overlap denominator')
    require(Fraction(exact,len(pairs)**2)==Fraction(1,28),'set denominator')
    parameters={}
    for name,width,experts,selected in [('dense128',128,1,1),('dense256',256,1,1),('dense1024',1024,1,1),('moe8top2',128,8,2)]:
        shared=2*22*64+5*64+2*(64*64+2*64*16+64*64)+(2*64*experts if experts>1 else 0)
        one=2*3*64*width
        parameters[name]={'resident':shared+experts*one,'active_convention':shared+selected*one}
    return {'kind':'finite_arithmetic_not_model_execution','groups':[
        {'name':'causal_window','rows_checked':mask_cases,'q5_W3_correct':[3,4,5],'historical_extra_lower_cell':[2,3,4,5]},
        {'name':'layer_reach','cases':reach_cases,'q15_W4_L2':reach(15,4,2),'W16_L2_span':31},
        {'name':'ring_cache','prefixes':ring_prefixes,'resets':8,'batch_streams':2,'KV_permutations':6,
         'q6_W3_slots':[list(x) for x in witness.slots],'permuted_query_value':[base.numerator,base.denominator]},
        {'name':'chunked_prefix','exact_rational_cases':chunk_cases,'chunk_sizes_include_single_full_and_every_two_part_split':True},
        {'name':'top2','chosen':chosen,'weights':[round(x,12) for x in weights],'sum_weights':round(sum(weights),12),'output':[round(x,12) for x in mixed],
         'wrong_mass':round(wrong_mass,12),'wrong_output':[round(x,12) for x in wrong],'tie_chosen':[0,1],'empty_experts':[i for i in range(8) if i not in chosen]},
        {'name':'gate_placement','x':2,'weight':0.25,'square_of_weighted_input':0.25,'weighted_square_output':1.0},
        {'name':'routing_denominators','ordered_pairs':3136,'first_same_count':first_same,'unordered_pairs':784,
         'intersect_count':intersect,'same_set_count':exact,'first_same':[1,8],'intersect':[13,28],'same_set':[1,28],
         'token_inclusion':[2,8],'assignment_share':[1,8]},
        {'name':'generation_budget','sequence':[14,2,18,19],'budget0':generate_fixed([14,2,18,19],0),
         'budget1':generate_fixed([14,2,18,19],1),'budget4':generate_fixed([14,2,18,19],4),'includes_EOS':True},
        {'name':'parameter_inventory','models':parameters},
        {'name':'resource_arithmetic','FP32_one_attention_copy_bytes':2*4*4*256**2*4,
         'FP32_KV_per_sequence_T256_bytes':2*2*256*16*4,'FP32_KV_per_sequence_W16_bytes':2*2*16*16*4,
         'model_BF16_parameters_only_bytes':46702792704*2,'not_peak_memory':True}]}
