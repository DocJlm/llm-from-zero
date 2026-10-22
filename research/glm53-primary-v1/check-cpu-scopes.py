"""Bounded CPU checks of two fixed templates and one extracted indexer class; no model."""
from pathlib import Path
from types import SimpleNamespace
import ast,__future__,hashlib,itertools,json,platform,time
import torch
from jinja2.sandbox import ImmutableSandboxedEnvironment
import jinja2
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/glm53-primary-v1'
out=D/'cpu-scope-checks-v1.json';assert not out.exists();start=time.perf_counter()
env=ImmutableSandboxedEnvironment(extensions=['jinja2.ext.loopcontrols'])
env.filters['tojson']=lambda value,ensure_ascii=True:json.dumps(value,ensure_ascii=ensure_ascii)
renders=[]
for name in ['GLM-5.3','GLM-5.3-Flash']:
 p=C/'hf'/name/'chat_template.jinja';tmpl=env.from_string(p.read_text(encoding='utf-8'))
 def render(label,messages,**kwargs):
  text=tmpl.render(messages=messages,tools=[],add_generation_prompt=True,**kwargs)
  renders.append({'model':name,'case':label,'output':text,'sha256':hashlib.sha256(text.encode()).hexdigest()})
  return text
 for effort in ['omitted','low','high','max','typo',None]:
  kw={} if effort=='omitted' else {'reasoning_effort':effort}
  text=render('effort-'+str(effort),[{'role':'user','content':'你好'}],**kw)
  expected=effort.capitalize() if effort in ['low','high'] else 'Max'
  assert 'Reasoning Effort: '+expected in text
 for media in ['image_url','video_url','input_audio']:
  text=render('media-'+media,[{'role':'user','content':[{'type':media,'url':'unused:synthetic'}]}])
  kind={'image_url':'image','video_url':'video','input_audio':'audio'}[media]
  assert ('<|begin_of_'+kind+'|>') in text if 'Flash' in name else 'unable to process this '+kind in text
 for clear in [False,True]:
  text=render('clear-'+str(clear),[{'role':'user','content':'旧问题'},{'role':'assistant','content':'旧答案','reasoning_content':'SYNTHETIC_OLD'},{'role':'user','content':'新问题'}],clear_thinking=clear)
  assert ('SYNTHETIC_OLD' in text)==(not clear)
 calls=[{'id':c,'function':{'name':'synthetic','arguments':{'k':c}}} for c in ['A','b','C','d']]
 prior=[{'role':'user','content':'合成排序例子'},{'role':'assistant','content':'','tool_calls':calls}]
 for order in itertools.permutations(['A','b','C','d']):
  text=render('order-'+''.join(order),prior+[{'role':'tool','tool_call_id':c,'content':'RESULT_'+c} for c in order])
  positions=[text.index('<tool_response>RESULT_'+c) for c in ['A','b','C','d']]
  assert positions==sorted(positions)
 for label,ids in [('missing',['d','A']),('duplicate',['b','b','A']),('unknown',['X','A']),('case-sensitive',['B','b'])]:
  text=render(label,prior+[{'role':'tool','tool_call_id':c,'content':'RESULT_'+c} for c in ids])
  response=text.split('<|observation|>')[1]
  expected=['A','d'] if label=='missing' else ids
  assert response.index('RESULT_'+expected[0])<response.rindex('RESULT_'+expected[-1]) if expected[0]!=expected[-1] else True
assert len(renders)==78
source=C/'transformers/modeling_glm5_next.py';tree=ast.parse(source.read_text(encoding='utf-8'))
node=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Glm5NextTextIndexer')
scope={'torch':torch,'nn':torch.nn,'F':torch.nn.functional}
exec(compile(ast.Module(body=[node],type_ignores=[]),str(source),'exec',flags=__future__.annotations.compiler_flag),scope)
cfg=SimpleNamespace(hidden_size=4,index_n_heads=2,index_head_dim=4,qk_rope_head_dim=0,index_topk=4,q_lora_rank=4,index_kpool=4,index_kpool_always_select_tail=True)
torch.manual_seed(133);idx=scope['Glm5NextTextIndexer'](cfg,0);rows=[]
# Deterministic non-tied random projections; compare complete prefixes to larger causal forward.
for length in range(1,13):
 h=torch.randn(1,length,4);q=torch.randn(1,length,4)
 baseline=idx(h,q,torch.ones(1,length,dtype=torch.bool),None)
 for pad in [0,1,3]:
  hp=torch.cat([torch.zeros(1,pad,4),h],1);qp=torch.cat([torch.zeros(1,pad,4),q],1)
  mask=torch.tensor([[False]*pad+[True]*length]);result=idx(hp,qp,mask,None)
  mapped=torch.where(result[:,pad:]>=0,result[:,pad:]-pad,result[:,pad:])
  assert torch.equal(mapped,baseline)
  assert torch.all(result[:,:pad]==-1)
  for t in range(length):
   visible=result[0,pad+t];valid=visible[visible>=0].tolist()
   assert len(valid)==len(set(valid)) and all(pad<=v<=pad+t for v in valid)
   rem=(t+1)%4;tail=list(range(pad+t+1-rem,pad+t+1))
   assert all(x in valid for x in tail)
  rows.append({'length':length,'left_padding':pad,'indices':result.tolist()})
 # Last query of prefix must not depend on future entries from full input.
 for t in range(1,length+1):
  prefix=idx(h[:,:t],q[:,:t],torch.ones(1,t,dtype=torch.bool),None)
  assert set(x for x in prefix[0,-1].tolist() if x>=0)==set(x for x in baseline[0,t-1].tolist() if x>=0)
empty=idx(torch.zeros(1,5,4),torch.zeros(1,5,4),torch.zeros(1,5,dtype=torch.bool),None);assert torch.all(empty==-1)
# Pooling weights are per channel, not one shared scalar per token.
packed=torch.tensor([[[1.,2.,3.,4.,0.,0.,0.,0.,1.],
                       [3.,4.,5.,6.,0.,0.,0.,0.,1.],
                       [5.,6.,7.,8.,0.,0.,0.,0.,1.],
                       [7.,8.,9.,10.,0.,0.,0.,0.,1.]]])
pool,indices,valid=idx.get_pooled_states(packed)
assert torch.allclose(pool[0,0],torch.tensor([4.,5.,6.,7.]))
packed[0,0,4]=10.;weighted,_,_=idx.get_pooled_states(packed)
assert weighted[0,0,0]<1.001 and torch.allclose(weighted[0,0,1:],pool[0,0,1:])
result={'scope':'two upstream Jinja templates and AST-extracted Glm5NextTextIndexer only; synthetic tensors; no model weights, tokenizer, cache implementation, GPU or training',
 'python':platform.python_version(),'torch':torch.__version__,'jinja2':jinja2.__version__,'seed':133,'template_renders':78,'template_cases':renders,
 'indexer_forward_calls':12+36+sum(range(1,13))+1,'indexer_left_padding_cases':36,'causal_prefix_comparisons':sum(range(1,13)),'pooling_method_calls':2,
 'indexer_source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'extracted_class_lines':[node.lineno,node.end_lineno],'indexer_cases':rows,
 'uniform_pool':pool.tolist(),'channel_weighted_pool':weighted.tolist(),'partial_tool_results_accepted':True,'rendering_is_not_tool_completeness_validation':True,
 'audio_marker_does_not_prove_audio_encoder':True,'cache_path_executed':False,'model_calls':0,'backward_calls':0,'elapsed_seconds':time.perf_counter()-start}
out.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps({k:v for k,v in result.items() if k not in ['template_cases','indexer_cases']}))
