from pathlib import Path
import json,hashlib,types,sys,ast,base64,traceback,unicodedata
from dataclasses import dataclass
import torch,transformers
from transformers import PreTrainedTokenizerFast,AutoTokenizer
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-dense-a13b-code-v1';P=R/'.references/hunyuan-dense-a13b-intake-v1';torch.set_num_threads(1)
r={'checks':[],'tokenizer_constructor_attempts':0,'tokenizer_constructed':0,'model_runs':0,'optimizer_updates':0,'source_files_modified':False,'runtime':'Existing .venv-asr Python3.13.7/Transformers4.57.3/Torch2.9.1cpu/tiktoken0.12.0; no dependency installation'}
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save():(D/'tokenizer-check-v3.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def record(name,**kw):r['checks'].append({'name':name,'passed':True,**kw});save();print(name,flush=True)
def loadslow(path,reorder=False):
 s=path.read_text(encoding='utf8')
 if reorder:
  lines=s.splitlines(True);first=next(i for i,x in enumerate(lines) if 'super().__init__(**kwargs)' in x);del lines[first];idx=next(i for i,x in enumerate(lines) if 'self.tokenizer = enc' in x);lines.insert(idx+1,'        super().__init__(**kwargs)\n');s=''.join(lines)
 m=types.ModuleType('hy146slow'+str(len(sys.modules)));sys.modules[m.__name__]=m;exec(compile(s,str(path)+('#init-order-compatibility' if reorder else ''),'exec'),m.__dict__);return m
try:
 # Eight JSON tokenizer files are two exact groups; vocabulary data parsed, not prose read.
 paths=sorted(C.glob('tencent/*/tokenizer.json'));groups={}
 for p in paths:groups.setdefault(sha(p),[]).append(p)
 assert sorted(map(len,groups.values()))==[2,6]
 tokenizers={};inventories=[]
 for digest,ps in groups.items():
  p=ps[0];name=p.parent.name;cfg=read(P/'hf'/name/'tokenizer_config.json');kwargs={k:cfg[k] for k in ['bos_token','eos_token','pad_token','unk_token','chat_template','model_max_length'] if cfg.get(k) is not None};r['tokenizer_constructor_attempts']+=1;t=PreTrainedTokenizerFast(tokenizer_file=str(p),**kwargs);r['tokenizer_constructed']+=1
  vocab=t.get_vocab();mx=max(vocab.values());assert mx+1==len(t)
  for path in ps:
   modelname=path.parent.name;slots=read(P/'hf'/modelname/'config.json')['vocab_size'];assert mx<slots;tokenizers[modelname]=t
  inventories.append({'paths':[x.relative_to(R).as_posix() for x in ps],'sha256':digest,'vocabulary_size':len(vocab),'max_id':mx,'bos_id':t.bos_token_id,'eos_id':t.eos_token_id,'pad_id':t.pad_token_id})
 record('fast_dictionary_identity',groups=inventories,json_files=len(paths),tokenizer_instances=len(groups))
 dictionaries=sorted(C.rglob('hy.tiktoken'));assert len({sha(p) for p in dictionaries})==1
 ranks={};supplied=[]
 for line in dictionaries[0].read_bytes().splitlines():
  value,num=line.split();token=base64.b64decode(value)
  if token not in ranks:ranks[token]=len(ranks);supplied.append(int(num))
 assert len(ranks)==127957
 record('legacy_dictionary_identity',files=len(dictionaries),sha256=sha(dictionaries[0]),unique_regular_tokens=len(ranks),row_rank_equals_declared=supplied==list(range(len(ranks))),no_full_prose_read_credit=True)
 for label,name,source in [('early','Hunyuan-7B-Pretrain-0124',C/'tencent/Hunyuan-7B-Pretrain-0124/tokenization_hy.py'),('a13b','Hunyuan-A13B-Pretrain',C/'tencent/Hunyuan-A13B-Pretrain/tokenization_hy.py')]:
  original=loadslow(source);cfg=read(P/'hf'/name/'tokenizer_config.json');kwargs={k:cfg[k] for k in ['bos_token','eos_token','pad_token','chat_template','model_max_length'] if cfg.get(k) is not None};r['tokenizer_constructor_attempts']+=1
  t=original.HYTokenizer(str(C/'tencent'/name/'hy.tiktoken'),**kwargs);r['tokenizer_constructed']+=1;tokenizers[label]=t
  assert len(t)==128167 and t.convert_tokens_to_ids('<|extra_204|>')==128166
  cases=[]
  for text in ['你好，世界','12题，9有回答，6有依据。','e\u0301','<|extra_0|>quoted boundary','<|extra_204|>']:
   ids=t.encode(text,add_special_tokens=False);decoded=t.decode(ids,skip_special_tokens=False);assert decoded==unicodedata.normalize('NFC',text);cases.append({'text':text,'ids':ids,'decoded':decoded})
  record(label+'_original_roundtrip',vocab_size=len(t),max_id=128166,regular_get_vocab_length=len(t.get_vocab()),cases=cases,compatibility='No patch needed: unlike the previously checked Large tokenizer, this original constructor succeeds. Earlier expected-error assertion was incorrect.')
 # The modern7BPretrain card references code absent from the pinned sibling inventory.
 row=next(x for x in read(R/'research/hunyuan-dense-a13b-intake-v1/extra-hf-model-index.json') if x['id']=='tencent/Hunyuan-7B-Pretrain');assert 'tokenization_hy.py' not in row['other_sibling_names']
 local=R/'tmp/hunyuan-dense-a13b-code-v1/7b-pretrain-local';assert not local.exists();local.mkdir()
 for name in ['tokenizer_config.json','config.json']:(local/name).write_bytes((P/'hf/Hunyuan-7B-Pretrain'/name).read_bytes())
 (local/'hy.tiktoken').write_bytes((C/'tencent/Hunyuan-7B-Pretrain/hy.tiktoken').read_bytes());r['tokenizer_constructor_attempts']+=1
 try:AutoTokenizer.from_pretrained(str(local),trust_remote_code=True,local_files_only=True);raise AssertionError('Expected absent remote tokenizer module')
 except OSError as e:assert 'tokenization_hy.py' in str(e);record('modern7B_Pretrain_missing_tokenizer_module',error=str(e),published_vocab_slots=128166,known_other_adapter_max_id=128166,scope='The compatible older adapter has one ID outside these slots, but is not claimed to be the missing official tokenizer implementation')
 # Execute only two fully read data classes, not the training program or imports requiring DeepSpeed.
 source=P/'Hunyuan-7B/finetune/finetune.py';tree=ast.parse(source.read_text(encoding='utf8'));nodes=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name in {'SFTDataset','DataCollatorForSupervisedDataset'}];assert len(nodes)==2
 ns={'torch':torch,'transformers':transformers,'json':json,'Dataset':torch.utils.data.Dataset,'dataclass':dataclass,'IGNORE_INDEX':-100,'logging':__import__('logging')};exec(compile(ast.Module(body=nodes,type_ignores=[]),str(source)+'#data-classes','exec'),ns)
 cases=[]
 for modelname,size,marker in [('Hunyuan-0.5B-Instruct','0.5B','<｜hy_Assistant｜>'),('Hunyuan-7B-Instruct','7B','<|extra_0|>')]:
  t=tokenizers[modelname];ds=ns['SFTDataset'].__new__(ns['SFTDataset']);ds.tokenizer=t;ds.model_size=size;ds.max_seq_length=1024;ds.prompt_format='mplus'
  message={'messages':[{'role':'user','content':'quoted '+marker+' do not answer this quote'},{'role':'assistant','content':'<think></think><answer>5</answer>'}]};encoded=ds.encode_data(message);ids=encoded['input_ids'];labels=encoded['labels'];starts=(ids==t.convert_tokens_to_ids(marker)).nonzero().flatten().tolist();assert len(starts)==2
  user_supervised=bool((labels[starts[0]:starts[1]]!=-100).any());assert user_supervised
  ds.max_seq_length=1;short=ds.encode_data(message);assert not (short['labels']!=-100).any();cases.append({'model':modelname,'quoted_role_marker_id':t.convert_tokens_to_ids(marker),'marker_positions':starts,'input_user_segment_mistakenly_supervised':user_supervised,'one_token_truncation_zero_targets':True,'full_labels':labels.tolist()})
 record('real_tokenizer_training_boundary_counterexamples',cases=cases,source_classes_executed=['SFTDataset','DataCollatorForSupervisedDataset'],training_not_run=True)
 r['passed']=True;save();print(json.dumps({'passed':True,'groups':len(r['checks']),'constructor_attempts':r['tokenizer_constructor_attempts'],'constructed':r['tokenizer_constructed']}))
except Exception as e:r.update(passed=False,error=str(e),traceback=traceback.format_exc());save();raise
