"""Offline source checks: tokenizer + meta shapes + tiny random CPU model, no upstream weights."""
from pathlib import Path
import argparse,ast,contextlib,hashlib,importlib.util,io,json,os,sys
from types import SimpleNamespace as N
os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
import torch
from transformers import AutoTokenizer,GenerationConfig,SeedOssConfig,SeedOssForCausalLM
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/seed-oss-primary-v1'
out=D/sys.argv[1];out.mkdir(exist_ok=False)
results=[];calls=[]
def save(name,value):
    with (out/name).open('x',encoding='utf8',newline='\n') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
def check(name,condition,detail=None):
    results.append({'name':name,'pass':bool(condition),'detail':detail})
    save('checks-progress-%03d.json'%len(results),results[-1])
    if not condition:raise AssertionError((name,detail))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
hf=C/'hf/Seed-OSS-36B-Instruct'
config=json.loads((hf/'config.json').read_text(encoding='utf8'))
index=json.loads((hf/'model.safetensors.index.json').read_text(encoding='utf8'))
h,q,k,d,i,l,v=[config[x] for x in ['hidden_size','num_attention_heads','num_key_value_heads','head_dim','intermediate_size','num_hidden_layers','vocab_size']]
Q=q*d;K=k*d
formula=2*v*h+h+l*(2*h*Q+2*h*K+Q+2*K+3*h*i+2*h)
with torch.device('meta'):
    big=SeedOssForCausalLM(SeedOssConfig.from_dict(config))
shapes={n:list(p.shape) for n,p in big.named_parameters()}
numel=sum(p.numel() for p in big.parameters())
check('full_shape_only_meta',all(p.device.type=='meta' for p in big.parameters()))
check('formula_meta_index_agree',formula==numel==index['metadata']['total_parameters'],numel)
check('index_tensor_names_agree',set(shapes)==set(index['weight_map']),len(shapes))
check('index_two_byte_weights',index['metadata']['total_size']==2*numel,index['metadata']['total_size'])
check('expanded_query_projection',shapes['model.layers.0.self_attn.q_proj.weight']==[10240,5120] and shapes['model.layers.0.self_attn.o_proj.weight']==[5120,10240])
kv=2*l*k*d*524288*2
check('kv_formula_128GiB',kv==128*2**30,{'bytes':kv,'scope':'dense K+V BF16 batch1; estimate only, excludes all other memory'})
save('full-meta-shapes.json',shapes);del big
defaults=SeedOssConfig()
check('defaults_not_checkpoint',defaults.hidden_size==4096 and defaults.rope_theta==10000 and config['hidden_size']==5120 and config['rope_theta']==10000000)

tokenizer=AutoTokenizer.from_pretrained(hf,local_files_only=True,trust_remote_code=False)
check('standalone_template_selected',tokenizer.chat_template==(hf/'chat_template.jinja').read_text(encoding='utf8'))
tc=json.loads((hf/'tokenizer_config.json').read_text(encoding='utf8'))
check('no_embedded_template','chat_template' not in tc)
check('tokenizer_length_sentinel',tokenizer.model_max_length>10**20 and config['max_position_embeddings']==524288)
messages=[{'role':'user','content':'有12道题，9道有回答，7道依据充分。只计算依据充分的题占全部题的比例。'}]
budgets=['omitted',-1,0,1,128,511,512,513,1024,1025,2048,4096,8192,16384,16385,-2,None,'512',False]
renders=[]
for b in budgets:
    kwargs={} if b=='omitted' else {'thinking_budget':b}
    row={'budget':b,'python_type':type(b).__name__}
    try:
        txt=tokenizer.apply_chat_template(messages,tokenize=False,add_generation_prompt=True,**kwargs)
        ids=tokenizer.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,**kwargs)
        row.update(text=txt,token_ids=ids,prompt_tokens=len(ids))
    except Exception as e:row.update(error_type=type(e).__name__,error=str(e))
    renders.append(row)
