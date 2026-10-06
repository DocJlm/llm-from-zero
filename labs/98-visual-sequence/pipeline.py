"""Original NumPy visual sequence experiment; no oracle access or case-ID branches."""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import traceback

import numpy as np

FREEZE_SHA='080d22c3ecda51037da62a646a8adecc7fbe95330e3d1c5d152312d8cf91b806'
RUNTIME_JSON={'config.json','weights.json','positions.json','cases.json','sources.json'}


def sha(raw):return hashlib.sha256(raw).hexdigest()


class FixtureError(ValueError):pass


class Rejected(ValueError):
    def __init__(self,code,detail=''):
        super().__init__(detail or code);self.code=code


def require(condition,code,detail=''):
    if not condition:raise Rejected(code,detail)


class Inputs:
    def __init__(self,directory):
        self.directory=Path(directory).resolve()
        raw=(self.directory/'input-freeze.json').read_bytes()
        if sha(raw)!=FREEZE_SHA:raise FixtureError('freeze_changed')
        self.freeze=json.loads(raw);self.files={r['path']:r for r in self.freeze['files']}
        self.config=self.json('config.json');self.weights=self.json('weights.json');self.positions=self.json('positions.json')
        self.cases=self.json('cases.json');self.sources={s['id']:s for s in self.json('sources.json')}
        for source in self.sources.values():
            if {k:source[k] for k in ['path','bytes','sha256']}!=self.files.get(source['path']):raise FixtureError('source_not_frozen')

    def bytes(self,name):
        info=self.files.get(name);path=(self.directory/name).resolve()
        if info is None or not path.is_relative_to(self.directory):raise FixtureError('unknown_frozen_file')
        raw=path.read_bytes()
        if len(raw)!=info['bytes'] or sha(raw)!=info['sha256']:raise FixtureError('input_changed:'+name)
        return raw

    def json(self,name):
        if name not in RUNTIME_JSON:raise FixtureError('runtime_json_not_allowed:'+name)
        return json.loads(self.bytes(name))

    def source(self,name):
        if name not in self.sources:raise FixtureError('unknown_source')
        return json.loads(self.bytes(self.sources[name]['path']))


