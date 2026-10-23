from pathlib import Path
import ast,json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-intake-v1/large'
s=(C/'repo/models/modeling_hunyuan.py').read_text(encoding='utf8');tree=ast.parse(s)
functions={x.name:x for x in tree.body if isinstance(x,ast.FunctionDef)}
source=lambda name:ast.get_source_segment(s,functions[name])
assert 'capacity = gates.shape[0]' in source('top1gating') and 'expert_capacity = topk * gates.shape[0]' in source('topkgating')
assert 'capacity_factor' not in s
assert 'self.drop_tokens = config.moe_drop_tokens' in s and s.count('self.drop_tokens')==1
assert 'past_key_value.update(key_states, value_states, self.layer_idx, cache_kwargs)' in s
assert 'self.shared_mlp(hidden_states)' in s and 'output = hidden_states_mlp + combined_output' in s
configs={n:json.loads((C/'hf'/n/'config.json').read_bytes()) for n in ['Hunyuan-A52B-Pretrain','Hunyuan-A52B-Instruct','Hunyuan-A52B-Instruct-FP8']}
for name,c in configs.items():
 assert [c[k] for k in ['num_hidden_layers','hidden_size','num_attention_heads','num_key_value_heads','num_experts','moe_topk','num_shared_expert','cla_share_factor']]==[64,6400,80,8,16,1,1,2]
 assert not c['moe_drop_tokens'] and not c['moe_random_routing_dropped_token']
assert configs['Hunyuan-A52B-Pretrain']['max_position_embeddings']==262144 and configs['Hunyuan-A52B-Instruct']['max_position_embeddings']==131072
assert configs['Hunyuan-A52B-Pretrain']['vocab_size']==128512 and configs['Hunyuan-A52B-Instruct']['vocab_size']==129024
try:json.loads((C/'hf/config.json').read_bytes());raise AssertionError('Root unexpectedly valid')
except json.JSONDecodeError:root_status='invalid_JSON_literal_downloads_counted'
result={'passed':True,'scope':'Static AST/text andactualfixed HFconfiguration; no import ormodel run','top1_capacity':'N','topk_capacity':'k*N','capacity_factor_not_read_by_this_modeling_file':True,'drop_tokens_stored_but_not_used_elsewhere_in_this_file':True,'recycle_capacity_conclusion':'For finite nonempty N-token Top1 inputs,capacityNcannotoverflow; notstatement aboutprivatepretraining','ordinary_attention_cache':'Per-layer updateobserved;actualunique storage andFlash/SDPA pending','configurations':{name:{k:c[k] for k in ['vocab_size','max_position_embeddings','rope_theta','rope_scaling','num_experts','moe_topk','cla_share_factor']} for name,c in configs.items()},'root_config_status':root_status,'learning_rate_direction_resolved':False,'tokenizer_maximum_not_capability_evidence':True,'upstream_execution':False}
(D/'source-contract.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(result)
