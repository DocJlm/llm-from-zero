from pathlib import Path
import json,re,ast
D=Path(__file__).resolve().parent
exec(compile((D/'check-core.py').read_text(encoding='utf8').split('c=cfg();x=')[0],str(D/'check-core.py'),'exec'),globals())
raw=json.loads((R/'.references/hunyuan-hy4-primary-v1/hf/Hy4-preview/config.json').read_bytes());raw.update(num_key_value_heads=raw['num_attention_heads'],num_local_experts=raw['n_routed_experts'],head_dim=raw['qk_rope_head_dim'],_attn_implementation='eager');large=types.SimpleNamespace(**raw)
with torch.device('meta'):
 root=nn.Module();root.model=nn.Module();root.model.embed_tokens=nn.Embedding(large.vocab_size,large.hidden_size);root.model.layers=nn.ModuleList([env['HYV4DecoderLayer'](large,i) for i in range(78)]);root.model.norm=env['HYV4RMSNorm'](large.hidden_size);root.model.hc_head=env['HYV4HyperHead'](large);root.lm_head=nn.Linear(large.hidden_size,large.vocab_size,bias=False)
expected=set(root.state_dict());p=C/'transformers/src/transformers/conversion_mapping.py';tree=ast.parse(p.read_text(encoding='utf8'));fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='_build_checkpoint_conversion_mapping');mapping=next(n.value for n in fn.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='mapping' for t in n.targets));value=next(v for k,v in zip(mapping.keys,mapping.values) if isinstance(k,ast.Constant) and k.value=='hy_v4');rules=[]
for call in value.elts:
 assert isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id=='WeightRenaming' and len(call.args)==2;rules.append([ast.literal_eval(a) for a in call.args])
def rename(k):
 for pattern,replacement in rules:k=re.sub(pattern,replacement,k)
 return k
results=[]
for name in ['Hy4-preview','Hy4-preview-FP8']:
 index=json.loads((C/'hf'/name/'model.safetensors.index.json').read_bytes());keys=list(index['weight_map']);main=[k for k in keys if not k.startswith('model.mtp_layers.')];mapped=[rename(k) for k in main];assert len(mapped)==len(set(mapped))
 if name=='Hy4-preview':assert set(mapped)==expected,(sorted(set(mapped)-expected),sorted(expected-set(mapped)))
 results.append({'variant':name,'main_keys':len(main),'mapped_unique':len(set(mapped)),'changed_keys':sum(a!=b for a,b in zip(main,mapped)),'expected_main_keys_present':len(expected&set(mapped)),'extra_quantization_keys':len(set(mapped)-expected),'missing_expected_keys':sorted(expected-set(mapped)),'FP8_kernel_or_conversion_not_executed':name.endswith('FP8')})
result={'passed':True,'scope':'Literal extraction of 12 mapping patterns and original sequential regex application to weight-map names; meta-only state names; not native checkpoint loading or quantizer conversion','source':{'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'read_lines':[154,172]},'rules':rules,'BF16_exact_main_state_name_match':True,'results':results,'neural_forward_calls':0,'meta_parameters':sum(p.numel() for p in root.parameters()),'unread_other_model_mappings':True}
assert len(rules)==12
with (D/'checkpoint-mapping-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'rules':12,'BF16_keys':len(expected),'results':results})
