"""Offline Qwen2-VL adapter. Processor work is separate from optional weight loading.

The fixed loader follows this project's Lab101 upstream.py; model code is not vendored.
"""
from __future__ import annotations
import base64, hashlib, importlib.metadata, io, json, math, os, re, time
from pathlib import Path
from PIL import Image
from .evidence_v1 import need, exact_keys, canonical, sha
from .packet_v3 import strict_json

HERE=Path(__file__).resolve().parent
LOCK=json.loads((HERE/'qwen-model-lock-v1.json').read_text(encoding='utf-8'))
DEFAULTS={'device':'cpu','dtype':'float32','min_pixels':784,'max_pixels':200704,
          'context_limit':8192,'max_new_tokens':512,'seed':20261019}
EOS=[151645,151643]
OUTPUT_RULES='''只返回一个JSON对象，不要Markdown代码围栏。只含answer_type、claims、follow_up。
有依据时answer_type为answer，claims为1至4条，每条仅有text和citations，follow_up为null。
每条citations为1至3条。图像引用形如{"slot_id":"实际槽位","kind":"image_region","selector":{"kind":"image","units":"pixel","box":[左,上,右,下]}}。
坐标针对该槽位给出的原始视图宽高，右下为边界，不能引用模型内部patch坐标。文字引用形如{"slot_id":"实际槽位","kind":"derived_quote","quote":"逐字摘录"}。
无法支持回答时answer_type为insufficient，claims为空数组，follow_up说明缺少什么。不要输出packet_sha256，材料身份由程序关联。'''

def options(value):
    exact_keys(value,set(DEFAULTS)); value=dict(value)
    need(type(value['device']) is str and re.fullmatch(r'cpu|cuda:[0-9]+',value['device']),'invalid_device')
    need(value['dtype'] in ('float32','float16','bfloat16'),'invalid_dtype')
    need(value['device']!='cpu' or value['dtype']=='float32','cpu_requires_float32')
    for key in ['min_pixels','max_pixels','context_limit','max_new_tokens','seed']:
        need(type(value[key]) is int,'invalid_option')
    need(value['min_pixels']==784 and value['max_pixels'] in (50176,200704,401408),'invalid_pixels')
    need(1024<=value['context_limit']<=8192 and 1<=value['max_new_tokens']<=1024,'invalid_context')
    need(0<=value['seed']<2**32,'invalid_seed');return value

def file_sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
    return h.hexdigest()

def check_files(folder,records):
    folder=Path(folder).resolve();observed=[]
    for record in records:
        path=folder/record['name'];need(path.is_file(),'model_file_missing')
        need(path.resolve().is_relative_to(folder),'model_file_escape')
        if 'bytes' in record:need(path.stat().st_size==record['bytes'],'model_file_size')
        digest=file_sha(path);need(digest==record['sha256'],'model_file_digest')
        observed.append({'name':record['name'],'bytes':path.stat().st_size,'sha256':digest})
    return observed

def request_parts(packet):
    need(packet.get('packet_sha256')==sha(canonical({k:v for k,v in packet.items() if k!='packet_sha256'})),'packet_changed')
    source=packet['model_input']; bindings={b['slot_id']:b for b in packet['bindings']}
    need(len(bindings)==len(source['content']),'slot_count')
    content=[];images=[];mapping=[]
    for item in source['content']:
        slot=item['slot_id'];need(slot in bindings,'slot_binding')
        if item['modality']=='image':
            raw=base64.b64decode(item['image_base64'],validate=True)
            need(sha(raw)==bindings[slot]['view_sha256'],'payload_digest')
            with Image.open(io.BytesIO(raw)) as im:
                need(im.format=='PNG' and im.mode=='RGB' and im.size==(item['width'],item['height']),'payload_image')
                images.append(im.copy())
            label={'slot_id':slot,'modality':'image','width':item['width'],'height':item['height']}
            content.extend([{'type':'text','text':json.dumps(label,ensure_ascii=False)},{'type':'image'}])
            mapping.append({'slot_id':slot,'sha256':sha(raw),'width':item['width'],'height':item['height']})
        else:
            exact_keys(item,{'slot_id','modality','text','origin','perception_scope'})
            content.append({'type':'text','text':json.dumps(item,ensure_ascii=False)})
    content.append({'type':'text','text':'问题：'+source['question']})
    return [{'role':'system','content':source['system']+'\n'+OUTPUT_RULES},{'role':'user','content':content}],images,mapping