def serial(value):
    if isinstance(value,np.ndarray):return value.tolist()
    if isinstance(value,np.generic):return value.item()
    if isinstance(value,dict):return {k:serial(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [serial(v) for v in value]
    return value


def keys(value,expected,code):
    require(type(value) is dict and set(value)==set(expected),code,'object_fields')


def number(value,limit):
    return type(value) in (int,float) and math.isfinite(value) and abs(value)<=limit


def values_valid(value,limit):
    if type(value) is list:return all(values_valid(v,limit) for v in value)
    return number(value,limit)


def array(value,config,code,shape=None):
    require(type(value) is list and values_valid(value,config['max_abs_value']),code,'finite_numeric_array')
    try:result=np.asarray(value,dtype=np.dtype(config['dtype']))
    except (ValueError,TypeError) as exc:raise Rejected(code,'ragged_array') from exc
    if shape is not None:require(result.shape==tuple(shape),code,'shape')
    return result


def dimensions(value,limit,code):
    require(type(value) is list and len(value)==2 and all(type(x) is int and 1<=x<=limit for x in value),code,'two_positive_integer_dimensions')
    return tuple(value)


def position_bank(bank,config):
    keys(bank,['grid','cls'],'invalid_position_channels')
    grid=array(bank['grid'],config,'invalid_position_channels')
    require(grid.ndim==3 and grid.shape[-1]==config['hidden'],'invalid_position_channels')
    require(all(1<=n<=config['max_side'] for n in grid.shape[:2]),'invalid_position_grid')
    cls=array(bank['cls'],config,'invalid_position_channels',[config['hidden']])
    return grid,cls


def interpolate_positions(grid,target):
    h,w=target;old_h,old_w,_=grid.shape
    yy=np.linspace(0,old_h-1,h) if h>1 else np.array([(old_h-1)/2])
    xx=np.linspace(0,old_w-1,w) if w>1 else np.array([(old_w-1)/2])
    y0=np.floor(yy).astype(int);x0=np.floor(xx).astype(int)
    y1=np.minimum(y0+1,old_h-1);x1=np.minimum(x0+1,old_w-1)
    dy=(yy-y0)[:,None,None];dx=(xx-x0)[None,:,None]
    return ((1-dy)*((1-dx)*grid[y0[:,None],x0[None,:]]+dx*grid[y0[:,None],x1[None,:]])+
            dy*((1-dx)*grid[y1[:,None],x0[None,:]]+dx*grid[y1[:,None],x1[None,:]]))


def projected(x,params,config,out_dim,code='invalid_weights'):
    keys(params,['weight','bias'],code)
    weight=array(params['weight'],config,code,[x.shape[-1],out_dim]);bias=array(params['bias'],config,code,[out_dim])
    return x@weight+bias


def norm(x,params,config):
    keys(params,['scale','bias'],'invalid_weights');d=x.shape[-1]
    scale=array(params['scale'],config,'invalid_weights',[d]);bias=array(params['bias'],config,'invalid_weights',[d])
    centered=x-np.mean(x,axis=-1,keepdims=True)
    return centered/np.sqrt(np.mean(centered*centered,axis=-1,keepdims=True)+config['epsilon'])*scale+bias


def attention(q,k,v,key_valid,causal):
    """Inputs [B,h,L,d]; returns finite raw scores, mask, probabilities and values."""
    b,heads,n,dim=q.shape;m=k.shape[-2]
    scores=q@np.swapaxes(k,-1,-2)/math.sqrt(dim)
    require(bool(np.isfinite(scores).all()),'nonfinite_output','attention_scores')
    allowed=np.broadcast_to(key_valid[:,None,None,:],(b,heads,n,m)).copy()
    if causal:allowed&=(np.arange(m)[None,:]<=np.arange(n)[:,None])[None,None,:,:]
    require(bool(allowed.any(axis=-1).all()),'empty_attention_row')
    masked=np.where(allowed,scores,-np.inf)
    probabilities=np.exp(masked-np.max(masked,axis=-1,keepdims=True))
    probabilities/=probabilities.sum(axis=-1,keepdims=True)
    return dict(scores=scores,allowed=allowed,probabilities=probabilities,values=probabilities@v)


def prepare_images(source,p,config,progress):
    progress('input_layout')
    keys(source,['layout','images'],'invalid_image_shape')
    require(source['layout'] in ['HWC','CHW'],'invalid_layout')
    require(type(source['images']) is list and 1<=len(source['images'])<=config['max_images'],'invalid_image_shape')
    progress('geometry_parameters');ph,pw=dimensions(p['patch'],config['max_side'],'invalid_patch')
    require(p['boundary'] in ['reject','valid','pad','canvas'],'invalid_boundary')
    require(p['storage'] in ['contiguous','strided'],'invalid_storage')
    progress('numeric_parameters');require(number(p['divide_by'],config['max_abs_value']) and p['divide_by']>0,'invalid_scale')
    require(number(p['pad_value'],config['max_abs_value']),'invalid_image_value','pad_value')
    if p['boundary']=='canvas':canvas_size=dimensions(p['canvas'],config['max_side'],'invalid_canvas')
    else:require(p['canvas'] is None,'invalid_canvas','unexpected_canvas');canvas_size=None
    pictures=[];masks=[];metadata=[];owners=[]
    for raw in source['images']:
        progress('input_values')
        require(type(raw) is list and values_valid(raw,config['max_abs_value']),'invalid_image_value')
        progress('input_shape')
        try:x=np.asarray(raw,dtype=config['dtype'])
        except (ValueError,TypeError) as exc:raise Rejected('invalid_image_shape','ragged_array') from exc
        require(x.ndim==3 and min(x.shape)>0,'invalid_image_shape')
        if source['layout']=='CHW':x=np.transpose(x,(1,2,0))
        h,w,c=x.shape;require(c==config['channels'],'invalid_channels')
        require(max(h,w)<=config['max_side'],'invalid_image_shape','side_limit')
        progress('input_storage')
        if p['storage']=='strided':
            owner=np.zeros((h,w*2,c),dtype=config['dtype']);view=owner[:,::2,:];view[:]=x;x=view;owners.append(owner)
        else:x=np.ascontiguousarray(x)
        progress('boundary')
        if p['boundary']=='reject':
            require(h%ph==0 and w%pw==0,'nondivisible');oh,ow=h,w
        elif p['boundary']=='valid':oh,ow=h//ph*ph,w//pw*pw
        elif p['boundary']=='pad':oh,ow=(h+ph-1)//ph*ph,(w+pw-1)//pw*pw
        else:
            oh,ow=canvas_size;require(oh>=h and ow>=w,'invalid_canvas','source_outside_canvas')
        require(1<=oh<=config['max_side'] and 1<=ow<=config['max_side'] and oh%ph==0 and ow%pw==0,'invalid_canvas')
        progress('canvas');kept_h,kept_w=min(h,oh),min(w,ow)
        canvas=np.full((oh,ow,c),p['pad_value'],dtype=config['dtype']);canvas[:kept_h,:kept_w]=x[:kept_h,:kept_w]
        canvas=canvas/p['divide_by']
        bitmap=np.zeros((oh,ow),dtype=bool);bitmap[:kept_h,:kept_w]=True
        discarded=[]
        if ow<w:discarded.append([ow,0,w,min(h,oh)])
        if oh<h:discarded.append([0,oh,w,h])
        mapping=[[[y,z] if y<h and z<w else None for z in range(ow)] for y in range(oh)]
        metadata.append(dict(source_size=[h,w],canvas_size=[oh,ow],grid_size=[oh//ph,ow//pw],covered_size=[kept_h,kept_w],
                             input_axes=source['layout'],logical_hwc_shape=[h,w,c],input_strides=list(x.strides),input_c_contiguous=bool(x.flags.c_contiguous),
                             canvas_hwc_shape=[oh,ow,c],pixel_valid=bitmap,canvas_pixels=canvas,canvas_to_source_yx=mapping,
                             discarded_source_boxes_xyxy=discarded,valid_input_pixels_retained=int(bitmap.sum()),padding_pixels=int(oh*ow-bitmap.sum()),
                             structured_patch_shape=[oh//ph,ow//pw,ph,pw,c],patch_matrix_shape=[(oh//ph)*(ow//pw),ph*pw*c]))
        pictures.append(canvas);masks.append(bitmap)
    require(len({x.shape for x in pictures})==1,'invalid_batch_shape')
    return np.stack(pictures),np.stack(masks),metadata


def encode(sequence,key_valid,params,settings,config,progress):
    progress('encoder_parameters')
    b,n,d=sequence.shape;heads=settings['heads']
    require(type(heads) is int and heads>0 and d%heads==0,'invalid_heads')
    require(type(params['layers']) is list and len(params['layers'])==config['depth'],'invalid_weights','depth')
    dim=d//heads;x=sequence;records=[[] for _ in range(b)]
    for layer_index,layer in enumerate(params['layers']):
        progress(f'encoder_layer_{layer_index}_norm1')
        keys(layer,['norm1','norm2','q','k','v','out','mlp1','mlp2'],'invalid_weights')
        normalized=norm(x,layer['norm1'],config)
        progress(f'encoder_layer_{layer_index}_qkv');qkv={name:projected(normalized,layer[name],config,d) for name in ['q','k','v']}
        shaped={name:a.reshape(b,n,heads,dim).transpose(0,2,1,3) for name,a in qkv.items()}
        progress(f'encoder_layer_{layer_index}_attention');a=attention(shaped['q'],shaped['k'],shaped['v'],key_valid,settings['causal'])
        merged=a['values'].transpose(0,2,1,3).reshape(b,n,d)
        progress(f'encoder_layer_{layer_index}_attention_output');out=projected(merged,layer['out'],config,d);residual1=x+out
        progress(f'encoder_layer_{layer_index}_mlp');normalized2=norm(residual1,layer['norm2'],config)
        hidden=projected(normalized2,layer['mlp1'],config,config['mlp'])
        erf=np.fromiter((math.erf(v/math.sqrt(2)) for v in hidden.ravel()),dtype=np.float64,count=hidden.size).reshape(hidden.shape)
        gelu=0.5*hidden*(1+erf);mlp=projected(gelu,layer['mlp2'],config,d);x=residual1+mlp
        require(bool(np.isfinite(x).all()),'nonfinite_output','encoder_residual')
        for i in range(b):
            hrecords=[dict(q=shaped['q'][i,j],k=shaped['k'][i,j],v=shaped['v'][i,j],
                           scores=a['scores'][i,j],allowed=a['allowed'][i,j],probabilities=a['probabilities'][i,j],values=a['values'][i,j]) for j in range(heads)]
            records[i].append(dict(norm1=normalized[i],q=qkv['q'][i],k=qkv['k'][i],v=qkv['v'][i],heads=hrecords,
                                   merged=merged[i],attention_projected=out[i],residual1=residual1[i],norm2=normalized2[i],
                                   mlp_hidden=hidden[i],gelu=gelu[i],mlp_output=mlp[i],residual2=x[i]))
    progress('final_normalization');return records,norm(x,params['final_norm'],config)


def vision(case,source,weights,positions,config,progress):
    progress('route_parameters')
    p=case['params'];d=config['hidden']
    keys(p,['patch','projection','boundary','canvas','pad_value','divide_by','storage','stop_after','sequence','encoder'],'invalid_case')
    require(p['stop_after'] in ['projection','sequence','encoder'],'invalid_case','stop_after')
    canvas,bitmap,images=prepare_images(source,p,config,progress);b,h,w,c=canvas.shape;ph,pw=p['patch'];gh,gw=h//ph,w//pw;n=gh*gw
    progress('patches')
    require(n<=config['max_sequence'],'sequence_limit')
    patches=canvas.reshape(b,gh,ph,gw,pw,c).transpose(0,1,3,2,4,5).reshape(b,n,ph*pw*c)
    coverage=bitmap.reshape(b,gh,ph,gw,pw).transpose(0,1,3,2,4).sum(axis=(3,4)).reshape(b,n)/(ph*pw)
    valid=coverage>0
    progress('projection');require(p['projection'] in weights['projections'],'invalid_projection')
    projection=weights['projections'][p['projection']]
    values=projected(patches,projection,config,d,'invalid_projection')
    kernel=array(projection['weight'],config,'invalid_projection',[ph*pw*c,d]).reshape(ph,pw,c,d)
    conv=np.broadcast_to(np.asarray(projection['bias'],dtype=config['dtype']),[b,gh,gw,d]).copy()
    for dy in range(ph):
        for dx in range(pw):conv+=np.einsum('byxc,cd->byxd',canvas[:,dy:gh*ph:ph,dx:gw*pw:pw,:],kernel[dy,dx])
    conv=conv.reshape(b,n,d)
    boxes=[[gx*pw,gy*ph,(gx+1)*pw,(gy+1)*ph] for gy in range(gh) for gx in range(gw)]
    for i,image in enumerate(images):
        image.update(patch_boxes=boxes,coverage=coverage[i],patch_valid=valid[i],patches=patches[i],projection=values[i],convolution_projection=conv[i],projection_dtype=values.dtype.str)
    shapes=dict(input_canvas=[b,h,w,c],patches=[b,n,ph*pw*c],projection=[b,n,d])
    if p['stop_after']=='projection':return dict(images=images,batch_shapes=shapes)
    progress('sequence_parameters');seq=p['sequence'];keys(seq,['cls','position','position_bank','permutation','permute'],'invalid_sequence')
    require(type(seq['cls']) is bool and seq['position'] in ['none','exact','resize'] and seq['permute'] in ['content','all'],'invalid_sequence')
    require(n+int(seq['cls'])<=config['max_sequence'],'sequence_limit')
    progress('positions')
    if seq['position']=='none':pos=np.zeros((n,d),dtype=config['dtype']);cls_pos=np.zeros((d,),dtype=config['dtype'])
    else:
        require(seq['position_bank'] in positions,'invalid_position_grid')
        grid,cls_pos=position_bank(positions[seq['position_bank']],config)
        if seq['position']=='exact':require(grid.shape[:2]==(gh,gw),'position_grid_mismatch');pos=grid.reshape(n,d)
        else:pos=interpolate_positions(grid,(gh,gw)).reshape(n,d)
    progress('permutation');permutation=list(range(n)) if seq['permutation'] is None else seq['permutation']
    require(type(permutation) is list and len(permutation)==n and all(type(i) is int for i in permutation) and sorted(permutation)==list(range(n)),'invalid_permutation')
    content=values[:,permutation,:];valid=valid[:,permutation]
    if seq['permute']=='all':pos=pos[permutation,:]
    indices=list(permutation)
    progress('sequence_assembly')
    if seq['cls']:
        cls=array(weights['encoder']['cls'],config,'invalid_weights',[d])
        content=np.concatenate([np.broadcast_to(cls,[b,1,d]),content],axis=1)
        pos=np.concatenate([cls_pos[None,:],pos],axis=0);valid=np.concatenate([np.ones((b,1),dtype=bool),valid],axis=1);indices=[None]+indices
    sequence=content+pos[None,:,:];shapes['sequence']=list(sequence.shape)
    for i,image in enumerate(images):image.update(content=content[i],positions=pos,sequence=sequence[i],sequence_valid=valid[i],sequence_patch_indices=indices,sequence_dtype=sequence.dtype.str)
    if p['stop_after']=='sequence':return dict(images=images,batch_shapes=shapes)
    progress('encoder_parameters');enc=p['encoder'];keys(enc,['heads','mask','causal','pool'],'invalid_encoder')
    require(enc['mask'] in ['valid','all'] and type(enc['causal']) is bool,'invalid_encoder')
    require(enc['pool'] in ['cls','valid_mean','all_mean'] and (enc['pool']!='cls' or seq['cls']),'invalid_pool')
    keys_valid=valid if enc['mask']=='valid' else np.ones_like(valid)
    records,final=encode(sequence,keys_valid,weights['encoder'],enc,config,progress)
    progress('pooling')
    if enc['pool']=='cls':pooled=final[:,0,:]
    else:
        start=int(seq['cls']);chosen=valid[:,start:] if enc['pool']=='valid_mean' else np.ones_like(valid[:,start:])
        require(bool(chosen.any(axis=1).all()),'invalid_pool')
        pooled=(final[:,start:,:]*chosen[:,:,None]).sum(axis=1)/chosen.sum(axis=1)[:,None]
    progress('classification_head');logits=projected(pooled,weights['encoder']['classifier'],config,config['classes'])
    require(bool(np.isfinite(logits).all()),'nonfinite_output','logits')
    shapes.update(encoded=list(final.shape),attention=[b,enc['heads'],sequence.shape[1],sequence.shape[1]],pooled=list(pooled.shape),logits=list(logits.shape))
    for i,image in enumerate(images):image.update(encoder=records[i],encoded=final[i],pooled=pooled[i],logits=logits[i],attention_key_valid=keys_valid[i],encoded_dtype=final.dtype.str,logits_dtype=logits.dtype.str)
    return dict(images=images,batch_shapes=shapes)


def process(case,source,weights,positions,config):
    """Pure supplied-data entry; no filesystem reads and no expected values."""
    trace=dict(case_id=case.get('case_id'),kind=case.get('kind'),status='running',error_code=None,stage='dispatch',stages_reached=['dispatch'])
    def progress(stage):
        trace['stage']=stage
        if trace['stages_reached'][-1]!=stage:trace['stages_reached'].append(stage)
    try:
        require(case['kind'] in ['vision','attention','position'],'invalid_case')
        if case['kind']=='vision':result=vision(case,source,weights,positions,config,progress)
        elif case['kind']=='position':
            progress('position_parameters')
            p=case['params'];keys(p,['bank','target'],'invalid_position_grid')
            target=dimensions(p['target'],config['max_side'],'invalid_position_grid')
            require(p['bank'] in positions,'invalid_position_grid');progress('position_bank');grid,cls=position_bank(positions[p['bank']],config)
            progress('position_interpolation')
            result=dict(grid_size=list(target),grid=interpolate_positions(grid,target),cls=cls,dtype=grid.dtype.str)
        else:
            progress('attention_parameters')
            keys(source,['q','k','v'],'invalid_attention_shape');p=case['params'];keys(p,['key_valid','causal'],'invalid_attention_shape')
            q=array(source['q'],config,'invalid_attention_shape');k=array(source['k'],config,'invalid_attention_shape');v=array(source['v'],config,'invalid_attention_shape')
            require(q.ndim==k.ndim==v.ndim==2 and min(*q.shape,*k.shape,*v.shape)>0,'invalid_attention_shape')
            require(q.shape[-1]==k.shape[-1] and k.shape[0]==v.shape[0] and max(q.shape[0],k.shape[0])<=config['max_sequence'],'invalid_attention_shape')
            require(type(p['key_valid']) is list and len(p['key_valid'])==k.shape[0] and all(type(x) is bool for x in p['key_valid']) and type(p['causal']) is bool,'invalid_attention_shape')
            progress('attention');data=attention(q[None,None],k[None,None],v[None,None],np.array(p['key_valid'],dtype=bool)[None],p['causal'])
            result={name:a[0,0] for name,a in data.items()};result['dtype']=data['values'].dtype.str
        progress('complete');trace.update(status='completed',**serial(result));return trace
    except Rejected as exc:
        trace.update(status='rejected',error_code=exc.code,error_detail=str(exc));return trace
    except Exception as exc:
        trace.update(status='error',error_code='unexpected_exception',exception_type=type(exc).__name__,error_detail=str(exc),traceback=traceback.format_exc());return trace
