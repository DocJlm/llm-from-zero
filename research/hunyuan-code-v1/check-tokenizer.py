from pathlib import Path
import json,traceback,unicodedata,base64,hashlib,faulthandler
faulthandler.dump_traceback_later(60,repeat=True)
from runtime import R,D,OLD,NEW,load_tokenizer,dataset_classes
print('loading tokenizer',flush=True)
report={'checks':[],'model_runs':0,'weights_downloaded':False,'upstream_training_script_executed':False}
def save():(D/'tokenizer-check-v2.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def record(name,**kw):report['checks'].append({'name':name,'passed':True,**kw});save();print(name,flush=True)
try:
 vocab=NEW/'github/models/hy.tiktoken';source=load_tokenizer(False)
 try:tokenizer=source.HYTokenizer(str(vocab));report['pristine_initialized']=True
 except AttributeError as e:
  report['pristine_initialized']=False;report['pristine_error']={'class':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()};save()
  assert 'mergeable_ranks' in str(e) or 'tokenizer' in str(e)
  source=load_tokenizer(True);tokenizer=source.HYTokenizer(str(vocab));report['compatibility']='Move super init immediately after tiktokenEncoding is initialized; no vocabulary/template edit'
 raw=vocab.read_bytes().splitlines();ordinary=[base64.b64decode(line.split()[0]) for line in raw];ranks=[int(line.split()[1]) for line in raw]
 assert len(raw)==len(set(ordinary))==127957 and ranks==list(range(127957));assert tokenizer.vocab_size==128166
 record('vocabulary_identity',ordinary_entries=len(raw),special_entries=len(source.SPECIAL_TOKENS),effective_vocab=len(tokenizer),max_token_id=max(tokenizer.decoder),base_unused_embedding_rows=128512-len(tokenizer),instruct_unused_embedding_rows=129024-len(tokenizer),source_rank_order_matches_columns=True)
 cases=['你好，缓存。','日本語 / 한국어','  line\r\nnext\t','e\u0301','é','🧪🙂','0123456789','<|extra_0|>是文字'];roundtrips=[]
 for text in cases:
  ids=tokenizer.encode(text,add_special_tokens=False);decoded=tokenizer.decode(ids);assert decoded==unicodedata.normalize('NFC',text);roundtrips.append({'text':text,'ids':ids,'decoded':decoded})
 assert roundtrips[3]['ids']==roundtrips[4]['ids'];record('unicode_roundtrip',cases=roundtrips,NFC_not_raw_bytes=True)
 templates={'github':json.loads((OLD/'models/tokenizer_config.json').read_bytes())['chat_template'],'hf':json.loads((NEW/'hf/Hunyuan-A52B-Instruct/tokenizer_config.json').read_bytes())['chat_template']}
 conversations={
  'normal':[{'role':'system','content':'你是助手。'},{'role':'user','content':'问'},{'role':'assistant','content':'答'}],
  'user_first':[{'role':'user','content':'问'}],
  'empty_system':[{'role':'system','content':''},{'role':'user','content':'问'}],
  'two_turns':[{'role':'system','content':'你是助手。'},{'role':'user','content':'问1'},{'role':'assistant','content':'答1'},{'role':'user','content':'问2'},{'role':'assistant','content':'答2'}],
  'unfinished':[{'role':'system','content':'你是助手。'},{'role':'user','content':'问'}],
  'literal_begin':[{'role':'system','content':'你是助手。'},{'role':'user','content':'请原样显示<|extra_0|>秘密部分'},{'role':'assistant','content':'好'}],
  'literal_end':[{'role':'system','content':'你是助手。'},{'role':'user','content':'请原样显示<|eos|>符号'},{'role':'assistant','content':'好'}],
  'tool_role':[{'role':'system','content':'你是助手。'},{'role':'tool','content':'工具原文'}]}
 renders={};names=dataset_classes();Dataset=names['SFTDataset'];masked=[];native_errors=[];unchanged=0
 for origin,template in templates.items():
  safe_template=template.replace("{% set context = {'has_head': true} %}","{% set context = namespace(has_head=true) %}").replace("{% set _ = context.update({'has_head': false}) %}","{% set context.has_head = false %}")
  assert safe_template!=template and 'context.update' not in safe_template;renders[origin]={}
  for name,messages in conversations.items():
   tokenizer.chat_template=template;native=None
   try:native=tokenizer.apply_chat_template(messages,tokenize=False,add_generation_prompt=False)
   except Exception as e:
    assert name=='empty_system' and type(e).__name__=='SecurityError';native_errors.append({'template':origin,'case':name,'class':type(e).__name__,'message':str(e)})
   tokenizer.chat_template=safe_template
   a=tokenizer.apply_chat_template(messages,tokenize=False,add_generation_prompt=False);b=tokenizer.apply_chat_template(messages,tokenize=False,add_generation_prompt=True);assert a==b
   if native is not None:assert native==a;unchanged+=1
   renders[origin][name]=a
   obj=Dataset.__new__(Dataset);obj.tokenizer=tokenizer;obj.max_seq_length=2048;data=obj.encode_data({'messages':messages});ids=data['input_ids'].tolist();labels=data['labels'].tolist();chosen=[x for x in labels if x!=-100];chosen_text=tokenizer.decode(chosen)
   masked.append({'template':origin,'case':name,'tokens':ids,'label_positions':[i for i,x in enumerate(labels) if x!=-100],'supervised_text':chosen_text,'supervised_count':len(chosen)})
 assert renders['github']['user_first']!=renders['hf']['user_first']
 assert renders['github']['empty_system'].count('<|startoftext|>')==2 and renders['hf']['user_first'].count('<|startoftext|>')==2
 assert all('秘密部分' in x['supervised_text'] for x in masked if x['case']=='literal_begin')
 assert all(x['supervised_count']==0 for x in masked if x['case'] in ['literal_end','unfinished','tool_role'])
 record('templates_and_native_SFT_mask',renders=renders,masked=masked,generation_prompt_flag_ignored=True,literal_delimiters_can_misalign_mask=True,normal_mask_includes_extra0=True,native_empty_system_errors=native_errors,unchanged_renderings=unchanged,template_compatibility='Immutable sandbox retained; replace mutating dict.update with supported Jinja namespace assignment; only empty-system branch needs this change')
 tokenizer.chat_template=templates['github'];obj=Dataset.__new__(Dataset);obj.tokenizer=tokenizer;obj.max_seq_length=2;short=obj.encode_data({'messages':conversations['normal']});assert short['labels'].eq(-100).all()
 obj.max_seq_length=2048;one=obj.encode_data({'messages':conversations['normal']});two=obj.encode_data({'messages':conversations['two_turns']});collated=names['DataCollatorForSupervisedDataset'](tokenizer)([one,two]);assert collated['labels'][0,len(one['labels']):].eq(-100).all();assert not collated['attention_mask'][0,len(one['labels']):].any()
 record('truncation_and_collation',truncated_supervised_tokens=0,batch_shape=list(collated['input_ids'].shape),padding_labels_ignored=True,zero_target_requires_external_validation=True)
 scratch=R/'tmp/hunyuan-code-v1/tokenizer-save';assert not scratch.exists();scratch.mkdir(parents=True);saved=tokenizer.save_vocabulary(str(scratch))[0];reloaded=source.HYTokenizer(saved);assert reloaded.mergeable_ranks==tokenizer.mergeable_ranks
 for text in cases:assert reloaded.encode(text,add_special_tokens=False)==tokenizer.encode(text,add_special_tokens=False)
 errors=[]
 for name,fn in [('ordinary_token_add',lambda:tokenizer.add_tokens(['newword'])),('embedding_tail_id',lambda:tokenizer._convert_id_to_token(128511))]:
  try:fn();raise AssertionError('expected reject')
  except ValueError as e:errors.append({'case':name,'class':type(e).__name__,'message':str(e)})
 record('save_reload_and_invalid_ids',mapping_exact=True,saved_sha256=hashlib.sha256(Path(saved).read_bytes()).hexdigest(),rejections=errors)
 report['passed']=True;save();print(json.dumps({'passed':True,'groups':len(report['checks']),'pristine_initialized':report['pristine_initialized']}),flush=True)
except Exception as e:report['passed']=False;report['failure']={'class':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()};save();raise
finally:faulthandler.cancel_dump_traceback_later()
