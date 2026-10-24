from pathlib import Path
import json,ast,hashlib,types
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy4-code-v1'
p=C/'transformers/src/transformers/configuration_utils.py';tree=ast.parse(p.read_text(encoding='utf8'));mapping=next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_LEGACY_LAYER_TYPE_REMAP' for t in n.targets));fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='remap_legacy_layer_types');env={'_LEGACY_LAYER_TYPE_REMAP':ast.literal_eval(mapping)}
module=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),fn],type_ignores=[]);exec(compile(ast.fix_missing_locations(module),str(p),'exec'),env);f=env['remap_legacy_layer_types'];checks=[]
raw=json.loads((R/'.references/hunyuan-hy4-primary-v1/hf/Hy4-preview/config.json').read_bytes());actual=f(raw['layer_types']);assert actual==['indexed_attention']*78;checks.append('all78legacy names remap')
cfg=types.SimpleNamespace(layer_types=raw['layer_types'].copy(),mtp_layer_types=['deepseek_sparse_attention']);assert f(config=cfg) is None and cfg.layer_types==actual and cfg.mtp_layer_types==['indexed_attention'];checks.append('in-place config and MTP list remap')
assert f(['full_attention','unrecognized'])==['full_attention','unrecognized'];checks.append('unknown names preserved by remapper, validation separate')
for kwargs in [{},{'layer_types':['full_attention'],'config':cfg}]:
 try:f(**kwargs)
 except ValueError:checks.append('exactly one input guard')
 else:raise AssertionError('invalid input combination accepted')
result={'passed':True,'scope':'Actual isolated legacy-name function; full PreTrainedConfig constructor not run','source':{'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'function_lines':[fn.lineno,fn.end_lineno],'remap_table_lines':[94,99],'parent_call_read_lines':[492,512]},'checks':checks,'old_name':'deepseek_sparse_attention','new_name':'indexed_attention','registered_dynamic_layer':'DynamicIndexedLayer','source_post_init_normalizes':['num_key_value_heads := num_attention_heads','head_dim := qk_rope_head_dim','qk_head_dim := qk_nope_head_dim + qk_rope_head_dim'],'no_neural_calls':True}
with (D/'config-boundary-v1.json').open('x',encoding='utf8',newline='\n') as fp:json.dump(result,fp,ensure_ascii=False,indent=2);fp.write('\n')
print({'passed':True,'checks':len(checks),'legacy_names':78})
