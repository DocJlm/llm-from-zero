from pathlib import Path
import ast,copy,hashlib,json,sys
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';sys.path.insert(0,str(L))
from reservation_candidates import validate_candidates,content_hash,select_candidate,selection_features,align_candidates
from reservation_fusion import FusionTranslator,fusion_architecture,common_state,INPUT_LIMIT
from reservation_fusion_io import fusion_prompt,encode_fusion
from reservation_model import Translator,architecture,state_digest
from reservation_io import Vocabulary,read_jsonl
from reservation_infer import pad
torch.set_num_threads(2);torch.use_deterministic_algorithms(True)
checks=[]
def check(name,value):assert value,name;checks.append(name)
def rejects(name,fn):
    try:fn()
    except ValueError:checks.append(name)
    else:raise AssertionError(name)
vocab=Vocabulary(json.loads((L/'prepared-v2/diagnostic/vocabulary.json').read_text('utf8'))['tokens'])
torch.manual_seed(17);base=Translator(architecture('student',len(vocab.tokens)));base_rng=torch.get_rng_state()
torch.manual_seed(17);fusion=FusionTranslator(fusion_architecture(len(vocab.tokens),4113))
check('all_common_initial_weights_match_student',state_digest(base.state_dict())==state_digest(common_state(fusion))==fusion.common_initial_digest)
check('extension_does_not_advance_base_global_RNG',torch.equal(base_rng,torch.get_rng_state()))
check('source_position_prefix_preserved',torch.equal(base.source_position.weight,fusion.source_position.weight[:192]))
check('extra_parameter_count_matches_extended_positions',sum(p.numel() for p in fusion.parameters())-sum(p.numel() for p in base.parameters())==(INPUT_LIMIT-192)*128)
inputs=read_jsonl(L/'data-v2/diagnostic/train/inputs.jsonl')[:2];candidates=read_jsonl(L/'fusion-data-v1/train/candidates.jsonl')[:2]
encoded=encode_fusion(inputs,candidates,vocab,INPUT_LIMIT);check('observed_fusion_uses_longer_than_old192',max(map(len,encoded))>192)
renamed=copy.deepcopy(inputs);renamed_candidates=copy.deepcopy(candidates)
for i,(x,c) in enumerate(zip(renamed,renamed_candidates)):x['id']=c['id']='blind-'+str(i)
check('ID_rename_does_not_change_model_input',encode_fusion(renamed,renamed_candidates,vocab,INPUT_LIMIT)==encoded)
metadata=copy.deepcopy(candidates)
for c in metadata:
    c['origin']='synthetic_edits'
    for value in c['candidates']:value['provider']='metadata-only';value['change']={'label':'ignored provenance'}
check('origin_provider_edit_labels_are_not_model_features',encode_fusion(inputs,metadata,vocab,INPUT_LIMIT)==encoded)
bad=copy.deepcopy(inputs);bad[0]['truth']={};rejects('truth_field_in_input_rejected',lambda:encode_fusion(bad,candidates,vocab,INPUT_LIMIT))
bad=copy.deepcopy(candidates);bad[0]['score']=1;rejects('score_field_in_candidates_rejected',lambda:encode_fusion(inputs,bad,vocab,INPUT_LIMIT))
bad=copy.deepcopy(candidates);bad[0]['candidates'].pop();rejects('nonfour_candidates_rejected',lambda:encode_fusion(inputs,bad,vocab,INPUT_LIMIT))
bad=copy.deepcopy(candidates);bad[0]['candidates'][1]['index']=0;rejects('duplicate_candidate_index_rejected',lambda:encode_fusion(inputs,bad,vocab,INPUT_LIMIT))
bad=copy.deepcopy(inputs);bad[0]['context']+=' altered';rejects('stale_candidate_input_hash_rejected',lambda:encode_fusion(bad,candidates,vocab,INPUT_LIMIT))
bad=copy.deepcopy(candidates);value=bad[0]['candidates'][0];value['raw_response']='x '*3000
if value['generation_status']=='eos':value['response']=value['raw_response']
rejects('overlong_fusion_rejected_without_truncation',lambda:encode_fusion(inputs,bad,vocab,INPUT_LIMIT))
altered=copy.deepcopy(candidates);value=altered[0]['candidates'][0];value['raw_response']+=' 7'
if value['generation_status']=='eos':value['response']=value['raw_response']
fusion.eval()
with torch.no_grad():
    prefix=torch.tensor([[1,4,5],[1,4,5]])
    a=fusion(pad(encoded),prefix);b=fusion(pad(encode_fusion(inputs,altered,vocab,INPUT_LIMIT)),prefix)
check('actual_network_output_depends_on_candidate_text',not torch.allclose(a[0],b[0],atol=1e-6,rtol=1e-6))
row={'id':'manual','instruction_lang':'en','direction':'en-zh','source':'Members must not renew the pass R01 within 8 hours.',
     'context':'The pass is a physical entry pass.','glossary':{},'output_contract':{'format':'text','require_terms':False,'preserve_placeholders':False}}
correct='会员不得在8小时内续期通行证R01。';wrong='会员可以在8小时内续期通行证R01。'
def record(texts):
    return {'id':'manual','instruction_lang':'en','input_content_sha256':content_hash(row),'origin':'handwritten_control','candidates':[
        {'index':i,'raw_response':t,'response':t,'generation_status':'supplied','generated_tokens':0,'provider':'handwritten','change':None} for i,t in enumerate(texts)]}
case=record([wrong,correct,'','']);chosen=select_candidate(row,case)
check('Chinese_adjacent_quantity_and_ID_preserved',selection_features(row,case['candidates'][1])['numbers'] and selection_features(row,case['candidates'][1])['identifiers'])
check('contract_selector_is_not_a_negation_oracle',chosen['chosen_index']==0 and chosen['response']==wrong)
case=record([correct.replace('8','9'),correct,'','']);check('numeric_contract_breaks_tie_without_truth',select_candidate(row,case)['chosen_index']==1)
case=record(['','','','']);check('no_completed_candidate_abstains',select_candidate(row,case)['chosen_index'] is None)
old=D/'first-version/reservation_candidates.py';current=L/'reservation_candidates.py'
def producer(path):return next(n for n in ast.parse(path.read_text('utf8')).body if isinstance(n,ast.FunctionDef) and n.name=='prepare_neural')
check('selector_boundary_fix_did_not_change_generation_function',ast.dump(producer(old))==ast.dump(producer(current)))
mapping={'producer_snapshot':str(old.relative_to(R)).replace('\\','/'),'producer_sha256':hashlib.sha256(old.read_bytes()).hexdigest(),
         'current_candidate_module_sha256':hashlib.sha256(current.read_bytes()).hexdigest(),'generation_function_AST_same':True,
         'change':'only selection regex replaced Unicode word boundaries; generated corpus retained unchanged'}
(D/'candidate-source-map.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
result={'passed':True,'checks':len(checks),'cases':checks,'fusion_parameters':sum(p.numel() for p in fusion.parameters()),'base_parameters':sum(p.numel() for p in base.parameters()),
        'input_limit':INPUT_LIMIT,'common_initial_digest':fusion.common_initial_digest,'actual_fusion_calls':dict(fusion.calls),'neural_backward_calls':0,'updates':0}
(D/'core-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(result))