save('template-budget-cases.json',renders)
check('missing_and_minus_one_equal',renders[0]['text']==renders[1]['text'])
check('zero_prefills_closed_think',renders[2]['text'].endswith('</seed:cot_budget_reflect>\n</seed:think>'))
gear=[(512,128),(1024,256),(2048,512),(4096,512),(8192,1024),(16384,1024)]
for row in renders[3:15]:
    b=row['budget'];interval=next((v for threshold,v in gear if b<=threshold),1024)
    check('budget_%s_interval'%b,f'every {interval} tokens' in row['text'],interval)
check('minus_two_not_validated','within -2 tokens' in renders[15]['text'] and 'every 0 tokens' in renders[15]['text'])
check('none_and_string_raise',renders[16].get('error_type')=='TypeError' and renders[17].get('error_type')=='TypeError')
check('false_is_zero_in_template',renders[18]['text']==renders[2]['text'])
markers={str(j):tokenizer.decode([j],skip_special_tokens=True) for j in range(9)}
check('skip_special_keeps_think_tool_tags',all(markers[str(j)]=='' for j in range(3)) and all(markers[str(j)] for j in range(3,9)),markers)
check('prompt_encode_roundtrip',tokenizer.encode(renders[7]['text'],add_special_tokens=False)==renders[7]['token_ids'])
tools=[{'type':'function','function':{'name':'read_meter','description':'Return a locally measured value.','parameters':{'type':'object','properties':{'threshold':{'type':'number','description':'Decimal threshold.'}},'required':['threshold']}}}]
tool_py=tokenizer.apply_chat_template(messages,tools=tools,tokenize=False,add_generation_prompt=True,thinking_budget=-1)
tool_json=tokenizer.apply_chat_template(messages,tools=tools,use_json_tooldef=True,tokenize=False,add_generation_prompt=True,thinking_budget=-1)
check('default_tool_number_mapped_to_int','threshold: int' in tool_py)
check('json_tool_schema_retains_number','"type": "number"' in tool_json)
history=[messages[0],{'role':'assistant','content':'','reasoning_content':'Check the local meter.','tool_calls':[{'function':{'name':'read_meter','arguments':{'threshold':1.5}}}]},{'role':'tool','content':'1.75'}]
hist=tokenizer.apply_chat_template(history,tools=tools,tokenize=False,add_generation_prompt=True,thinking_budget=512)
check('tool_history_dictionary_render','<parameter=threshold>1.5</parameter>' in hist and '<seed:bos>tool\n1.75<seed:eos>' in hist)
save('template-tool-cases.json',{'default':tool_py,'json':tool_json,'history':hist,'special_tags':markers})
gen=GenerationConfig.from_pretrained(hf,local_files_only=True)
check('temperature_alone_not_sampling',gen.do_sample is False and gen.temperature==1.1 and gen.top_p==.95)
source=(C/'repo/inference/generate.py').read_text(encoding='utf8')
tree=ast.parse(source);gen_calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='generate']
keys={x.arg:ast.unparse(x.value) for x in gen_calls[0].keywords}
check('upstream_generate_greedy_no_budget_arg',keys.get('do_sample')=='False' and 'thinking_budget' not in keys and 'max_new_tokens' in keys,keys)
ap=argparse.ArgumentParser();ap.add_argument('--use_cache',type=bool,default=True)
check('argparse_bool_false_string_is_true',ap.parse_args(['--use_cache','False']).use_cache is True)

# Exercise only the copied parser with inert local fixtures; no OpenAI/vLLM imports or service requests.
sp=importlib.util.spec_from_file_location('seed_demo_parser',C/'repo/inference/vllm_output_parser.py');module=importlib.util.module_from_spec(sp);sp.loader.exec_module(module)
executed=[]
def meter(threshold):executed.append(threshold);return threshold
fixtures=[N(function=N(name='read_meter',arguments='{"threshold":1}')),N(function=N(name='read_meter',arguments='{"threshold":2}'))]
with contextlib.redirect_stdout(io.StringIO()) as output:
    parsed=module.parse_output(N(choices=[N(message=N(content='demo',tool_calls=fixtures))]),tool_functions={'read_meter':meter})
check('nonstream_demo_only_first_tool',executed==[1],executed[:])
save('parser-fixture.json',{'source_sha256':sha(C/'repo/inference/vllm_output_parser.py'),'stdout':output.getvalue(),'executed_thresholds':executed,'real_tool_or_API_calls':0})

