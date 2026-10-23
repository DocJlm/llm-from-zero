from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-music3-primary-v1';O=R/'.references/minimax-h3-primary-v1/music3'
def read(p):return json.loads(p.read_bytes())
g=read(O/'hf/language_model/config.json');d=read(O/'hf/rvq_depth_decoder/config.json');c=read(O/'hf/condition_encoder/config.json');idx=read(C/'hf/language_model/model.safetensors.index.json')
h=g['hidden_size'];f=g['intermediate_size'];layers=g['num_hidden_layers'];v=g['vocab_size'];head=g['head_dim'];kv=g['num_key_value_heads']*head
qwen=2*v*h+layers*(2*h*h+2*h*kv+3*h*f+2*h+2*head)+h
dh=d['hidden_size'];books=d['num_codebooks'];residual=books-1
local=2*residual*d['audio_vocab_size']*dh+dh*dh+d['max_position_embeddings']*dh+d['num_layers']*(4*dh*dh+3*dh*d['intermediate_size']+2*dh)+dh
cond=c['num_condition_layers']+1+c['condition_hidden_dim']*c['out_dim']*3+c['out_dim']
assert qwen==idx['metadata']['total_parameters']==8584475648 and local==646025216 and cond==25167881
rows=[{'frames':n,'seconds_nominal':n/25,'hidden_state_BF16_bytes':n*8*4096*2,'global_backbone_calls_at_cap_with_bootstrap':n+1,'local_forward_calls_at_cap_with_bootstrap':7*(n+1),'packed_RVQ_bits':n*(14+7*10),'uint16_RVQ_bytes':n*8*2} for n in [25,200,7500,9000]]
report={'kind':'formula estimates only;not measured memory/speed/cost','qwen_config_parameter_estimate':qwen,'qwen_index_parameters':idx['metadata']['total_parameters'],'rvq_local_parameter_estimate':local,'condition_encoder_parameter_estimate':cond,'flow_transformer_index_bytes_F32':9727623680,'flow_transformer_parameters_assuming_all_F32':9727623680//4,'weights_not_downloaded':True,'KV_bytes_per_token_two_CFG_rows_BF16':2*2*layers*kv*2,'codebook_information_bits_per_second':25*(14+7*10),'examples':rows}
# Earlier terminal calculation is retained; reproduce it byte-for-byte before writing provenance.
raw=(D/'resource-estimates.json').read_bytes();assert json.loads(raw)==report
nl='\r\n' if b'\r\n' in raw else '\n'
encoded=(json.dumps(report,indent=2)+'\n').replace('\n',nl).encode();assert raw==encoded
paths=[O/'hf/language_model/config.json',O/'hf/rvq_depth_decoder/config.json',O/'hf/condition_encoder/config.json',C/'hf/language_model/model.safetensors.index.json']
(D/'resource-estimates-check.json').write_text(json.dumps({'passed':True,'matches_initial_calculation':True,'source_files':[{'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths],'no_production_tensor_allocation':True},indent=2)+'\n')
print(json.dumps({'passed':True,'qwen_parameters':qwen,'local_parameters':local,'condition_parameters':cond}))
