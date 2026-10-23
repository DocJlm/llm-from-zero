"""Characterize the published dataset function without importing training code.
No DeepSpeed, model weights, training or network calls. Synthetic own inputs.
"""
from pathlib import Path
import os,ast,json,hashlib,types,contextlib,io,re,collections
os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
import torch
from torch.utils.data import Dataset
from transformers import PreTrainedTokenizerFast
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy3-code-v1'
p=C/'Hy3/finetune/deepspeed_support/train.py';tree=ast.parse(p.read_text(encoding='utf8'));node=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='SFTDataset')
env={'torch':torch,'Dataset':Dataset,'json':json,'IGNORE_INDEX':-100};exec(compile(ast.Module(body=[node],type_ignores=[]),str(p),'exec'),env)
rows=[]
def case(n,tok,effort,adapter=False,content='D0.F=2*x+1。求x=3。',maxlength=128):
 obj=env['SFTDataset'].__new__(env['SFTDataset']);obj.tokenizer=tok;obj.max_seq_length=maxlength
 data={'reasoning_effort':effort,'messages':[{'role':'user','content':content},{'role':'assistant','content':'7','reasoning_content':'2*3+1=7'}]};obj.data_list=[json.dumps(data,ensure_ascii=False)]
 stream=io.StringIO()
 with contextlib.redirect_stdout(stream):
  try:
   result=obj[0];row={'status':'returned','tokens':len(result['input_ids']),'supervised':int((result['labels']!=-100).sum()),'label_ids':result['labels'][result['labels']!=-100].tolist()}
  except Exception as e:row={'status':'exception','exception':type(e).__name__,'message':str(e)}
 row.update({'variant':n,'effort':effort,'explicit_assistant_attribute_adapter':adapter,'input':data,'max_seq_length':maxlength,'diagnostic_stdout':stream.getvalue()});rows.append(row)
 return row
for n in ['Hy3-preview','Hy3']:
 tok=PreTrainedTokenizerFast.from_pretrained(str(C/'hf'/n),local_files_only=True)
 assert getattr(tok,'assistant_token',None) is None
 assert tok.convert_tokens_to_ids('<｜hy_Assistant:6124c78e｜>') is None
 for effort in ['no_think','low','high']:
  r=case(n,tok,effort);assert r['status']=='exception' and r['exception']=='AttributeError'
 tok.assistant_token=tok.convert_ids_to_tokens(120007)
 for effort in ['no_think','low','high']:
  r=case(n,tok,effort,True);assert r['status']=='returned' and r['supervised']>0
 # Truncation can remove every label despite nonempty token IDs.
 r=case(n,tok,'no_think',True,maxlength=2);assert r['status']=='returned' and r['supervised']==0
 # User content can contain structural-token spellings; naive boundary search
 # then labels part of a user message. This is a synthetic characterization.
 injected=tok.assistant_token+'MISLABEL'+tok.eos_token+'题目D0.F=2*x+1。求3。'
 r=case(n,tok,'no_think',True,content=injected);assert r['status']=='returned'
 decoded=tok.decode(r['label_ids'],skip_special_tokens=False);r['supervised_decoded']=decoded;assert 'MISLABEL' in decoded
 if n=='Hy3':
  r=case(n,tok,'unsupported',True);assert r['status']=='exception' and r['exception']=='TypeError'
 # Empty message list forces the script's fallback branch.
 obj=env['SFTDataset'].__new__(env['SFTDataset']);obj.tokenizer=tok;obj.max_seq_length=16;obj.data_list=['{"messages":[]}']
 stream=io.StringIO()
 with contextlib.redirect_stdout(stream):
  try:
   out=obj[0];empty={'status':'returned','tokens':out['input_ids'].tolist(),'labels':out['labels'].tolist()}
  except Exception as e:empty={'status':'exception','exception':type(e).__name__,'message':str(e)}
 empty.update({'variant':n,'case':'empty_messages_fallback','stdout':stream.getvalue()});rows.append(empty)
 assert empty['status']==('returned' if n=='Hy3-preview' else 'exception')
# Replay only index names through the published cross-shard completeness predicate.
# No tensors, shard downloads or simulation of the ZeRO loader.
indexes=[]
for n in ['Hy3-preview','Hy3-preview-Base','Hy3']:
 index=json.loads((C/'hf'/n/'model.safetensors.index.json').read_bytes())['weight_map'];shards={s:[] for s in dict.fromkeys(index.values())}
 for key,shard in index.items():shards[shard].append(key)
 pending={};completed=[];premature=[]
 for shard,keys in shards.items():
  for key in keys:
   m=re.match(r'^(.*\.mlp\.experts\.)(\d+)\.(gate_proj|up_proj|down_proj)\.weight$',key)
   if m:pending.setdefault(m[1],{}).setdefault(int(m[2]),set()).add(m[3])
  for prefix,experts in list(pending.items()):
   if all(len(v)==3 for v in experts.values()) and len(experts)==max(experts)+1:
    item={'shard':shard,'prefix':prefix,'experts':len(experts),'expected':192};completed.append(item)
    if len(experts)!=192:premature.append(item)
    del pending[prefix]
 indexes.append({'variant':n,'shards':len(shards),'completed_groups':len(completed),'premature_groups':premature,'remaining_groups':{p:len(es) for p,es in pending.items()},'interpretation':'Predicate replay on names only, not a loading execution or measured tensor corruption'})
out={'passed':True,'purpose':'Reproduce and characterize boundary failures; passed does not endorse upstream training','runtime_transformers':'4.57.3','source':{'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'symbol':'SFTDataset','lines':[node.lineno,node.end_lineno]},'cases':rows,'index_predicate_replay':indexes,'training_or_deepspeed_executed':False,'explicit_adapter':'Only diagnostic tests set tokenizer.assistant_token to ID120007 spelling; original cases retained'}
with (D/'training-boundaries-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print({'characterization_passed':True,'dataset_cases':len(rows),'premature_groups':{r['variant']:len(r['premature_groups']) for r in indexes},'training_updates':0})
