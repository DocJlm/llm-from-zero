"""Pinned offline Qwen2-VL preprocessing and authored sequence decoding.

Only the processor/tokenizer/config and the stateless position helper are used.
No pretrained or random model is instantiated by this module.
"""
import importlib.util
from pathlib import Path

import numpy as np

from evidence_eval import (HERE, ROOT, ContractError, canonical, exact_keys, identity,
    payload_digest, read_json, require, rgb_descriptor, sha)

SPEC_SHA = 'f6393de8abfb969593372182b56e371561043f13a8661945f8185091b87492c4'


def array_identity(array):
    value = np.ascontiguousarray(array)
    return dict(shape=list(value.shape),dtype=str(value.dtype),sha256=sha(value.tobytes()))


def check_budget(prompt, reserve, limit):
    require(all(type(v) is int and v>0 for v in (prompt,reserve,limit)) and limit<=32768, 'context budget type/range')
    require(prompt+reserve<=limit, 'prompt plus reserved generation exceeds context')


def model_arrays(arrays):
    names = ['input_ids','attention_mask']
    if len(arrays['pixel_values']):
        names += ['pixel_values','image_grid_thw']
    return {k:arrays[k] for k in names}


def independent_positions(ids, grids):
    """Direct text counter plus row/column coordinates; does not call upstream helper."""
    values = [[],[],[]]
    cursor = offset = 0
    for grid in grids:
        begin = ids.index(151655,cursor)
        for _ in range(cursor,begin):
            for axis in values: axis.append(offset)
            offset += 1
        _,height,width = grid
        height //= 2; width //= 2
        for y in range(height):
            for x in range(width):
                values[0].append(offset)
                values[1].append(offset+y)
                values[2].append(offset+x)
        cursor = begin+height*width
        offset += max(height,width)
    for _ in range(cursor,len(ids)):
        for axis in values: axis.append(offset)
        offset += 1
    return np.asarray(values,dtype=np.int64)