class QwenAdapter:
    def __init__(self,model_dir,settings):
        self.settings=options(settings);self.model_dir=Path(model_dir).resolve()
        self.progress_report={'model_loaded':False,'model_execution':'not_started'}
        self.metadata_files=check_files(self.model_dir,LOCK['metadata'])
        os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
        import torch, transformers
        from transformers import AutoProcessor,Qwen2VLProcessor,Qwen2TokenizerFast
        need(transformers.__version__==LOCK['transformers'],'transformers_version')
        self.source_files=check_files(Path(transformers.__file__).parent,LOCK['source_files'])
        auto=AutoProcessor.from_pretrained(self.model_dir,local_files_only=True,trust_remote_code=False,use_fast=False)
        tokenizer=Qwen2TokenizerFast.from_pretrained(self.model_dir,local_files_only=True)
        self.processor=Qwen2VLProcessor(auto.image_processor,tokenizer,auto.video_processor,chat_template=auto.chat_template)
        self.torch=torch;torch.set_num_threads(1)
        self.environment={name:importlib.metadata.version(name) for name in ['torch','transformers','torchvision','numpy','pillow','tokenizers','jinja2']}

    def preprocess(self,packet):
        import numpy as np
        started=time.perf_counter();messages,images,mapping=request_parts(packet)
        # Literal protocol markers in supplied prose must not become template/image controls.
        for message in messages:
            strings=[message['content']] if type(message['content']) is str else [i['text'] for i in message['content'] if i['type']=='text']
            for value in strings:
                need(not any(t in value for t in self.processor.tokenizer.all_special_tokens+['<|placeholder|>']),'reserved_marker')
        prompt=self.processor.apply_chat_template(messages,tokenize=False,add_generation_prompt=True,add_vision_id=False)
        inputs=self.processor(text=[prompt],images=images or None,return_tensors='np',
            images_kwargs={'min_pixels':self.settings['min_pixels'],'max_pixels':self.settings['max_pixels']},
            text_kwargs={'padding':False,'truncation':False})
        ids=inputs['input_ids'][0].tolist();grids=inputs.get('image_grid_thw',np.zeros((0,3),dtype=np.int64)).tolist()
        need(len(ids)+self.settings['max_new_tokens']<=self.settings['context_limit'],'context_overflow')
        starts=[i for i,x in enumerate(ids) if x==151652];ends=[i for i,x in enumerate(ids) if x==151653]
        need(len(starts)==len(ends)==len(grids)==len(mapping),'image_marker_count')
        patch_offset=0;features=0
        for index,(grid,start,end) in enumerate(zip(grids,starts,ends)):
            patches=math.prod(grid);count=patches//4
            need(patches%4==0 and end-start-1==count and ids[start+1:end]==[151655]*count,'image_marker_interval')
            mapping[index].update(grid_thw=grid,token_interval=[start+1,end],patch_interval=[patch_offset,patch_offset+patches])
            patch_offset+=patches;features+=count
        need(ids.count(151655)==features,'image_marker_total')
        if images:need(list(inputs['pixel_values'].shape)==[patch_offset,1176],'pixel_shape')
        need(sum(a.nbytes for a in inputs.values())<=16*1024*1024,'input_tensor_storage_limit')
        archive=io.BytesIO();np.savez(archive,**inputs)
        artifacts={'prompt.txt':prompt.encode('utf-8'),'inputs.npz':archive.getvalue(),'messages.json':canonical(messages)}
        report={'model':LOCK['model'],'revision':LOCK['revision'],'settings':self.settings,'environment':self.environment,
            'metadata_files':self.metadata_files,'source_files':self.source_files,'packet_sha256':packet['packet_sha256'],
            'input_tokens':len(ids),'image_mapping':mapping,'input_arrays':{k:{'shape':list(v.shape),'dtype':str(v.dtype),'sha256':sha(v.tobytes(order='C'))} for k,v in inputs.items()},
            'preprocess_seconds':time.perf_counter()-started,'tokenization_executed':True,'model_loaded':False,'model_execution':'not_started'}
        return inputs,artifacts,report

    def generate(self,inputs):
        from transformers import Qwen2VLForConditionalGeneration,GenerationConfig
        torch=self.torch;settings=self.settings;started=time.perf_counter()
        weights=check_files(self.model_dir,LOCK['weights'])
        if settings['device'].startswith('cuda:'):
            need(torch.cuda.is_available() and int(settings['device'].split(':')[1])<torch.cuda.device_count(),'device_unavailable')
        torch.manual_seed(settings['seed'])
        model=Qwen2VLForConditionalGeneration.from_pretrained(self.model_dir,local_files_only=True,trust_remote_code=False,
            use_safetensors=True,dtype=getattr(torch,settings['dtype']),attn_implementation='eager').to(settings['device']).eval()
        self.progress_report['model_loaded']=True
        need(model.config.model_type=='qwen2_vl' and settings['context_limit']<=model.config.max_position_embeddings,'model_config')
        tensors={k:torch.from_numpy(v).to(settings['device']) for k,v in inputs.items()}
        generation=GenerationConfig(do_sample=False,num_beams=1,max_new_tokens=settings['max_new_tokens'],
            eos_token_id=EOS,pad_token_id=151643,repetition_penalty=1.0,use_cache=True,return_dict_in_generate=True)
        cuda=settings['device'].startswith('cuda:')
        if cuda:torch.cuda.synchronize(settings['device'])
        load_seconds=time.perf_counter()-started;started=time.perf_counter()
        if cuda:torch.cuda.reset_peak_memory_stats(settings['device'])
        self.progress_report['model_execution']='started'
        with torch.inference_mode():result=model.generate(**tensors,generation_config=generation)
        self.progress_report['model_execution']='returned'
        if cuda:torch.cuda.synchronize(settings['device'])
        elapsed=time.perf_counter()-started;sequence=result.sequences[0].detach().cpu().tolist();prefix=inputs['input_ids'][0].tolist()
        body,generated,decoded_report=decode_generation(self.processor.tokenizer,sequence,prefix,settings['max_new_tokens'])
        metadata={'execution_kind':'local_model','backend':'transformers_qwen2_vl','model':LOCK['model'],'revision':LOCK['revision'],
            'model_loaded':True,'model_execution':'completed',
            **decoded_report,'eos_token_ids':EOS,'max_new_tokens':settings['max_new_tokens'],
            'load_and_weight_check_seconds':load_seconds,'generate_seconds':elapsed,'weights':weights,
            'generation_config':generation.to_dict(),'parameter_dtype':str(next(model.parameters()).dtype),
            'cuda_peak_allocated':torch.cuda.max_memory_allocated(settings['device']) if cuda else None,
            'cuda_peak_reserved':torch.cuda.max_memory_reserved(settings['device']) if cuda else None,'warmup_runs':0}
        return body,generated,metadata