torch.manual_seed(158);torch.set_num_threads(1)
tinycfg=SeedOssConfig(vocab_size=64,hidden_size=32,intermediate_size=64,num_hidden_layers=2,num_attention_heads=8,num_key_value_heads=2,head_dim=8,max_position_embeddings=128,rope_theta=10000,attention_dropout=0.0,residual_dropout=0.0)
tinycfg._attn_implementation='eager'
model=SeedOssForCausalLM(tinycfg).eval()
def count(module,args,kwargs):
    ids=kwargs.get('input_ids',args[0] if args else None)
    calls.append({'shape':list(ids.shape),'input_token_positions':ids.numel(),'phase':phase})
handle=model.register_forward_pre_hook(count,with_kwargs=True)
tinyparams=sum(p.numel() for p in model.parameters());check('tiny_parameter_count',tinyparams==26976,tinyparams)
ids=torch.tensor([[0,9,10,11,12,13]])
with torch.inference_mode():
    phase='full';full=model(input_ids=ids,use_cache=False).logits
    phase='cached_prefix';prefix=model(input_ids=ids[:,:-1],use_cache=True)
    phase='cached_last';last=model(input_ids=ids[:,-1:],past_key_values=prefix.past_key_values,use_cache=True).logits
    diff=(full[:,-1:]-last).abs().max().item()
    check('cache_matches_full_prefix',diff<1e-6,diff)
    check('cache_K_shape',list(prefix.past_key_values.layers[0].keys.shape)==[1,2,6,8],list(prefix.past_key_values.layers[0].keys.shape))
    changed=ids.clone();changed[0,-1]=19
    phase='causal_counterfactual';other=model(input_ids=changed,use_cache=False).logits
    check('future_token_does_not_change_prefix',torch.equal(full[:,:-1],other[:,:-1]))
    phase='generate_cached';g1=model.generate(input_ids=ids,attention_mask=torch.ones_like(ids),max_new_tokens=4,do_sample=False,eos_token_id=None,pad_token_id=1,use_cache=True)
    phase='generate_no_cache';g2=model.generate(input_ids=ids,attention_mask=torch.ones_like(ids),max_new_tokens=4,do_sample=False,eos_token_id=None,pad_token_id=1,use_cache=False)
    check('generation_four_new_tokens',g1.shape[1]==ids.shape[1]+4,{'prompt':ids.tolist(),'output':g1.tolist(),'completion':g1[:,ids.shape[1]:].tolist()})
    check('cached_uncached_greedy_equal',torch.equal(g1,g2))
phase='gradient_check';loss=model(input_ids=ids,labels=ids,use_cache=False).loss
loss.backward()
check('tiny_backward_finite',torch.isfinite(loss) and all(p.grad is not None and torch.isfinite(p.grad).all() for p in model.parameters()),float(loss.detach()))
handle.remove()
summary={'checks':len(results),'all_passed':all(x['pass'] for x in results),'upstream_weights_downloaded':0,'model_API_calls':0,'installs':0,'GPU_runs':0,'full_36B_meta_parameters':numel,'full_36B_compute_forwards':0,'tiny_random_parameters':tinyparams,'tiny_CPU_forward_calls':len(calls),'tiny_input_token_positions':sum(x['input_token_positions'] for x in calls),'tiny_generated_tokens':8,'tiny_backward_calls':1,'optimizer_updates':0,'cache_logit_max_abs_error':diff,'full_paper_credit':0,'Datawhale_credit':0,'scope':'Mechanism/source checks; no Seed-OSS quality, throughput, training or 512K validation.'}
save('tiny-forwards.json',calls);save('checks.json',results);save('summary.json',summary)
save('source-lock.json',{'script_sha256':sha(Path(__file__)),'inputs':[{'path':str(p.relative_to(R)).replace('\\','/'),'sha256':sha(p)} for p in [hf/'config.json',hf/'tokenizer.json',hf/'tokenizer_config.json',hf/'chat_template.jinja',hf/'generation_config.json',hf/'model.safetensors.index.json',C/'repo/inference/generate.py',C/'repo/inference/vllm_output_parser.py']]})
print(json.dumps(summary,ensure_ascii=False,indent=2))
