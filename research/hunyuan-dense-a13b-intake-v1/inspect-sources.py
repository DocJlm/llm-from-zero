from pathlib import Path
import json,re,hashlib,difflib,importlib.util,shutil,ast
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-dense-a13b-intake-v1'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,x):
 with (D/name).open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
def compact(v):
 if isinstance(v,list) and len(v)>8 and len({json.dumps(x,sort_keys=True) for x in v})==1:return {'repeated':v[0],'count':len(v)}
 return v
configs=[];geometry=[];templates={}
for p in sorted(list(C.glob('hf/*/config.json'))+list(C.glob('hf-historical/*/config.json'))):
 c=read(p);h=c['hidden_size'];q=c['num_attention_heads'];k=c['num_key_value_heads'];d=c.get('head_dim',c.get('attention_head_dim',h//q));l=c['num_hidden_layers'];assert not c['use_cla'];configs.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'all_fields_compacted':{k:compact(v) for k,v in c.items()}})
 for b in [1,2]:
  for t in [4096,32768,262144]:
   for w in [2,4]:
    size=2*b*t*l*k*d*w;assert size==sum(2*b*t*k*d*w for _ in range(l));geometry.append({'snapshot':p.parent.parent.name+'/'+p.parent.name,'batch':b,'tokens':t,'bytes_per_value':w,'KV_bytes':size,'KV_GiB':size/2**30,'q_projection_output_width':q*d,'hidden_width':h,'heads_times_head_dim_equals_hidden':q*d==h,'model_position_field':c['max_position_embeddings'],'tokenizer_max_length':read(p.parent/'tokenizer_config.json')['model_max_length'],'scope':'Shape arithmetic only; no allocation or context capability test'})
 token=read(p.parent/'tokenizer_config.json');s=token.get('chat_template','');key=hashlib.sha256(s.encode()).hexdigest();templates.setdefault(key,{'text':s,'snapshots':[]})['snapshots'].append(p.parent.relative_to(R).as_posix())
assert len(configs)==14 and len(geometry)==168 and len(templates)==4
save('config-field-inspection.json',configs);save('geometry-check.json',{'passed':True,'cases':geometry,'allocation_or_model_runs':0});save('template-groups.json',[{'sha256':k,**v} for k,v in templates.items()])
# Compare small-repository README variants to the fully read central Dense README.
differences=[]
for name in ['Hunyuan-0.5B','Hunyuan-1.8B','Hunyuan-4B']:
 a=(C/'Hunyuan-7B/README_CN.md').read_text(encoding='utf8');b=(C/name/'README_CN.md').read_text(encoding='utf8');edits=[];m=difflib.SequenceMatcher(None,a.splitlines(),b.splitlines(),autojunk=False)
 for tag,i,j,k,l in m.get_opcodes():
  if tag!='equal':edits.append({'tag':tag,'central_lines':[i+1,j],'other_lines':[k+1,l],'central':'\n'.join(a.splitlines()[i:j]),'other':'\n'.join(b.splitlines()[k:l])})
 differences.append({'repository':name,'revision':read(C/name/'head.json')['sha'],'central_sha256':sha(C/'Hunyuan-7B/README_CN.md'),'other_sha256':sha(C/name/'README_CN.md'),'edits':edits,'reading':'difference_blocks_pending_review'})
save('dense-readme-differences.json',differences)
lineage=[]
for name in ['Hunyuan-7B-Instruct-0124','Hunyuan-7B-Pretrain-0124']:
 old=read(C/f'hf-historical/{name}/config.json');new=read(C/f'hf/{name}/config.json');changes={k:{'release':compact(old.get(k)),'current':compact(new.get(k))} for k in old.keys()|new.keys() if old.get(k)!=new.get(k)}
 files={label:[{'path':x['path'],'size':x['size'],'oid':x.get('oid'),'lfs':x.get('lfs'),'lastCommit':x.get('lastCommit')} for x in read(C/f'hf-historical/{name}/{label}-tree.json') if x['type']=='file'] for label in ['release','current']}
 lineage.append({'id':name,'config_changes':changes,'files':files,'weights_downloaded':False,'weight_tensor_equivalence_checked':False})
save('historical-artifact-comparison.json',lineage)
base=Path(importlib.util.find_spec('transformers').origin).parent;copies=[]
for relative,scope in [('models/hunyuan_v1_dense/modeling_hunyuan_v1_dense.py',[147,236]),('utils/chat_template_utils.py',[393,465])]:
 source=base/relative;target=C/'installed-transformers-4.57.3'/relative;target.parent.mkdir(parents=True,exist_ok=True);assert not target.exists();shutil.copyfile(source,target);copies.append({'path':target.relative_to(R).as_posix(),'sha256':sha(target),'source':'installed transformers4.57.3','actual_read_lines':scope,'full_file_read':False})
save('installed-source-scope.json',copies)
readme=C/'Hunyuan-7B/README_CN.md';s=readme.read_text(encoding='utf8');match=next(re.finditer(r'```python\n([\s\S]*?)```',s));code=match[1];row={'path':readme.relative_to(R).as_posix(),'block_start_line':s[:match.start()].count('\n')+1,'executed':False}
try:ast.parse(code);raise AssertionError('Expected missingcomma syntax error')
except SyntaxError as e:row.update(original_compile=False,error=str(e))
comma=code.replace('tokenize=False\n','tokenize=False,\n');tree=ast.parse(comma);assigned={x.id for x in ast.walk(tree) if isinstance(x,ast.Name) and isinstance(x.ctx,ast.Store)};assert 'text' not in assigned and any(isinstance(x,ast.Name) and x.id=='text' and isinstance(x.ctx,ast.Load) for x in ast.walk(tree));fixed=comma.replace('tokenizer([text]','tokenizer([tokenized_chat]');ast.parse(fixed);row.update(comma_only_still_uses_undefined_text=True,isolated_repair_compiles=True,repair_scope='Add comma anduse already-defined tokenized_chat; no model loading/execution');save('readme-snippet-check.json',{'passed':True,'check':row})
print({'config_snapshots':len(configs),'shape_cases':len(geometry),'template_groups':len(templates),'small_readme_diffs':len(differences),'models_executed':0})
