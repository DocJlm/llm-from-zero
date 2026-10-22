from runtime import R,D,C,load
import hashlib,json,traceback
import numpy as np,torch
from PIL import Image
from transformers import GPT2TokenizerFast,GPT2Tokenizer
torch.set_num_threads(1)
out=D/'processor-check.json';assert not out.exists()
im=load('image_processor');pr=load('processing_minimax_vl_01')
cfg=json.loads((C/'preprocessor_config.json').read_bytes());ip=im.ImageProcessor(**cfg)
tokdir=R/'.references/minimax01-vision-v1/tokenizer'
fast=GPT2TokenizerFast.from_pretrained(tokdir,local_files_only=True)
slow=GPT2Tokenizer.from_pretrained(tokdir,local_files_only=True)
token_checks={}
for name,tok in [('fast',fast),('slow',slow)]:
 token_checks[name]={'class':type(tok).__name__,'length':len(tok),'ids':{s:tok.encode(s,add_special_tokens=False) for s in ['<image>','<image>[','<beginning_of_sentence>','<end_of_sentence>','<pad>']},'special_map':tok.special_tokens_map}
assert token_checks['fast']['ids']['<image>']==[200025]
fast.pad_token='<pad>';fast.padding_side='left'
proc=pr.MiniMaxVL01Processor(image_processor=ip,tokenizer=fast,chat_template=json.loads((C/'chat_template.json').read_bytes())['chat_template'])
def fixture(w,h):
 yy,xx=np.indices((h,w));return Image.fromarray(np.stack([xx%256,yy%256,(xx+2*yy)%256],-1).astype(np.uint8))
messages=[{'role':'user','content':[{'type':'image'},{'type':'text','text':'图中两种颜色在哪？'}]}]
prompt=fast.apply_chat_template(messages,tokenize=False,add_generation_prompt=True);assert prompt.count('<image>')==1
cases=[]
for w,h in [(336,336),(672,336),(336,672),(1000,673),(673,1000),(2016,1008),(1008,2016)]:
 image=fixture(w,h);result=proc(images=[image],text=prompt,return_tensors='pt')
 count=int((result['input_ids']==200025).sum());expected=pr.get_num_token(h,w,ip.image_grid_pinpoints,14)
 assert count==expected
 assert result['image_sizes'].tolist()==[[h,w]] and all(tuple(p.shape)==(3,336,336) for p in result['pixel_values'])
 # Normalized RGB at a known pixel of the thumbnail (exact for constant-color fixture).
 cases.append({'width':w,'height':h,'tiles_including_thumbnail':len(result['pixel_values']),'placeholder_count':count,'helper_count':expected,'input_length':result['input_ids'].shape[-1], 'pixel_dtype':str(result['pixel_values'][0].dtype),'pixel_shape':list(result['pixel_values'][0].shape)})
 # Test custom .to preserving integer IDs and casting only float tensors.
 result.to(torch.float64);assert result['input_ids'].dtype==torch.int64 and result['pixel_values'][0].dtype==torch.float64
 del result,image
constant=ip(Image.new('RGB',(336,336),(255,0,128)),return_tensors='pt')
expected=(torch.tensor([1.,0.,128/255])-torch.tensor(cfg['image_mean']))/torch.tensor(cfg['image_std'])
torch.testing.assert_close(constant['pixel_values'][0][:,0,0],expected)
batch=proc(images=[fixture(336,336),fixture(672,336),fixture(336,672)],text=['A<image>B<image>C','D<image>E'],padding=True,return_tensors='pt')
batch_counts=(batch['input_ids']==200025).sum(-1).tolist();expected_batch=[pr.get_num_token(336,336,ip.image_grid_pinpoints,14)+pr.get_num_token(336,672,ip.image_grid_pinpoints,14),pr.get_num_token(672,336,ip.image_grid_pinpoints,14)]
assert batch_counts==expected_batch and len(batch['pixel_values'])==8
diagnostics=[]
for name,kwargs in [('image-only',{'images':[fixture(8,8)]}),('more-markers-than-images',{'images':[fixture(8,8)],'text':'<image><image>'}),('more-images-than-markers',{'images':[fixture(8,8),fixture(9,9)],'text':'<image>'})]:
 try:
  z=proc(**kwargs,return_tensors='pt');row={'name':name,'outcome':'returned','image_sizes':z['image_sizes'].tolist(),'image_token_count':int((z['input_ids']==200025).sum())}
 except Exception as e:
  row={'name':name,'outcome':'exception','type':type(e).__name__,'error':str(e)}
  (D/(name+'-traceback.txt')).write_text(traceback.format_exc(),encoding='utf8')
 diagnostics.append(row)
report={'script_sha256':hashlib.sha256((D/'check-processor.py').read_bytes()).hexdigest(),'scope':'Actual complete image/processor modules on existing Transformers4.57.3, actual fixed tokenizer payload. No vision/language model or GPU.',
 'tokenizers_loaded':2,'template_calls':1,'paired_processor_success_calls':8,'diagnostic_processor_calls':3,'additional_direct_image_processor_calls':1,'cases':cases,
 'token_checks':token_checks,'batch_image_counts':batch_counts,'batch_tiles':len(batch['pixel_values']),'constant_RGB_normalized':constant['pixel_values'][0][:,0,0].tolist(),'diagnostics':diagnostics,
 'legacy_processing':pr.LEGACY_PROCESSING,'processor_for_vllm':im.processor_for_vllm,'GPU_calls':0,'model_calls':0}
out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'cases':cases,'tokens':token_checks,'diagnostics':diagnostics},ensure_ascii=False))
