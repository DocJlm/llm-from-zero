"""Original CPU geometry and input contracts; never reads reference answers."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image


class ContractError(ValueError):
    def __init__(self, code, **detail):
        self.code,self.detail=code,detail
        super().__init__(code)


def positive_integer(value):
    return type(value) is int and value>0


def dimensions(height,width):
    if not positive_integer(height) or not positive_integer(width):
        raise ContractError('invalid_dimension',height=height,width=width)


def pixel_budget(min_pixels,max_pixels):
    if not positive_integer(min_pixels) or not positive_integer(max_pixels) or not 784<=min_pixels<=max_pixels:
        raise ContractError('invalid_pixel_budget',min_pixels=min_pixels,max_pixels=max_pixels)


def qwen_geometry(height,width,min_pixels=784,max_pixels=50176):
    dimensions(height,width);pixel_budget(min_pixels,max_pixels)
    if max(height,width)>200*min(height,width):
        raise ContractError('aspect_ratio_exceeded',height=height,width=width)
    h=round(height/28)*28;w=round(width/28)*28
    if h*w>max_pixels:
        scale=math.sqrt(height*width/max_pixels)
        h=max(28,math.floor(height/scale/28)*28)
        w=max(28,math.floor(width/scale/28)*28)
    elif h*w<min_pixels:
        scale=math.sqrt(min_pixels/(height*width))
        h=math.ceil(height*scale/28)*28;w=math.ceil(width*scale/28)*28
    if not min_pixels<=h*w<=max_pixels:
        raise ContractError('resize_budget_exceeded',height=h,width=w,actual_pixels=h*w,
                            min_pixels=min_pixels,max_pixels=max_pixels)
    return dict(status='ok',height=h,width=w,grid_thw=[1,h//14,w//14],
                visual_tokens=h*w//784,boundary_tokens=2)


def internvl_geometry(width,height,max_tiles=12,thumbnail=True):
    dimensions(height,width)
    if not positive_integer(max_tiles) or max_tiles>40 or type(thumbnail) is not bool:
        raise ContractError('invalid_tile_budget')
    # Preserve the historical set + area-only order; record the actual order in every trace.
    candidates=sorted({(c,r) for n in range(1,max_tiles+1)
        for c in range(1,n+1) for r in range(1,n+1) if c*r<=max_tiles},key=lambda g:g[0]*g[1])
    selected=(1,1);best=math.inf;events=[]
    for c,r in candidates:
        distance=abs(width/height-c/r)
        replace=distance<best or (distance==best and width*height>448**2*c*r/2)
        events.append(dict(grid=[c,r],distance=distance,area_threshold=448**2*c*r/2,replace=replace))
        if replace:selected=(c,r);best=distance
    c,r=selected;local=c*r;total=local+int(thumbnail and local>1)
    boxes=[[x*448,y*448,(x+1)*448,(y+1)*448] for y in range(r) for x in range(c)]
    return dict(status='ok',grid=[c,r],canvas=[c*448,r*448],local_views=local,views=total,
                visual_tokens=total*256,local_boxes=boxes,thumbnail_index=local if total>local else None,
                candidate_order=[list(g) for g in candidates],selection_events=events)


def internvl_views(image,plan):
    canvas=image.resize(tuple(plan['canvas']),resample=Image.Resampling.BICUBIC)
    views=[canvas.crop(tuple(box)) for box in plan['local_boxes']]
    if plan['thumbnail_index'] is not None:
        views.append(image.resize((448,448),resample=Image.Resampling.BICUBIC))
    return views


def patch_rows(images):
    outputs=[]
    for image in images:
        arr=np.asarray(image,dtype=np.uint8)
        h,w,c=arr.shape
        if c!=3 or h%28 or w%28:raise ContractError('invalid_patch_grid')
        temporal=np.stack([arr,arr],axis=0).transpose(0,3,1,2)
        grouped=temporal.reshape(1,2,3,h//28,2,14,w//28,2,14)
        rows=grouped.transpose(0,3,6,4,7,2,1,5,8).reshape(-1,1176)
        outputs.append(rows)
    return np.concatenate(outputs,axis=0)


def merge_coordinates(height,width,channels,version):
    if height%2 or width%2 or version not in ('v1','v2'):raise ContractError('invalid_merge')
    y,x,c=np.indices((height,width,channels))
    source=100*y+10*x+c
    merged=source.reshape(height//2,2,width//2,2,channels).transpose(0,2,1,3,4).reshape(height//2,width//2,-1)
    return merged if version=='v2' else merged.transpose(1,0,2)


def positions(input_ids,attention_mask,grids):
    if len(input_ids)!=len(attention_mask) or any(type(x) is not int or x not in (0,1) for x in attention_mask):
        raise ContractError('invalid_attention_mask')
    valid=[i for i,on in enumerate(attention_mask) if on]
    ids=[input_ids[i] for i in valid]
    out=np.ones((3,len(input_ids)),dtype=np.int64)
    cursor=0;base=0;image_index=0
    while cursor<len(ids):
        if ids[cursor]!=151655:
            out[:,valid[cursor]]=base;base+=1;cursor+=1
            continue
        if cursor==0 or ids[cursor-1]!=151652 or image_index>=len(grids):
            raise ContractError('invalid_position_layout')
        t,h,w=grids[image_index]
        if t!=1 or h%2 or w%2 or h<2 or w<2:raise ContractError('invalid_position_grid')
        gh,gw=h//2,w//2;n=gh*gw
        if ids[cursor:cursor+n]!=[151655]*n or cursor+n>=len(ids) or ids[cursor+n]!=151653:
            raise ContractError('invalid_position_layout')
        for k in range(n):out[:,valid[cursor+k]]=[base,base+k//gw,base+k%gw]
        base+=max(gh,gw);cursor+=n;image_index+=1
    if image_index!=len(grids):raise ContractError('invalid_position_layout')
    delta=base-len(input_ids)
    return dict(status='ok',positions=out.tolist(),delta=delta,next_position=len(input_ids)+delta)


class Assets:
    def __init__(self,root):
        self.root=Path(root).resolve()
        records=json.loads((self.root/'assets.json').read_text(encoding='utf-8'))
        self.records={r['id']:r for r in records}
        if len(records)!=len(self.records):raise ContractError('duplicate_asset_id')

    def open(self,key):
        if key not in self.records:raise ContractError('unknown_image',image_id=key)
        record=self.records[key];path=(self.root/record['file']).resolve()
        if not path.is_relative_to(self.root/'assets'):raise ContractError('invalid_asset_path')
        if hashlib.sha256(path.read_bytes()).hexdigest()!=record['identity']['sha256']:
            raise ContractError('image_identity_changed',image_id=key)
        with Image.open(path) as source:image=source.convert('RGB')
        if image.size!=(record['width'],record['height']):raise ContractError('image_dimension_changed')
        return image


CONTRACT_KEYS={'images','slots','text','min_pixels','max_pixels','context_limit','generation_reserve','truncation'}
RESERVED=('<|placeholder|>','<|image_pad|>','<|video_pad|>','<|vision_start|>','<|vision_end|>',
          '<|vision_pad|>','<|im_start|>','<|im_end|>','<|endoftext|>')


def input_contract(spec,assets,backend):
    if set(spec)!=CONTRACT_KEYS:raise ContractError('unexpected_field',fields=sorted(set(spec)^CONTRACT_KEYS))
    if not isinstance(spec['text'],str) or not spec['text'].strip():raise ContractError('invalid_text')
    if any(token in spec['text'] for token in RESERVED):raise ContractError('reserved_marker')
    if spec['truncation'] is not False:raise ContractError('visual_truncation_forbidden')
    if not all(positive_integer(spec[k]) for k in ('context_limit','generation_reserve')):
        raise ContractError('invalid_context_budget')
    if spec['context_limit']>32768 or spec['generation_reserve']>=spec['context_limit']:
        raise ContractError('invalid_context_budget')
    pixel_budget(spec['min_pixels'],spec['max_pixels'])
    if not isinstance(spec['images'],list) or not isinstance(spec['slots'],list):
        raise ContractError('invalid_image_list')
    if len(spec['images'])!=len(spec['slots']) or not spec['images']:
        raise ContractError('image_count_mismatch')
    if any(not isinstance(x,str) for x in spec['images']+spec['slots']):raise ContractError('invalid_image_list')
    if spec['images']!=spec['slots']:raise ContractError('image_order_mismatch')
    images=[assets.open(key) for key in spec['images']]
    plans=[qwen_geometry(im.height,im.width,spec['min_pixels'],spec['max_pixels']) for im in images]
    if backend is None:raise RuntimeError('A fixed local processor is required for actual tokenization.')
    prompt,processed=backend.process(images,spec['text'],spec['min_pixels'],spec['max_pixels'])
    ids=processed['input_ids'][0].tolist();grids=processed['image_grid_thw'].tolist()
    expected_grids=[p['grid_thw'] for p in plans]
    if grids!=expected_grids:raise ContractError('processed_grid_mismatch')
    expected_visual=sum(p['visual_tokens'] for p in plans)
    starts=[i for i,t in enumerate(ids) if t==151652];ends=[i for i,t in enumerate(ids) if t==151653]
    if len(starts)!=len(images) or len(ends)!=len(images) or ids.count(151655)!=expected_visual:
        raise ContractError('processed_marker_mismatch')
    pixel_rows=processed['pixel_values'].shape[0]
    if pixel_rows!=sum(t*h*w for t,h,w in grids):raise ContractError('processed_patch_count_mismatch')
    mapping=[];patch_cursor=0;visual_cursor=0
    for occurrence,(key,start,end,plan,grid) in enumerate(zip(spec['images'],starts,ends,plans,grids)):
        n=plan['visual_tokens'];patch_count=math.prod(grid)
        if end-start-1!=n or ids[start+1:end]!=[151655]*n:raise ContractError('processed_interval_mismatch')
        mapping.append(dict(occurrence=occurrence,image_id=key,asset_sha256=assets.records[key]['identity']['sha256'],
            token_interval=[start+1,end],boundary_positions=[start,end],grid_thw=grid,
            patch_interval=[patch_cursor,patch_cursor+patch_count],feature_interval=[visual_cursor,visual_cursor+n]))
        patch_cursor+=patch_count;visual_cursor+=n
    total=len(ids)+spec['generation_reserve']
    if total>spec['context_limit']:
        raise ContractError('context_budget_exceeded',input_tokens=len(ids),reserve=spec['generation_reserve'],
                            total=total,limit=spec['context_limit'])
    return dict(status='ok',input_tokens=len(ids),visual_tokens=expected_visual,boundary_tokens=2*len(images),
        total_with_reserve=total,image_ids=list(spec['images']),prompt=prompt,input_ids=ids,
        image_grid_thw=grids,mapping=mapping,patch_rows=pixel_rows)


def execute(case,assets,backend=None):
    kind=case['kind'];p=case['input'];array=None
    try:
        if kind=='qwen_geometry':result=qwen_geometry(**p)
        elif kind=='internvl_geometry':result=internvl_geometry(**p)
        elif kind=='input_contract':result=input_contract(p,assets,backend)
        elif kind=='positions':result=positions(**p)
        elif kind=='patches':
            array=patch_rows([assets.open(key) for key in p['images']])
            result=dict(status='ok',shape=list(array.shape))
        elif kind=='merge':
            array=merge_coordinates(**p);result=dict(status='ok',shape=list(array.shape))
        elif kind=='detail_collision':
            a,b=[assets.open(key) for key in p['images']]
            da,db=[im.resize((4,4),Image.Resampling.BOX) for im in (a,b)]
            ua,ub=[im.resize((8,8),Image.Resampling.NEAREST) for im in (da,db)]
            result=dict(status='ok',originals_equal=a.tobytes()==b.tobytes(),
                downsampled_equal=da.tobytes()==db.tobytes(),upsampled_equal=ua.tobytes()==ub.tobytes(),
                output_rgb=list(da.getpixel((0,0))))
        else:raise ValueError('Unknown case kind: '+kind)
    except ContractError as error:result=dict(status='rejected',code=error.code,detail=error.detail)
    return result,array
