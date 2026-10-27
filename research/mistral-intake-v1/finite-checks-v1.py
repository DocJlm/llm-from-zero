"""Original finite diagnostics. No model, upstream code, GPU or benchmark run."""
from pathlib import Path
from collections import Counter
from decimal import Decimal
from fractions import Fraction
from itertools import permutations
import hashlib, json, math, re

if not __debug__:
    raise RuntimeError('Assertions must remain enabled.')
R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
S = R/'.references/mistral-intake-v1'
outpath = D/'finite-checks-v1.json'
assert not outpath.exists()
checks = []
def add(name, result): checks.append({'name':name, 'passed':True, **result})

acquired = [json.loads(x) for x in (D/'acquired.jsonl').read_text('utf8').splitlines()]
for row in acquired:
    b = (R/row['path']).read_bytes()
    assert row['status_code'] == 200 and len(b) == row['bytes'] and hashlib.sha256(b).hexdigest() == row['sha256']
add('download_identity', {'records':len(acquired)})
fixtures = json.loads((D/'selected-cells.json').read_bytes())
tables = {x['name']:x for x in fixtures['tables']}
count = 0
for table in tables.values():
    txt = (S/table['paper']/f"p{table['page']:02d}.txt").read_text('utf8')
    numbers = {Decimal(s) for s in re.findall(r'\d+(?:\.\d+)?', txt)}
    for row in table['rows'].values():
        for value in row:
            assert Decimal(str(value)) in numbers, (table['name'],value)
            count += 1
assert count == 217
add('selected_cells_presence', {'cells':count, 'not_a_machine_proof_of_row_column_provenance':True,
    'row_column_provenance':'Manual transcription from actually viewed originals; textual presence is only a second sanity check.'})

def kv(tokens, heads): return 2*32*tokens*heads*128*2
assert kv(4096,8) == 536870912 and kv(32768,8) == 4294967296 and kv(32768,32) == 17179869184
assert kv(32768,8)//kv(4096,8) == 8 and kv(8192,8)//kv(4096,8) == 2
add('GQA_and_window_cache', {'window_GQA_GiB':.5,'full32K_GQA_GiB':4,'full32K_MHA_GiB':16,
    'conditions':'batch1,32layers,head_dim128,BF16/FP16KV; weights, activations, temporary copies and allocator excluded'})

cases = 0
for window in range(1,7):
    for length in range(1,18):
        states = [{i} for i in range(length)]
        for layers in range(7):
            for i,s in enumerate(states):
                assert s == set(range(max(0,i-layers*(window-1)),i+1))
            cases += 1
            states = [set().union(*states[max(0,i-window+1):i+1]) for i in range(length)]
add('window_receptive_field', {'cases':cases,'window_definition':'W includes self',
    'max_backwards_distance_32layers_W4096':32*4095,'span_positions':32*4095+1,
    'paper_approximate_32_times_W':32*4096,'not_a_long_context_accuracy_result':True})

actual = [[int(q-4<k<=q) for k in range(12)] for q in range(8,12)]
expected = [[0]*5+[1]*4+[0]*3,[0]*6+[1]*4+[0]*2,[0]*7+[1]*4+[0],[0]*8+[1]*4]
assert actual == expected
wrong = [[int(q-4<=k<=q) for k in range(12)] for q in range(8,12)]
assert all(sum(r)==4 for r in actual) and all(sum(r)==5 for r in wrong)
add('published_chunk_mask', {'mask':actual,'literal_inclusive_lower_bound_counterexample':wrong,
    'source':'Mistral7B Figure3 p3; prose boundary left unresolved pending adopted code'})

cases = 0
for w in [1,2,3,4,7]:
    for length in [0,1,2,3,8,17]:
        slots = [None]*w
        for pos in range(length):
            slots[pos%w] = (pos, 2*pos+1)
            recovered = sorted(x for x in slots if x is not None)
            assert recovered == [(k,2*k+1) for k in range(max(0,pos-w+1),pos+1)]
            cases += 1
add('rolling_buffer_identity', {'prefix_checks':cases,'absolute_positions_preserved':True})

def score(q,k): return ((q%3)-1)*((k%5)-2)/7
def value(k): return 1+(k%7)/3
def average(q, keys):
    z = [math.exp(score(q,k)) for k in keys]
    return sum(a*value(k) for a,k in zip(z,keys))/sum(z)
