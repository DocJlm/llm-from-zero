"""Original finite checks of read examples; no model/upstream implementation runs."""
from pathlib import Path
from collections import Counter
from itertools import combinations, product, permutations
from fractions import Fraction as F
import hashlib
import json
import math
import string
import sys

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
C = R / '.references/seed-vision-primary-v1'
raw = (D/'check-inputs.json').read_bytes()
I = json.loads(raw)
out = D/(sys.argv[1] if len(sys.argv) > 1 else 'mechanisms-v1.json')
assert out.parent.resolve() == D.resolve() and not out.exists()
for name, sha in I['pdfs'].items():
    assert hashlib.sha256((C/'papers'/f'{name}.pdf').read_bytes()).hexdigest() == sha
results = []

def add(name, evidence, boundary):
    results.append({'name':name, 'status':'passed', 'evidence':evidence, 'boundary':boundary})

clean = lambda s: Counter(c for c in s.upper() if c in string.ascii_uppercase)
assert all(clean(a) == clean(b) for a,b in I['seed_p52_anagrams'])
assert clean('LION JOB ENDING') != clean('LONDON BEIJIN')
add('anagram_letter_multiplicity', I['seed_p52_anagrams'], 'Verifies these four candidates, not uniqueness across a city lexicon.')

clues = I['seed_p53_clues']
valid_sets = [''.join(cs) for cs in combinations(string.ascii_uppercase, 5)
              if all(len(set(cs)&set(guess)) == n for guess,n in clues)]
assert valid_sets == ['CEHWY']
valid_orders = [''.join(cs) for cs in permutations(valid_sets[0])]
assert len(valid_orders) == 120 and 'CHEWY' in valid_orders and 'YWH EC'.replace(' ','') in valid_orders
add('letter_set_is_not_word_order', {'sets':valid_sets,'set_candidates':math.comb(26,5),'orders':len(valid_orders)},
    'English word selection requires a lexicon; letter-overlap constraints alone do not prove a unique ordering.')

puzzle = I['seed_p65_prime_puzzle']
digits = puzzle['digits']
def prime_digits(n, width):
    s = str(n)
    return len(s) == width and set(s) <= set(digits)
