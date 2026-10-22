"""Independent integer bookkeeping; no model/checkpoint/tokenization execution."""
from pathlib import Path
import ast,hashlib,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-primary-v1/hf'
def read(p):return json.loads(p.read_bytes())
def put(p,x):
 assert not p.exists()
 p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def parameters(c):
 H,V,L,Q,K,d,I,E=(c[k] for k in ['hidden_size','vocab_size','num_hidden_layers','num_attention_heads','num_key_value_heads','head_dim','intermediate_size','num_local_experts'])
 assert not c.get('tie_word_embeddings',False)
 parts={'experts':L*E*3*H*I,'attention_projections':L*(2*H*Q*d+2*H*K*d),'routing_gate':L*H*E,'norms':L*(2*H+(Q*d+K*d if c['use_qk_norm'] else 0))+H,'embedding_and_output_head':2*V*H}
 return {'parts':parts,'total':sum(parts.values()),'selected_expert_core_excluding_embedding_head':parts['experts']//E*c['num_experts_per_tok']+sum(parts[k] for k in ['attention_projections','routing_gate','norms'])}
tiny=read(D/'model-compat-v2/results.json');full=read(C/'config.json');small=parameters(tiny['config']);big=parameters(full)
assert small['total']==tiny['parameter_count']==14640
t=read(C/'tokenizer_config.json');g=read(C/'generation_config.json');added=t['added_tokens_decoder'];token_to_id={v['content']:int(k) for k,v in added.items()}
assert token_to_id[t['bos_token']]==200034 and g['bos_token_id']==200019
assert added['200019']['content']==']~b]' and token_to_id[t['eos_token']]==g['eos_token_id']==200020
assert len(added)==54 and all(not added[str(i)]['special'] for i in range(200050,200054))
assert all(added[str(i)]['special'] for i in range(200000,200050))
assert t['model_max_length']==40960000 and full['max_position_embeddings']==196608
per_token=2*full['num_hidden_layers']*full['num_key_value_heads']*full['head_dim']*2
kv=[{'tokens':n,'bytes':per_token*n,'GiB':per_token*n/2**30} for n in [8192,32768,196608,1000000]]
assert per_token==253952
result={'passed':True,'tiny_parameter_check':small,'release_remote_path_parameter_formula':big,'parameter_scope':'Only modules constructed by this pinned remote path;excludes non-parameter buffers,MTP,quantization scales and checkpoint-format overhead. Not a weight-file census or measured memory.','paper_reported_total_B':229.9,'reported_total_comparison':'Formula and rounded paper total differ;parameter definition/checkpoint coverage unresolved. Do not silently equate them.','KV_bf16_bytes_per_token_single_sequence_all_layers':per_token,'KV_assumptions':'K and V,62layers,8KVheads,128head_dim,2bytes;no padding/batch/allocator/scales;capacity formula not measured memory, latency or quality.','KV_rows':kv,'tokens':{'added_count':len(added),'template_BOS':{'text':t['bos_token'],'id':200034},'generation_BOS':{'text':added['200019']['content'],'id':g['bos_token_id']},'EOS':{'text':t['eos_token'],'id':g['eos_token_id']},'think_and_tool_ids_200050_200053_special':False,'tokenizer_model_max_length':t['model_max_length'],'config_max_position_embeddings':full['max_position_embeddings'],'BPE_encode_decode_executed':False},'orig_argv':sys.orig_argv}
put(D/'metadata-check.json',result)
local=R/'.venv-dense/Lib/site-packages/transformers/utils/generic.py';s=local.read_text(encoding='utf8');node=next(x for x in ast.parse(s).body if isinstance(x,ast.FunctionDef) and x.name=='check_model_inputs');body='\n'.join(s.splitlines()[node.lineno-1:node.end_lineno])+'\n'
p=R/'.references/minimax-m2-code-v1/installed-4.57.3-check-model-inputs.py';assert not p.exists();p.write_text(body,encoding='utf8',newline='\n')
put(D/'local-compat-source.json',{'installed_version':'4.57.3','original_file':str(local),'original_sha256':hashlib.sha256(local.read_bytes()).hexdigest(),'line_range':[node.lineno,node.end_lineno],'slice_path':p.relative_to(R).as_posix(),'slice_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'signature':body.splitlines()[0],'reading_scope':'This function body only;whole generic.py not credited.'})
print(json.dumps({'passed':True,'tiny_parameters':small['total'],'remote_path_parameters':big['total'],'KV_rows':kv}))
