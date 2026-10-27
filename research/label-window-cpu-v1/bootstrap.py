"""Create corpus once, verify semantics, then freeze manually checked arithmetic."""
from pathlib import Path
import json,math,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/160-label-window'
sys.path.insert(0,str(L))
from run import run
from verify_saved import verify
from common import read,identity,canonical
out=R/'tmp/label-window-cpu-v1/bootstrap'
run(out)
checked=verify(out,freeze=False)
raw=read(out/'mechanisms.json')
# Known answers computed independently of the runtime mechanism routines.
p=1/(1+math.exp(-1));q=1-p
mass=(math.exp(3)+math.exp(2))/sum(math.exp(i) for i in [-4,-3,-2,-1,0,1,2,3])
expected={'kind':'finite_arithmetic_not_model_execution','groups':[
 {'name':'causal_window','rows_checked':2400,'q5_W3_correct':[3,4,5],'historical_extra_lower_cell':[2,3,4,5]},
 {'name':'layer_reach','cases':9600,'q15_W4_L2':[9,10,11,12,13,14,15],'W16_L2_span':31},
 {'name':'ring_cache','prefixes':256,'resets':8,'batch_streams':2,'KV_permutations':6,'q6_W3_slots':[[6,106],[4,104],[5,105]],'permuted_query_value':[21,10]},
 {'name':'chunked_prefix','exact_rational_cases':2592,'chunk_sizes_include_single_full_and_every_two_part_split':True},
 {'name':'top2','chosen':[0,5],'weights':[round(p,12),round(q,12)],'sum_weights':1.0,'output':[round(p+3*q,12),round(q,12)],
  'wrong_mass':round(mass,12),'wrong_output':[round(mass*(p+3*q),12),round(mass*q,12)],'tie_chosen':[0,1],'empty_experts':[1,2,3,4,6,7]},
 {'name':'gate_placement','x':2,'weight':0.25,'square_of_weighted_input':0.25,'weighted_square_output':1.0},
 {'name':'routing_denominators','ordered_pairs':3136,'first_same_count':392,'unordered_pairs':784,'intersect_count':364,'same_set_count':28,
  'first_same':[1,8],'intersect':[13,28],'same_set':[1,28],'token_inclusion':[2,8],'assignment_share':[1,8]},
 {'name':'generation_budget','sequence':[14,2,18,19],'budget0':[],'budget1':[14],'budget4':[14,2],'includes_EOS':True},
 {'name':'parameter_inventory','models':{'dense128':{'resident':72768,'active_convention':72768},'dense256':{'resident':121920,'active_convention':121920},
  'dense1024':{'resident':416832,'active_convention':416832},'moe8top2':{'resident':417856,'active_convention':122944}}},
 {'name':'resource_arithmetic','FP32_one_attention_copy_bytes':8388608,'FP32_KV_per_sequence_T256_bytes':65536,'FP32_KV_per_sequence_W16_bytes':4096,
  'model_BF16_parameters_only_bytes':93405585408,'not_peak_memory':True}]}
assert canonical(raw)==canonical(expected),(raw,expected)
fixture={'schema':'label-window-expected-v1','data_files':{n:identity(out/n) for n in ['problems.jsonl','answers.jsonl','worlds.jsonl']},'mechanisms':expected}
assert read(L/'expected.json')=={}
(L/'expected.json').write_text(canonical(fixture)+'\n',encoding='utf8',newline='\n')
with (D/'bootstrap-check.json').open('x',encoding='utf8') as f:
    json.dump({'semantic_check':checked,'independent_mechanism_known_answers':True,'fixture':fixture,
        'bootstrap_source_identity_superseded':True,'final_reference_run_required':True},f,indent=2);f.write('\n')
print(json.dumps(checked))