cases = 0
maxerr = 0.0
for w in [1,2,3,4,7]:
    for length in [1,3,8,17]:
        reference = [average(q,[k for k in range(length) if 0<=q-k<w]) for q in range(length)]
        for chunk in [1,2,4,7,20]:
            cache = []
            outputs = []
            for a in range(0,length,chunk):
                current = list(range(a,min(length,a+chunk)))
                combined = cache+current
                outputs += [average(q,[k for k in combined if k<=q and k>q-w]) for q in current]
                cache = combined[-w:]
            error = max(abs(a-b) for a,b in zip(reference,outputs))
            assert error < 1e-12
            maxerr = max(maxerr,error)
            cases += 1
add('chunked_vs_global_mask_arithmetic', {'cases':cases,'max_abs_error':maxerr,
    'scope':'Fixed scalar attention scores and values, no learned model'})

logits = [3,1,-1,0,-2,2,-3,-4]
selected = sorted(range(8), key=lambda i:logits[i],reverse=True)[:2]
assert selected == [0,5]
selected_z = [math.exp(logits[i]-max(logits)) for i in selected]
weights = [v/sum(selected_z) for v in selected_z]
all_z = [math.exp(v-max(logits)) for v in logits]
unnormalized = [all_z[i]/sum(all_z) for i in selected]
renormalized = [p/sum(unnormalized) for p in unnormalized]
assert abs(sum(weights)-1)<1e-15 and all(abs(a-b)<1e-15 for a,b in zip(weights,renormalized))
assert sum(unnormalized)<1
add('Top2_normalization', {'selected':selected,'weights':weights,'zero_without_renormalization_mass':sum(unnormalized),
    'weighted_toy_expert_outputs':sum(w*(i+1) for w,i in zip(weights,selected))})

d,f,L,V,kvheads,hd = 4096,14336,32,32000,8,128
expert = 3*d*f
attention = L*(2*d*d+2*d*kvheads*hd)
embeddings = 2*V*d
norms = (2*L+1)*d
router = L*d*8
total = attention+embeddings+norms+router+L*8*expert
active = attention+embeddings+norms+router+L*2*expert
assert total == 46702792704 and active == 12879925248
assert round(total/1e9,1) == 46.7 and round(active/1e9,1) == 12.9
add('conditional_parameter_accounting', {'total':total,'active':active,'single_FFN_expert':expert,
    'assumptions':'Untied input/output embeddings, bias-free matrices, two RMSNorms per block plus final RMSNorm, full router counted; not a loaded checkpoint inventory.',
    'eight_complete_7B_models_is_incorrect':total != 8*7e9,'not_measured_latency':True})

pairs = list(permutations(range(8),2))
first = overlap = same = 0
for a in pairs:
    for b in pairs:
        first += a[0] == b[0]
        overlap += bool(set(a)&set(b))
        same += set(a) == set(b)
den = len(pairs)**2
assert Fraction(first,den)==Fraction(1,8) and Fraction(overlap,den)==Fraction(13,28) and Fraction(same,den)==Fraction(1,28)
inclusions = sum(0 in x for x in pairs)
assert Fraction(inclusions,len(pairs))==Fraction(1,4) and Fraction(inclusions,2*len(pairs))==Fraction(1,8)
add('routing_probability_denominators', {'ordered_pair_pairs':den,'same_first':str(Fraction(first,den)),
    'at_least_one_shared':str(Fraction(overlap,den)),'same_unordered_pair':str(Fraction(same,den)),
    'token_inclusion_probability':'1/4','assignment_share':'1/8'})

balanced = [(i%8,(i+1)%8) for i in range(32)]
concentrated = [(0,1)]*32
b = Counter(x for pair in balanced for x in pair)
c = Counter(x for pair in concentrated for x in pair)
assert sum(b.values()) == sum(c.values()) == 64 and max(b.values())==8 and max(c.values())==32
add('expert_load_counterexample', {'assignments_each':64,'balanced_max':8,'concentrated_max':32,
    'meaning':'Equal active arithmetic does not imply equal EP bottleneck; no real latency measured'})

comparisons = []
for name, target, baseline in [('mistral_table2','Mistral7B','Llama2-13B'),('mixtral_table2','Mixtral8x7B','Llama2-70B')]:
    t=tables[name];a=t['rows'][target];b=t['rows'][baseline]
    worse=[{'metric':label,'target':x,'baseline':y} for label,x,y in zip(t['labels'],a,b) if x<y]
    comparisons.append({'table':name,'wins':sum(x>y for x,y in zip(a,b)),'worse':worse})