class Processor:
    def __init__(self):
        require(sha((HERE/'processor-spec-v1.json').read_bytes())==SPEC_SHA,'processor specification changed')
        self.spec = read_json(HERE/'processor-spec-v1.json')
        for key in ('backend','source_manifest'):
            reference = self.spec[key]
            require(identity(ROOT/reference['path'])==reference, 'pinned helper/source manifest changed')
        require(sha((HERE/'evidence_eval.py').read_bytes())==self.spec['evaluation_module_sha256'],'evaluation projection changed')
        source = ROOT/self.spec['backend']['path']
        module_spec = importlib.util.spec_from_file_location('lab103_fixed_backend',source)
        module = importlib.util.module_from_spec(module_spec)
        module_spec.loader.exec_module(module)
        self.backend = module.Backend(ROOT,with_internvl=False)
        require(self.backend.metadata['packages']==self.spec['packages'],'processor environment differs from declared CPU baseline')
        require(self.backend.metadata['model_revision']==self.spec['revision'],'model metadata revision mismatch')
        self.processor = self.backend.processor
        self.tokenizer = self.processor.tokenizer
        self.tokenizer.padding_side='left'
        self.cache = {}
        from transformers import GenerationConfig
        self.generation_config = GenerationConfig(**self.spec['generation'])
        self.generation_config.validate()
        self.metadata = dict(**self.backend.metadata,processor_spec=identity(HERE/'processor-spec-v1.json'),template_sha256=sha(self.processor.chat_template.encode('utf-8')),backend=self.spec['backend'],source_manifest=self.spec['source_manifest'],generation=self.spec['generation'])

    def render(self,payload):
        exact_keys(payload, {'text','images'}, 'model payload')
        require(type(payload['text']) is str and type(payload['images']) is list,'payload types')
        require(not any(s in payload['text'] for s in self.tokenizer.all_special_tokens),'user text contains reserved control token')
        for im in payload['images']:
            require(im.mode=='RGB' and im.size==(640,480) and not im.info and not getattr(im,'filename',''),'unsanitized image input')
        content=[dict(type='image') for _ in payload['images']]+[dict(type='text',text=payload['text'])]
        prompt=self.processor.apply_chat_template([dict(role='user',content=content)],tokenize=False,add_generation_prompt=True,add_vision_id=True)
        require(prompt.endswith('<|im_start|>assistant\n'),'generation header missing')
        require(prompt.count('<|image_pad|>')==len(payload['images']),'template image slots mismatch')
        return prompt

    def image_reference(self,im,budget):
        key=(rgb_descriptor(im)['rgb_sha256'],budget)
        if key not in self.cache:
            values=self.processor.image_processor(images=[im],return_tensors='np',min_pixels=self.spec['min_pixels'],max_pixels=self.spec['budgets'][budget]['max_pixels'])
            self.cache[key]={k:np.asarray(v) for k,v in values.items()}
        return self.cache[key]

    def audit(self,payloads,prompts,arrays,raw_keys,budget):
        geometry=self.spec['budgets'][budget]
        images=[im for p in payloads for im in p['images']]
        require(('pixel_values' in raw_keys)==bool(images) and ('image_grid_thw' in raw_keys)==bool(images),'unexpected raw visual state')
        require(set(raw_keys)==({'input_ids','attention_mask','mm_token_type_ids','pixel_values','image_grid_thw'} if images else {'input_ids','attention_mask','mm_token_type_ids'}),'unexpected processor fields')
        ids,masks=arrays['input_ids'],arrays['attention_mask']
        require(ids.ndim==2 and masks.shape==ids.shape and ids.shape[0]==len(payloads),'token batch shape')
        require(np.all((masks==0)|(masks==1)),'attention mask not binary')
        require(arrays['pixel_values'].shape==(len(images)*geometry['patches'],1176),'patch array shape')
        require(arrays['image_grid_thw'].shape==(len(images),3),'image grid count')
        require(arrays['position_ids'].shape==(3,len(payloads),ids.shape[1]),'position shape')
        require(np.array_equal(arrays['mm_token_type_ids'],(ids==151655).astype(np.int64)),'multimodal token marks')
        cursor=grid_cursor=0;traces=[]
        for row_index,(payload,prompt) in enumerate(zip(payloads,prompts,strict=True)):
            mask=masks[row_index].astype(bool)
            values=ids[row_index,mask].tolist();length=len(values);pad=ids.shape[1]-length
            require(masks[row_index].tolist()==[0]*pad+[1]*length,'left padding policy')
            require(np.all(ids[row_index,:pad]==self.spec['generation']['pad_token_id']),'pad IDs')
            check_budget(length,self.spec['generation']['max_new_tokens'],self.spec['context_limit'])
            starts=[i for i,v in enumerate(values) if v==151652];ends=[i for i,v in enumerate(values) if v==151653]
            require(len(starts)==len(ends)==len(payload['images']),'visual marker count')
            occurrences=[];grids=[]
            for ordinal,(im,start,end) in enumerate(zip(payload['images'],starts,ends,strict=True)):
                grid=arrays['image_grid_thw'][grid_cursor].tolist()
                require(grid==geometry['grid_thw'],'hand grid arithmetic mismatch')
                require(end-start-1==geometry['visual_tokens'] and values[start+1:end]==[151655]*geometry['visual_tokens'],'visual token span')
                reference=self.image_reference(im,budget)
                patches=arrays['pixel_values'][cursor:cursor+geometry['patches']]
                require(np.array_equal(reference['image_grid_thw'][0],grid) and np.array_equal(reference['pixel_values'],patches),'occurrence pixel order mismatch')
                occurrences.append(dict(occurrence=ordinal,grid=grid,patch_interval=[cursor,cursor+geometry['patches']],unpadded_token_interval=[start+1,end],padded_token_interval=[pad+start+1,pad+end],decoded=rgb_descriptor(im),processed=array_identity(patches)))
                grids.append(grid);cursor+=geometry['patches'];grid_cursor+=1
            expanded=prompt.replace('<|image_pad|>','<|image_pad|>'*geometry['visual_tokens'])
            require(self.tokenizer(expanded,add_special_tokens=False)['input_ids']==values,'expanded template and actual token IDs differ')
            reference_positions=independent_positions(values,grids)
            require(np.array_equal(arrays['position_ids'][:,row_index,:][:,mask],reference_positions),'independent3-axis position mismatch')
            expected_delta=len(payload['images'])*geometry['rope_delta_per_image']-pad
            require(int(arrays['rope_deltas'][row_index,0])==expected_delta,'position delta mismatch')
            require(values.count(151655)==len(payload['images'])*geometry['visual_tokens'],'visual token total')
            traces.append(dict(row=row_index,request_sha256=payload_digest(payload),raw_template=prompt,input_tokens=length,padding=pad,image_occurrences=occurrences,visual_tokens=values.count(151655),rope_delta=expected_delta,independent_positions=array_identity(reference_positions)))
        require(cursor==len(arrays['pixel_values']) and grid_cursor==len(arrays['image_grid_thw']),'unused image rows')
        check_budget(ids.shape[1],self.spec['generation']['max_new_tokens'],self.spec['context_limit'])
        return dict(budget=budget,raw_processor_keys=sorted(raw_keys),model_input_keys=list(model_arrays(arrays)),rows=traces,arrays={k:array_identity(v) for k,v in arrays.items()},model_arrays_sha256=sha(canonical({k:array_identity(v) for k,v in model_arrays(arrays).items()})))

    def encode(self,payloads,budget='low'):
        require(type(payloads) is list and payloads and budget in self.spec['budgets'],'encoding request/budget')
        prompts=[self.render(p) for p in payloads]
        images=[im for p in payloads for im in p['images']]
        values=self.processor(text=prompts,images=images or None,return_tensors='np',images_kwargs=dict(min_pixels=self.spec['min_pixels'],max_pixels=self.spec['budgets'][budget]['max_pixels']),text_kwargs=dict(padding=True,truncation=False,return_mm_token_type_ids=True))
        raw_keys=set(values)
        arrays={k:np.asarray(v) for k,v in values.items()}
        arrays.setdefault('pixel_values',np.empty((0,1176),dtype=np.float32))
        arrays.setdefault('image_grid_thw',np.empty((0,3),dtype=np.int64))
        from transformers.models.qwen2_vl.modeling_qwen2_vl import Qwen2VLModel
        torch=self.backend.torch
        positions,deltas=Qwen2VLModel.get_rope_index(self.backend.carrier,torch.from_numpy(arrays['input_ids']),image_grid_thw=torch.from_numpy(arrays['image_grid_thw']) if images else None,attention_mask=torch.from_numpy(arrays['attention_mask']))
        arrays['position_ids']=positions.numpy();arrays['rope_deltas']=deltas.numpy()
        return arrays,self.audit(payloads,prompts,arrays,raw_keys,budget)