def valid_multiplication(a, b):
    return (prime_digits(a,3) and prime_digits(b,2) and prime_digits(a*(b%10),4)
            and prime_digits(a*(b//10),4) and prime_digits(a*b,5))
solutions = []
for cs in product(digits, repeat=5):
    a,b = int(''.join(cs[:3])),int(''.join(cs[3:]))
    if valid_multiplication(a,b): solutions.append([a,b,a*(b%10),a*(b//10),a*b])
# Separate arithmetic digit scan and numeric candidate enumeration.
def digit_scan(n, width):
    count = 0
    while n:
        if n%10 not in (2,3,5,7): return False
        n//=10
        count+=1
    return count == width
cross = [[a,b,a*(b%10),a*(b//10),a*b] for a in range(100,1000) for b in range(10,100)
         if all(digit_scan(n,w) for n,w in [(a,3),(b,2),(a*(b%10),4),(a*(b//10),4),(a*b,5)])]
assert solutions == cross == [[775,33,2325,2325,25575]]
assert not valid_multiplication(*puzzle['reported_wrong_answer'])
add('prime_digit_long_multiplication', {'input_combinations':4**5,'solutions':solutions,'wrong_product':325*77},
    'Blank place-value shift is not a filled zero circle; the final product may not contain zero. Uses manual puzzle transcription.')

grid = I['seed_p66_square_manual_grid']
V,H = grid['vertical_x_y0_y1'],grid['horizontal_y_x0_x1']
edges = set()
def edge(a,b): return tuple(sorted((a,b)))
for x,y0,y1 in V:
    for y in range(y0,y1): edges.add(edge((x,y),(x,y+1)))
for y,x0,x1 in H:
    for x in range(x0,x1): edges.add(edge((x,y),(x+1,y)))
squares = []
for side in range(1,6):
    for y in range(6-side):
        for x in range(6-side):
            required = {edge((x+i,y),(x+i+1,y)) for i in range(side)}
            required |= {edge((x+i,y+side),(x+i+1,y+side)) for i in range(side)}
            required |= {edge((x,y+i),(x,y+i+1)) for i in range(side)}
            required |= {edge((x+side,y+i),(x+side,y+i+1)) for i in range(side)}
            if required <= edges: squares.append((x,y,side))
interval_squares = []
for x0,x1 in combinations(range(6),2):
    for y0,y1 in combinations(range(6),2):
        if x1-x0 != y1-y0: continue
        if (all(any(x==xx and lo<=y0 and y1<=hi for x,lo,hi in V) for xx in (x0,x1))
            and all(any(y==yy and lo<=x0 and x1<=hi for y,lo,hi in H) for yy in (y0,y1))):
            interval_squares.append((x0,y0,x1-x0))
assert set(squares) == set(interval_squares)
assert len(squares) == 17 and Counter(s for _,_,s in squares) == {1:6,2:6,3:3,4:2}
assert (1,1,2) in squares and (0,0,5) not in squares
add('complete_square_boundaries', {'manual_grid':grid,'squares_x_y_side':squares,'count_by_side':dict(sorted(Counter(s for _,_,s in squares).items())),'total':len(squares),'paper_response_count_by_side':{'1':10,'2':4,'3':2,'4':1}},
    'Independent edge and interval enumeration agree for the manually transcribed ideal grid: total17 happens to equal the response, but its size breakdown differs. The caption calls this a failure; preserve this discrepancy. Not image recognition or official ground truth.')

series = F(1,2)/(1-F(1,4))
partial = sum(F(1,2)*F(1,4)**i for i in range(8))
assert series == F(2,3) and series-partial == F(2,3)*F(1,4)**8
height_blue = F(12)*2/3
height_gray = height_blue-2
base_gray = F(9)*2/height_gray
assert base_gray*2 == 6 and F(3)/height_blue != base_gray/height_gray
add('correct_geometry_answer_does_not_validate_every_reason', {'series_limit':str(series),'eight_term_remainder':str(series-partial),'blue_height':str(height_blue),'gray_height':str(height_gray),'rectangle_area':str(base_gray*2)},
    'Source response calls unequal-aspect triangles similar; equal final area does not repair that reason. Diagram dimensions transcribed manually.')

wall_a,wall_b = F(60000,1000),F(24000,100)
assert 60000>24000 and wall_a<wall_b
add('gpu_hours_do_not_order_wall_time', {'constructed_gpu_counts':[1000,100],'hours':[str(wall_a),str(wall_b)]},
    'GPU counts are invented counterexample inputs, not the paper hardware allocations, measured runtimes, or cost estimates.')

def figure_mask(spec, mode):
    groups=spec['groups_type_start_stop']
    slots={i:(kind,start,stop) for kind,start,stop in groups for i in range(start,stop)}
    mask=[]
    for q in range(14):
        kind,start,stop=slots[q]
        row=[]
        for k in range(14):
            k_kind,k_start,k_stop=slots[k]
            same_block=kind!='text' and start==k_start
            prefix=k<=q and (mode=='b' or k_kind!='noisy' or start==k_start)
            row.append(int(same_block or prefix))
        mask.append(row)
    return mask
ma=figure_mask(I['bagel_p31_mask_a'],'a')
mb=figure_mask(I['bagel_p31_mask_b'],'b')
for mode,mask in [('a',ma),('b',mb)]:
    assert [''.join(map(str,row)) for row in mask] == I[f'bagel_p31_mask_{mode}']['manual_rows']
assert ma[3][4] == 1 and ma[3][5] == ma[3][7] == 0
assert ma[12][5] == ma[12][7] == 1 and ma[12][3] == ma[9][3] == 0
assert mb[10][4] == mb[4][7] == 1 and mb[4][10] == 0
add('two_diagram_attention_protocols', {'shape_each':[14,14],'matched_diagram_cells':392,'mask_a':ma,'mask_b':mb},
    'Original diagram-derived implementation only; not the BAGEL public mask builder or full multilayer equivalence. Mode a hides past noisy keys; mode b uses earlier noisy groups.')

recipe=I['bagel_p10_training']
assert all(sum(row)==100 for row in recipe['sampling_percent'])
interleaved=[sum(row[3:]) for row in recipe['sampling_percent']]
assert interleaved == [0,25,45,60]
seen=sum(map(F,recipe['seen_B_tokens']))/1000
stock=sum(map(F,recipe['stock_T_tokens_p7']))
assert seen == F('5.1776') and stock == F('5.1')
add('sampling_stock_and_seen_are_different', {'sampling_row_totals':[100]*4,'interleaved_percent':interleaved,'seen_T':float(seen),'stock_T':float(stock)},
    'Rounded disclosed stage totals and corpus stock have different meanings; neither quotient establishes dataset epochs or unique tokens.')

coverage=[]
for row in I['bagel_p19_answered_subset']:
    cov=F(row['answered'],row['total']); conditional=F(row['conditional_score'])
    lower=cov*conditional
    upper=lower+(1-cov)*100
    assert lower <= conditional <= upper
    coverage.append({**row,'coverage_percent':float(cov*100),'zero_for_unanswered_hypothetical':float(lower),'hundred_for_unanswered_hypothetical':float(upper)})
assert round(coverage[0]['zero_for_unanswered_hypothetical'],1)==71.7
assert round(coverage[1]['zero_for_unanswered_hypothetical'],1)==57.4
add('answered_subset_and_full_denominator', coverage,
    'Assumes an equally weighted 0–100 mean over reported answered cases. Published scores are rounded; bounds/zero fill are illustrative reaggregation, not new empirical scores or a known benchmark aggregation implementation.')

deltas={name:float(F(after)-F(before)) for name,before,after in I['bagel_kris_p34_and_eval_document']}
assert deltas['overall']>0 and all(v<0 for k,v in deltas.items() if k!='overall')
rise=[F('6.1111'),F('11.9444')]
assert F('38.444444') != rise[0]
add('overall_improvement_can_hide_declines', {'KRIS_delta_points':deltas,'RISE_accuracy_percent_rounded':[round(float(x),1) for x in rise],'RISE_non_CoT_score_percentage':38.444444},
    'Historical values from fixed report/EVAL.md. Different metric columns, conditions, and judge versions must stay separate; no inferred causal effect.')

baseline,peak=F(70),F(80)
absolute=F(85,100)*peak
gain=baseline+F(85,100)*(peak-baseline)
assert absolute<baseline<gain<peak
add('eighty_five_percent_peak_is_not_eighty_five_percent_gain', {'constructed_baseline':70,'constructed_peak':80,'absolute_threshold':float(absolute),'gain_threshold':float(gain)},
    'Constructed example, not digitization of Figure7. Nonzero baseline and changing training mixture/resolution prevent treating the chosen threshold as a universal emergence law.')

outer=json.loads((C/'model/bagel/config.json').read_bytes())
llm=json.loads((C/'model/bagel/llm_config.json').read_bytes())
vit=json.loads((C/'model/bagel/vit_config.json').read_bytes())
assert outer['max_latent_size']==32 and outer['timestep_shift']==1
assert outer['llm_config']['qk_norm'] is True and 'qk_norm' not in llm
assert llm['hidden_size']//llm['num_attention_heads']==128
assert llm['num_attention_heads']//llm['num_key_value_heads']==7
assert llm['use_sliding_window'] is False
assert vit['image_size']//vit['patch_size']==70
add('saved_config_scope', {'head_dimension':128,'query_heads_per_KV_head':7,'ViT_nominal_grid':[70,70],'outer_latent_max':32,'TRAIN_full_checkpoint_guidance':64,'outer_timestep_shift':1,'paper_SFT_shift':4,'standalone_qk_norm':'absent','nested_qk_norm':True},
    'Structure arithmetic only; runtime overrides and actual initialization require selected implementation reading. Missing field does not mean false.')

seed_license=(C/'code/seedvl/LICENSE').read_text('utf-8')
bagel_license=(C/'code/bagel/LICENSE').read_text('utf-8')
assert seed_license==bagel_license
add('license_text_deduplication', {'canonical_text_equal':True,'source_byte_hashes':{name:hashlib.sha256((C/f'code/{name}/LICENSE').read_bytes()).hexdigest() for name in ['seedvl','bagel']}},
    'Only maps the duplicate repository license text to a previously read source; does not resolve all linked weight/data/media licenses.')

payload={'status':'passed','groups':len(results),'source_input_sha256':hashlib.sha256(raw).hexdigest(),
         'results':results,'model_calls':0,'upstream_code_runs':0,'training_runs':0,'GPU_runs':0,
         'paid_cloud_usage':0,'new_model_benchmark_results':0}
with out.open('x',encoding='utf-8',newline='\n') as f:
    json.dump(payload,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'status':'passed','groups':len(results),'prime_solutions':solutions,'square_total':len(squares),'squares_by_side':dict(Counter(s for _,_,s in squares)),'output':out.name}))
