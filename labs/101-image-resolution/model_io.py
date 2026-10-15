"""Offline model-protocol inputs and explicit assistant supervision for the pinned template."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

from pipeline import ContractError,RESERVED,qwen_geometry


class ModelAssets:
    def __init__(self,repo,input_dir):
        self.repo=Path(repo).resolve();self.input_dir=Path(input_dir).resolve()
        records=json.loads((self.input_dir/'assets.json').read_text(encoding='utf-8'))
        self.records={r['id']:r for r in records}
        if len(records)!=len(self.records):raise ContractError('duplicate_asset_id')

    def open(self,key):
        if key not in self.records:raise ContractError('unknown_image',image_id=key)
        record=self.records[key];path=(self.repo/record['path']).resolve()
        lab=self.input_dir.parent
        if not any(path.is_relative_to(folder) for folder in [lab/'assets',self.input_dir/'images']):
            raise ContractError('invalid_asset_path')
        data=path.read_bytes()
        if len(data)!=record['identity']['bytes'] or hashlib.sha256(data).hexdigest()!=record['identity']['sha256']:
            raise ContractError('image_identity_changed')
        with Image.open(path) as source:
            if source.mode!='RGB' or source.size!=(record['width'],record['height']):
                raise ContractError('image_dimension_changed')
            return source.copy()


def text_ok(text,code='invalid_text'):
    if not isinstance(text,str) or not text.strip():raise ContractError(code)
    if any(token in text for token in RESERVED):raise ContractError('reserved_marker')


def validate_request(request,assets):
    if set(request)!={'id','messages','image_order','group','split'}:raise ContractError('unexpected_field')
    messages=request['messages']
    if not isinstance(messages,list) or not messages:raise ContractError('invalid_messages')
    if any(not isinstance(m,dict) or m.get('role') not in ('user','assistant') for m in messages):
        raise ContractError('invalid_role')
    if messages[-1]['role']!='user':raise ContractError('final_user_required')
    order=[]
    for index,message in enumerate(messages):
        if set(message)!={'role','content'}:raise ContractError('unexpected_field')
        if message['role']!=('user' if index%2==0 else 'assistant'):raise ContractError('invalid_role_order')
        content=message['content']
        if message['role']=='assistant':
            if isinstance(content,list) and any(isinstance(x,dict) and x.get('type')=='image' for x in content):
                raise ContractError('assistant_image_forbidden')
            text_ok(content)
        else:
            if not isinstance(content,list) or not content:raise ContractError('invalid_content')
            text_count=0
            for item in content:
                if not isinstance(item,dict):raise ContractError('invalid_content')
                if item.get('type')=='image' and set(item)=={'type','image_id'}:
                    if not isinstance(item['image_id'],str):raise ContractError('invalid_image_list')
                    order.append(item['image_id'])
                elif item.get('type')=='text' and set(item)=={'type','text'}:
                    text_ok(item['text']);text_count+=1
                else:raise ContractError('invalid_content')
            if not text_count:raise ContractError('invalid_text')
    if not isinstance(request['image_order'],list) or len(request['image_order'])!=len(order) or not order:
        raise ContractError('image_count_mismatch')
    if request['image_order']!=order:raise ContractError('image_order_mismatch')
    if any(key not in assets.records for key in order):raise ContractError('unknown_image')
    return order


def template_messages(messages):
    result=[]
    for m in messages:
        if m['role']=='assistant':result.append(dict(role='assistant',content=m['content']))
        else:
            # Asset names, paths, groups and answer references never enter model-visible text.
            content=[{'type':'image'} if c['type']=='image' else {'type':'text','text':c['text']} for c in m['content']]
            result.append(dict(role='user',content=content))
    return result


def render(backend,messages,generation):
    return backend.processor.apply_chat_template(template_messages(messages),tokenize=False,
        add_generation_prompt=generation,add_vision_id=True)


def encode(backend,raw,images,min_pixels,max_pixels):
    return backend.processor(text=[raw],images=images,return_tensors='np',
        images_kwargs=dict(min_pixels=min_pixels,max_pixels=max_pixels),
        text_kwargs=dict(truncation=False,padding=False,return_mm_token_type_ids=True))


def inspect_encoding(output,order,plans,assets):
    ids=output['input_ids'][0].tolist();grids=output['image_grid_thw'].tolist()
    if grids!=[p['grid_thw'] for p in plans]:raise ContractError('processed_grid_mismatch')
    if list(output['pixel_values'].shape)!=[sum(math.prod(g) for g in grids),1176]:
        raise ContractError('processed_patch_count_mismatch')
    starts=[i for i,x in enumerate(ids) if x==151652];ends=[i for i,x in enumerate(ids) if x==151653]
    visual=sum(p['visual_tokens'] for p in plans)
    if len(starts)!=len(order) or len(ends)!=len(order) or ids.count(151655)!=visual:
        raise ContractError('processed_marker_mismatch')
    mapping=[];patch_start=0;feature_start=0
    for i,(key,start,end,plan,grid) in enumerate(zip(order,starts,ends,plans,grids)):
        count=plan['visual_tokens'];patch_count=math.prod(grid)
        if end-start-1!=count or ids[start+1:end]!=[151655]*count:
            raise ContractError('processed_interval_mismatch')
        mapping.append(dict(occurrence=i,image_id=key,asset_sha256=assets.records[key]['identity']['sha256'],
            grid_thw=grid,token_interval=[start+1,end],boundary_positions=[start,end],
            patch_interval=[patch_start,patch_start+patch_count],feature_interval=[feature_start,feature_start+count]))
        patch_start+=patch_count;feature_start+=count
    return dict(input_ids=ids,image_grid_thw=grids,image_mapping=mapping,visual_tokens=visual,
                boundary_tokens=2*len(order),input_tokens=len(ids))


def prepare_prompt(request,assets,backend,spec,budget):
    order=validate_request(request,assets)
    if budget not in spec['max_pixels']:raise ContractError('unregistered_pixel_budget')
    images=[assets.open(key) for key in order]
    plans=[qwen_geometry(im.height,im.width,spec['min_pixels'],budget) for im in images]
    raw=render(backend,request['messages'],True)
    arrays=encode(backend,raw,images,spec['min_pixels'],budget)
    metadata=inspect_encoding(arrays,order,plans,assets)
    total=metadata['input_tokens']+spec['generation']['max_new_tokens']
    if total>spec['context_limit']:raise ContractError('context_budget_exceeded',total=total)
    metadata.update(id=request['id'],raw_prompt=raw,image_order=order,max_pixels=budget,
        total_with_reserve=total,group=request['group'],split=request['split'],generation_target_included=False)
    return dict(arrays=dict(arrays),metadata=metadata)


def expanded_token_ids(backend,raw,grids):
    pieces=raw.split('<|image_pad|>');count=len(pieces)-1
    if count>len(grids):raise ContractError('image_count_mismatch')
    expanded=pieces[0]
    for i,piece in enumerate(pieces[1:]):
        expanded+='<|image_pad|>'*(math.prod(grids[i])//4)+piece
    return backend.processor.tokenizer(expanded,add_special_tokens=False)['input_ids']


def prepare_training(request,target,prompt,assets,backend,spec,budget):
    # Prompt preparation is an independent function that never receives the target object.
    answer=target.get('answer');text_ok(answer,'invalid_target')
    messages=request['messages']+[dict(role='assistant',content=answer)]
    raw=render(backend,messages,False)
    images=[assets.open(key) for key in prompt['metadata']['image_order']]
    arrays=encode(backend,raw,images,spec['min_pixels'],budget)
    ids=arrays['input_ids'][0].tolist();grids=arrays['image_grid_thw'].tolist()
    if expanded_token_ids(backend,raw,grids)!=ids:raise ContractError('token_expansion_mismatch')
    prefix=prompt['metadata']['input_ids']
    if not raw.startswith(prompt['metadata']['raw_prompt']) or ids[:len(prefix)]!=prefix:
        raise ContractError('token_prefix_changed')
    spans=[]
    for index,message in enumerate(messages):
        if message['role']!='assistant':continue
        before=expanded_token_ids(backend,render(backend,messages[:index],True),grids)
        through=expanded_token_ids(backend,render(backend,messages[:index+1],False),grids)
        if ids[:len(before)]!=before or ids[:len(through)]!=through or through[-2:]!=[151645,198]:
            raise ContractError('token_prefix_changed')
        start=len(before);end=len(through)-1
        if start>=end or backend.processor.tokenizer.decode(ids[start:end],skip_special_tokens=False)!=message['content']+'<|im_end|>':
            raise ContractError('assistant_span_mismatch')
        if any(x in (151643,151644,151652,151653,151655,151656) for x in ids[start:end]):
            raise ContractError('invalid_supervised_token')
        spans.append(dict(message_index=index,start=start,end_exclusive=end,text=message['content'],
                          includes_im_end=True,includes_trailing_newline=False))
    if len(ids)>spec['context_limit'] or spans[-1]['end_exclusive']-spans[-1]['start']>spec['generation']['max_new_tokens']:
        raise ContractError('context_budget_exceeded')
    labels={}
    for policy,selected in [('last_assistant',spans[-1:]),('all_assistants',spans)]:
        values=np.full((1,len(ids)),-100,dtype=np.int64)
        for span in selected:values[0,span['start']:span['end_exclusive']]=ids[span['start']:span['end_exclusive']]
        labels[policy]=values
    if not np.array_equal(arrays['image_grid_thw'],prompt['arrays']['image_grid_thw']) or not np.array_equal(arrays['pixel_values'],prompt['arrays']['pixel_values']):
        raise ContractError('training_image_changed')
    metadata=dict(id=request['id'],max_pixels=budget,raw_text=raw,input_ids=ids,assistant_spans=spans,
        prompt_prefix_length=len(prefix),supervised_counts={k:int((v[:,1:]!=-100).sum()) for k,v in labels.items()},
        image_order=prompt['metadata']['image_order'],group=request['group'],split=request['split'])
    return dict(arrays=dict(arrays),labels=labels,metadata=metadata)


def collate(items,backend,padding_side,policy=None):
    if padding_side not in ('left','right'):raise ContractError('invalid_padding_side')
    lengths=[x['arrays']['input_ids'].shape[1] for x in items];maximum=max(lengths);batch=len(items)
    ids=np.full((batch,maximum),151643,dtype=np.int64);mask=np.zeros_like(ids)
    labels=np.full_like(ids,-100) if policy else None
    boundaries=[];pixel_cursor=0;grid_cursor=0
    for row,(item,length) in enumerate(zip(items,lengths)):
        start=maximum-length if padding_side=='left' else 0
        ids[row,start:start+length]=item['arrays']['input_ids'][0];mask[row,start:start+length]=1
        if policy:labels[row,start:start+length]=item['labels'][policy][0]
        pc=item['arrays']['pixel_values'].shape[0];gc=item['arrays']['image_grid_thw'].shape[0]
        boundaries.append(dict(sample_id=item['metadata']['id'],row=row,valid_token_interval=[start,start+length],
            patch_interval=[pixel_cursor,pixel_cursor+pc],grid_interval=[grid_cursor,grid_cursor+gc]))
        pixel_cursor+=pc;grid_cursor+=gc
    pixels=np.concatenate([x['arrays']['pixel_values'] for x in items],axis=0)
    grids=np.concatenate([x['arrays']['image_grid_thw'] for x in items],axis=0)
    from transformers.models.qwen2_vl.modeling_qwen2_vl import Qwen2VLModel
    torch=backend.torch
    positions,deltas=Qwen2VLModel.get_rope_index(backend.carrier,torch.from_numpy(ids),
        image_grid_thw=torch.from_numpy(grids),attention_mask=torch.from_numpy(mask))
    arrays=dict(input_ids=ids,attention_mask=mask,pixel_values=pixels,image_grid_thw=grids,
                position_ids=positions.numpy(),rope_deltas=deltas.numpy())
    if policy:arrays['labels']=labels
    return dict(arrays=arrays,metadata=dict(padding_side=padding_side,policy=policy,samples=boundaries,
        shape=list(ids.shape),effective_targets=int((labels[:,1:]!=-100).sum()) if policy else None))