def decode_sequences(sequences,input_ids,tokenizer,generation):
    sequences=np.asarray(sequences);inputs=np.asarray(input_ids)
    require(sequences.ndim==inputs.ndim==2 and sequences.shape[0]==inputs.shape[0] and sequences.shape[1]>=inputs.shape[1] and np.issubdtype(sequences.dtype,np.integer),'generated sequence shape/type')
    width=inputs.shape[1]
    require(np.array_equal(sequences[:,:width],inputs),'generated prefix differs from full input width')
    suffix=sequences[:,width:];limit=generation['max_new_tokens']
    require(0<suffix.shape[1]<=limit,'generated suffix empty or exceeds budget')
    known=set(tokenizer.get_vocab().values());special=set(tokenizer.all_special_ids)
    eos=set(generation['eos_token_id']);pad=generation['pad_token_id'];rows=[]
    for values in suffix:
        ids=[int(v) for v in values]
        require(all(v in known for v in ids),'unknown generated token')
        stops=[i for i,v in enumerate(ids) if v in eos]
        if stops:
            end=stops[0];body=ids[:end]
            require(all(v==pad for v in ids[end+1:]),'nonpad after first EOS')
            state,finish='ok','eos';count=end+1
        else:
            require(len(ids)==limit,'short stop without EOS')
            end=None;body=ids;state,finish='length','length';count=len(ids)
        require(not any(v in special for v in body),'control token in generated body')
        text=tokenizer.decode(body,skip_special_tokens=False,clean_up_tokenization_spaces=False)
        rows.append(dict(status=state,finish_reason=finish,raw_text=text,error=None,new_ids=ids,body_ids=body,first_eos=end,generated_tokens=count,input_width=width,raw_decode=tokenizer.decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False)))
    return rows
