from runtime import R,C
from pathlib import Path
import copy,json,time,traceback,faulthandler
faulthandler.dump_traceback_later(90,repeat=True)
D=Path(__file__).resolve().parent
print('loading real processor and tiny model',flush=True)
import torch
from transformers import AutoProcessor,AutoConfig
from transformers.models.glm5_next.configuration_glm5_next import Glm5NextConfig
from transformers.models.glm5_next.modeling_glm5_next import Glm5NextForConditionalGeneration
from transformers.video_utils import VideoMetadata
torch.set_num_threads(1);torch.manual_seed(137)
processor=AutoProcessor.from_pretrained(C/'tokenizer',local_files_only=True)
published=AutoConfig.from_pretrained(C/'tokenizer',local_files_only=True)
prior=json.loads((D/'tiny-pipeline.json').read_bytes())
tc=prior['text_config'];tc.update(vocab_size=published.text_config.vocab_size,pad_token_id=published.text_config.pad_token_id,
 bos_token_id=published.text_config.bos_token_id,eos_token_id=published.text_config.eos_token_id)
vc=prior['vision_config'];vc.update(patch_size=14,temporal_patch_size=2,image_size=112)
mmkeys=['image_token_id','video_token_id','image_start_token_id','image_end_token_id','video_start_token_id','video_end_token_id']
config=Glm5NextConfig(text_config=tc,vision_config=vc,attn_implementation='eager',**{k:getattr(published,k) for k in mmkeys})
model=Glm5NextForConditionalGeneration(config).eval()
calls={'model_forwards':0,'vision_forwards':0,'text_forwards':0,'processor_calls':0,'template_calls':0}
def hook(key):
 def f(*_):calls[key]+=1
 return f
model.register_forward_pre_hook(hook('model_forwards'));model.model.visual.register_forward_pre_hook(hook('vision_forwards'))
model.model.language_model.register_forward_pre_hook(hook('text_forwards'))
rows=[];start=time.perf_counter()
def record(name,fn):
 before=calls.copy()
 try:row={'name':name,'passed':True,**fn()}
 except Exception as e:
  row={'name':name,'passed':False,'error':type(e).__name__,'message':str(e)}
  (D/(name+'-traceback.txt')).write_text(traceback.format_exc(),encoding='utf-8')
 row['calls']={k:calls[k]-before[k] for k in calls};rows.append(row)
 with (D/'processor-progress.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')
 print(json.dumps(row,ensure_ascii=False),flush=True)
img=torch.arange(3*112*112).remainder(256).to(torch.uint8).reshape(3,112,112)
video=torch.stack([img,255-img,img.flip(-1)],dim=0)
inputs={}
def prepare(kind):
 messages=[{'role':'user','content':[{'type':kind},{'type':'text','text':'描述内容。'}]}]
 prompt=processor.apply_chat_template(messages,tokenize=False,add_generation_prompt=True);calls['template_calls']+=1
 kwargs={'images':[img]} if kind=='image' else {'videos':[video],'do_sample_frames':False,
  'video_metadata':[VideoMetadata(total_num_frames=3,fps=2.,duration=1.5,frames_indices=[0,1,2])]}
 data=processor(text=[prompt],return_tensors='pt',**kwargs);calls['processor_calls']+=1
 inputs[kind]=data
 with torch.no_grad():out=model(**data,use_cache=True,logits_to_keep=1)
 assert torch.isfinite(out.logits).all()
 types=data['mm_token_type_ids'];modal_type=1 if kind=='image' else 2
 expected=int(data['image_grid_thw' if kind=='image' else 'video_grid_thw'].prod(-1).sum()//4)
 assert int((types==modal_type).sum())==expected
 return {'prompt':prompt,'input_shape':list(data['input_ids'].shape),'logits_shape':list(out.logits.shape),
  'grid':data['image_grid_thw' if kind=='image' else 'video_grid_thw'].tolist(),'mm_placeholder_count':expected,
  'mm_type_counts':{str(i):int((types==i).sum()) for i in range(3)},
  'special_token_ids':{k:getattr(config,k) for k in mmkeys},
  'input_ids':data['input_ids'].tolist()}
record('released-processor-image',lambda:prepare('image'))
record('released-processor-video',lambda:prepare('video'))
def generate(kind,beams):
 data=inputs[kind]
 with torch.no_grad():
  out=model.generate(**data,max_new_tokens=2,do_sample=False,num_beams=beams,eos_token_id=None,
    pad_token_id=config.text_config.pad_token_id)
 assert out.shape[-1]==data['input_ids'].shape[-1]+2
 return {'num_beams':beams,'generated_ids':out[0,-2:].tolist(),'output_shape':list(out.shape)}
for kind in ['image','video']:
 for beams in [1,2]:
  record(f'{kind}-generate-beams{beams}',lambda kind=kind,beams=beams:generate(kind,beams))
report={'random_small_weights':True,'released_weights_loaded':False,'seed':137,
 'trainable_parameter_count':sum(p.numel() for p in model.parameters()),'rows':rows,'calls':calls,
 'tokenizer_class':type(processor.tokenizer).__name__,'tokenizer_len':len(processor.tokenizer),
 'processor_class':type(processor).__name__,'image_class':type(processor.image_processor).__name__,
 'video_class':type(processor.video_processor).__name__,'optimizer_steps':0,'backward_calls':0,'GPU_calls':0,
 'elapsed_seconds':time.perf_counter()-start,'upstream_files_modified':False}
out=D/'real-processor.json';assert not out.exists();out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
faulthandler.cancel_dump_traceback_later()
print(json.dumps({'finished':True,'passed_cases':sum(r['passed'] for r in rows),'cases':len(rows),'calls':calls}),flush=True)