assert comparisons[0]['wins']==11 and comparisons[0]['worse'][0]['metric']=='NQ'
assert comparisons[1]['wins']==9 and [x['metric'] for x in comparisons[1]['worse']]==['HellaSwag','WinoGrande','TriviaQA']
add('qualified_benchmark_claims', {'comparisons':comparisons})

a=tables['mistral_table2']['rows']['Mistral7B'];b=tables['mixtral_table2']['rows']['Mistral7B']
changed=[label for label,x,y in zip(tables['mistral_table2']['labels'],a,b) if x!=y]
assert len(changed)==12
assert tables['mixtral_table2']['rows']['Mixtral8x7B'][-1]==74.4 and tables['mixtral_table3']['rows']['Mixtral8x7B'][-2]==58.4
ml=tables['mixtral_multilingual']['rows'];assert all(x>y for x,y in zip(ml['Mixtral8x7B'],ml['Llama2-70B']))
add('protocols_and_version_boundaries', {'same_named_Mistral_row_changed_columns':changed,
    'Mixtral_GSM8K_different_protocol_values':[74.4,58.4],'four_language_selected_comparisons':12,
    'cross_report_difference_cause':'Unknown from these reports; do not invent checkpoint or dataset explanations'})

a=tables['mixtral_BOLD']['rows']['Llama2-70B'];b=tables['mixtral_BOLD']['rows']['Mixtral8x7B']
lower=sum(y<x for x,y in zip(a[1::2],b[1::2]));higher=sum(y>x for x,y in zip(a[1::2],b[1::2]))
assert lower==2 and higher==3
assert sum(y>x for x,y in zip(a[::2],b[::2]))==3 and sum(y<x for x,y in zip(a[::2],b[::2]))==1
add('BOLD_not_uniform_improvement', {'std_lower_groups':lower,'std_higher_groups':higher,
    'mean_higher_groups':3,'mean_lower_groups':1,'mean_equal_groups':1,'not_a_general_fairness_claim':True})

rows=tables['mixtral_routing']['rows'];below=[]
assert all(v>12.5 for row in rows.values() for v in row[:3])
for domain,row in rows.items():
    for layer,v in zip([0,15,31],row[3:]):
        if Fraction(str(v))/100<Fraction(13,28): below.append({'domain':domain,'layer':layer,'percent':v})
assert len(below)==2 and all(x['domain']=='DM Mathematics' for x in below)
add('routing_locality_scope', {'first_above_uniform':24,'either_below_uniform':below,
    'either_above_uniform':22,'no_raw_trace_or_significance_test':True})

votes=tables['mistral_human_votes']['rows'];wins=votes['Mistral7B'][0];losses=votes['Llama2-13B'][0]
assert wins+losses==9163
mean_delta=Decimal('6.58')-Decimal('6.84')
assert mean_delta==Decimal('-.26')
add('historical_preference_and_prompt_scores', {'two_reported_vote_total':wins+losses,
    'reported_two_way_fraction':wins/(wins+losses),'Mistral_prompt_mean_difference':str(mean_delta),
    'limits':'No ties or voter-independence assumed. Published MT-Bench +/- is standard deviation across ten iterations, not CI.'})

tp,fp,fn,tn=994,6,46,1034
p=tp/(tp+fp);r=tp/(tp+fn);unsafe_recall=tn/(tn+fp)
assert round(100*p,1)==99.4 and round(100*r,1)==95.6 and abs(unsafe_recall-r)>.03
add('positive_class_safety_counterexample', {'hypothetical_confusion':{'TP':tp,'FP':fp,'FN':fn,'TN':tn},
    'positive':'acceptable','precision':p,'recall':r,'unsafe_detection_recall':unsafe_recall,
    'not_reconstructed_source_counts':True,'not_same_as_the_separate_175_prompt_safety_set':True})

assert len(checks)==16
out={'passed':True,'groups':len(checks),'selected_numeric_cells':217,'checks':checks,
     'model_forwards':0,'upstream_code_executed':0,'training_steps':0,'GPU_calls':0,
     'paper_benchmarks_reproduced':False,'new_dependency_installs':0,'paid_cloud_usage':0}
with outpath.open('x',encoding='utf8',newline='\n') as f:
    json.dump(out,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
print(json.dumps({'passed':True,'groups':len(checks),'selected_numeric_cells':217,'model_forwards':0}))