def termination(tokens,maximum):
    need(type(tokens) is list and all(type(t) is int and t>=0 for t in tokens),'invalid_generated_ids')
    need(type(maximum) is int and maximum>0 and len(tokens)<=maximum,'invalid_generated_length')
    if not tokens:return 'empty'
    if tokens[-1] in EOS:return 'eos'
    return 'length' if len(tokens)==maximum else 'other'

def envelope(raw,packet_id):
    value=strict_json(raw);exact_keys(value,{'answer_type','claims','follow_up'})
    return canonical({'packet_sha256':packet_id,**value})


def decode_generation(tokenizer,sequence,prefix,maximum):
    # Preserve the complete returned IDs even if prefix validation or decoding fails.
    artifacts={'generated-ids.json':canonical({'full_sequence':sequence,'input_prefix':prefix})}
    report={'termination':'error','generated_ids':None}
    try:
        need(type(sequence) is list and sequence[:len(prefix)]==prefix,'generation_prefix')
        tokens=sequence[len(prefix):];report['generated_ids']=tokens
        reason=termination(tokens,maximum)
        decoded=tokenizer.decode(tokens,skip_special_tokens=False,clean_up_tokenization_spaces=False)
        artifacts['raw-decoded.txt']=decoded.encode('utf-8')
        body=tokenizer.decode(tokens[:-1] if reason=='eos' else tokens,skip_special_tokens=False,clean_up_tokenization_spaces=False).encode('utf-8')
        report['termination']=reason;return body,artifacts,report
    except Exception as exc:
        report['error']={'stage':'generation_decode','code':getattr(exc,'code',type(exc).__name__),'detail':str(exc)[:1024]}
        return b'',artifacts,report
