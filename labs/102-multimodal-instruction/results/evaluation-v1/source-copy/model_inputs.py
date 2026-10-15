"""Actual pinned processor encoding, assistant masks and explicit correction mapping."""
import copy
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import unicodedata

import numpy as np

from audit import AuditError, AssetStore, PixelCache, canonical, digest, message_occurrences

LAB=Path(__file__).resolve().parent
ROOT=LAB.parents[1]
POLICIES=('last_assistant','all_assistant')


def require(ok,code,where,**detail):
    if not ok:raise AuditError(code,where,**detail)


def array_identity(array):
    array=np.ascontiguousarray(array)
    return dict(shape=list(array.shape),dtype=str(array.dtype),sha256=hashlib.sha256(array.tobytes()).hexdigest())


def nfc_origins(text):
    """Conservative source attribution for a changed NFC suffix, checked at every prefix."""
    previous='';origins=[]
    for index in range(len(text)):
        current=unicodedata.normalize('NFC',text[:index+1])
        common=0
        while common<min(len(previous),len(current)) and previous[common]==current[common]:common+=1
        inherited={index}
        for group in origins[common:]:inherited.update(group)
        origins=origins[:common]+[sorted(inherited) for _ in current[common:]]
        previous=current
    require(previous==unicodedata.normalize('NFC',text),'E_SPAN_TOKEN_MAPPING','NFC result')
    covered={i for group in origins for i in group}
    require(covered==set(range(len(text))),'E_SPAN_TOKEN_MAPPING','NFC source coverage')
    return previous,origins


def replay_edits(rejected,chosen,edits):
    require(rejected!=chosen,'E_PREF_IDENTICAL','answers')
    last_r=last_w=0
    for edit in edits:
        r,w=edit['rejected_span'],edit['chosen_span']
        require(isinstance(r,list) and isinstance(w,list) and len(r)==len(w)==2 and all(type(x) is int for x in r+w),
                'E_EDIT_REPLAY','span shape')
        a,b=r;c,d=w
        require(last_r<=a<=b<=len(rejected) and last_w<=c<=d<=len(chosen) and (a<b or c<d),
                'E_EDIT_REPLAY','span bounds')
        require(rejected[a:b]==edit['before'] and chosen[c:d]==edit['after'],'E_EDIT_REPLAY','span content')
        require(rejected[last_r:a]==chosen[last_w:c],'E_EDIT_REPLAY','unchanged text between edits')
        last_r,last_w=b,d
    require(rejected[last_r:]==chosen[last_w:],'E_EDIT_REPLAY','unchanged suffix')
    replay=rejected
    for edit in reversed(edits):
        a,b=edit['rejected_span'];replay=replay[:a]+edit['after']+replay[b:]
    require(replay==chosen,'E_EDIT_REPLAY','complete replay')


class Encoder:
    def __init__(self,bundle,data_dir,spec):
        self.spec=spec;self.bundle=bundle
        source=ROOT/spec['backend_source']['path'];raw=source.read_bytes()
        require(len(raw)==spec['backend_source']['bytes'] and hashlib.sha256(raw).hexdigest()==spec['backend_source']['sha256'],
                'E_BACKEND_IDENTITY','Lab101 backend')
        module_spec=importlib.util.spec_from_file_location('lab102_pinned_backend',source)
        module=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(module)
        self.backend=module.Backend(ROOT,with_internvl=False)
        self.processor=self.backend.processor;self.tokenizer=self.processor.tokenizer
        require(self.backend.metadata['packages']['transformers']==spec['transformers'] and
                self.backend.metadata['packages']['tokenizers']==spec['tokenizers'],'E_BACKEND_IDENTITY','package versions')
        import transformers
        fast=Path(transformers.__file__).parent/'tokenization_utils_fast.py'
        require(hashlib.sha256(fast.read_bytes()).hexdigest()==spec['fast_wrapper_sha256'],'E_BACKEND_IDENTITY','fast tokenizer wrapper')
        self.store=AssetStore({a['id']:a for a in bundle['assets']},bundle['annotations'],data_dir,PixelCache())
        self.image_cache={}
        self.metadata=dict(**self.backend.metadata,unicode_database=unicodedata.unidata_version,
                           normalization='NFC',backend_source=spec['backend_source'],fast_wrapper_sha256=spec['fast_wrapper_sha256'])
        require('{% generation' not in self.processor.chat_template,'E_BACKEND_IDENTITY','template supervision strategy')

    @staticmethod
    def template_messages(messages):
        output=[]
        for message in messages:
            if message['role']=='user':
                content=[dict(type='image') if item['type']=='image' else dict(type='text',text=item['text']) for item in message['content']]
            else:content=message['content']
            output.append(dict(role=message['role'],content=content))
        return output

    def render(self,messages,generation=False):
        return self.processor.apply_chat_template(self.template_messages(messages),tokenize=False,
                                                  add_generation_prompt=generation,add_vision_id=True)

    def expand(self,text,grids,allow_prefix=False):
        pieces=text.split('<|image_pad|>');count=len(pieces)-1
        require(count<=len(grids) if allow_prefix else count==len(grids),'E_VISUAL_ASSOCIATION','text image slots')
        output=pieces[0]
        for grid,piece in zip(grids,pieces[1:]):
            require(len(grid)==3 and int(grid[0])==1 and int(grid[1])%2==0 and int(grid[2])%2==0,
                    'E_VISUAL_ASSOCIATION','static-image grid')
            output+='<|image_pad|>'*(math.prod(int(v) for v in grid)//4)+piece
        return output

    def process(self,texts,orders,padding_side):
        require(padding_side in ['left','right'],'E_PADDING_POLICY','padding side')
        self.tokenizer.padding_side=padding_side
        images=[self.store.images[key].copy() for order in orders for key in order]
        output=self.processor(text=texts,images=images or None,return_tensors='np',
            images_kwargs=dict(min_pixels=self.spec['min_pixels'],max_pixels=self.spec['max_pixels']),
            text_kwargs=dict(padding=True,truncation=False,return_offsets_mapping=True,return_mm_token_type_ids=True))
        arrays={key:np.asarray(value) for key,value in output.items()}
        # Uniform zero-length containers describe the absence of images, not dummy visual input.
        arrays.setdefault('image_grid_thw',np.empty((0,3),dtype=np.int64))
        arrays.setdefault('pixel_values',np.empty((0,1176),dtype=np.float32))
        from transformers.models.qwen2_vl.modeling_qwen2_vl import Qwen2VLModel
        t=self.backend.torch
        positions,deltas=Qwen2VLModel.get_rope_index(self.backend.carrier,t.from_numpy(arrays['input_ids']),
            image_grid_thw=t.from_numpy(arrays['image_grid_thw']) if images else None,
            attention_mask=t.from_numpy(arrays['attention_mask']))
        arrays['position_ids']=positions.numpy();arrays['rope_deltas']=deltas.numpy()
        return arrays

    def image_reference(self,key):
        if key not in self.image_cache:
            output=self.processor.image_processor(images=[self.store.images[key].copy()],return_tensors='np',
                min_pixels=self.spec['min_pixels'],max_pixels=self.spec['max_pixels'])
            self.image_cache[key]={k:np.asarray(v) for k,v in output.items()}
        return self.image_cache[key]

    def image_trace(self,arrays,order):
        ids=arrays['input_ids'][0].tolist();grids=arrays['image_grid_thw']
        starts=[i for i,v in enumerate(ids) if v==151652];ends=[i for i,v in enumerate(ids) if v==151653]
        require(len(starts)==len(ends)==len(order)==len(grids),'E_VISUAL_ASSOCIATION','image count')
        rows=[];cursor=0
        for i,(key,start,end,grid) in enumerate(zip(order,starts,ends,grids)):
            count=math.prod(int(v) for v in grid);visual=count//4
            require(end-start-1==visual and ids[start+1:end]==[151655]*visual,'E_VISUAL_ASSOCIATION',key)
            reference=self.image_reference(key)
            require(np.array_equal(grid,reference['image_grid_thw'][0]) and
                    np.array_equal(arrays['pixel_values'][cursor:cursor+count],reference['pixel_values']),
                    'E_VISUAL_ASSOCIATION',key,occurrence=i)
            im=self.store.images[key]
            reference_name='full_page' if im.size==(800,1300) else 'crop' if im.size==(240,320) else None
            require(reference_name is not None,'E_VISUAL_ASSOCIATION',key,shape=list(im.size))
            require(grid.tolist()==self.spec['expected_arithmetic'][reference_name]['grid_thw'],'E_VISUAL_ASSOCIATION',key,
                    kind='independent_geometry',actual_grid=grid.tolist(),expected_grid=self.spec['expected_arithmetic'][reference_name]['grid_thw'])
            rows.append(dict(occurrence=i,asset_id=key,asset_identity=self.store.rows[key]['identity'],
                grid_thw=grid.tolist(),patch_interval=[cursor,cursor+count],token_interval=[start+1,end],
                boundary_positions=[start,end],processed_pixels=array_identity(arrays['pixel_values'][cursor:cursor+count])))
            cursor+=count
        require(arrays['pixel_values'].shape==(cursor,1176),'E_VISUAL_ASSOCIATION','patch array shape')
        require(ids.count(151655)==sum(math.prod(r['grid_thw'])//4 for r in rows),'E_VISUAL_ASSOCIATION','visual marker total')
        return rows

    def assistant_spans(self,messages,arrays,raw):
        ids=arrays['input_ids'][0].tolist();grids=arrays['image_grid_thw'].tolist()
        expanded=self.expand(raw,grids)
        normalized=unicodedata.normalize('NFC',expanded)
        normal_tokens=self.tokenizer(normalized,add_special_tokens=False,return_offsets_mapping=True)
        require(normal_tokens['input_ids']==ids,'E_SPAN_TOKEN_MAPPING','normalized full IDs')
        require(self.tokenizer.backend_tokenizer.normalizer.normalize_str(expanded)==normalized,
                'E_SPAN_TOKEN_MAPPING','normalizer agreement')
        offsets=normal_tokens['offset_mapping'];spans=[]
        for index,message in enumerate(messages):
            if message['role']!='assistant':continue
            prefix=self.expand(self.render(messages[:index],True),grids,True)
            through=self.expand(self.render(messages[:index+1]),grids,True)
            p=self.tokenizer(prefix,add_special_tokens=False)['input_ids']
            q=self.tokenizer(through,add_special_tokens=False)['input_ids']
            require(ids[:len(p)]==p and ids[:len(q)]==q and q[-2:]==[151645,198],
                    'E_ASSISTANT_SPAN',str(index),kind='complete_prefix_match')
            start,end=len(p),len(q)-1
            answer=message['content'];nfc,origins=nfc_origins(answer)
            require(start<end and self.tokenizer.decode(ids[start:end],skip_special_tokens=False)==nfc+'<|im_end|>',
                    'E_ASSISTANT_SPAN',str(index),kind='complete_target_decode')
            require(expanded.startswith(prefix) and expanded[len(prefix):len(prefix)+len(answer)]==answer,
                    'E_SPAN_TOKEN_MAPPING',str(index),kind='raw_character_prefix')
            normal_prefix=unicodedata.normalize('NFC',prefix);char_start=len(normal_prefix);char_end=char_start+len(nfc)
            require(normalized.startswith(normal_prefix+nfc) and unicodedata.normalize('NFC',prefix+answer)==normal_prefix+nfc,
                    'E_SPAN_TOKEN_MAPPING',str(index),kind='no_cross_boundary_normalization')
            tokens=[]
            for position in range(start,end-1):
                a,b=offsets[position]
                require(char_start<=a<b<=char_end,'E_SPAN_TOKEN_MAPPING',str(index),offset=[a,b])
                original_indices=sorted({i for indices in origins[a-char_start:b-char_start] for i in indices})
                require(bool(original_indices),'E_SPAN_TOKEN_MAPPING',str(index),position=position)
                tokens.append(dict(position=position,id=ids[position],piece=self.tokenizer.convert_ids_to_tokens(ids[position]),
                    normalized_answer_span=[a-char_start,b-char_start],original_codepoints=original_indices,
                    source_cover=[min(original_indices),max(original_indices)+1],
                    source_text=''.join(answer[i] for i in original_indices)))
            require({i for token in tokens for i in token['original_codepoints']}==set(range(len(answer))),
                    'E_SPAN_TOKEN_MAPPING',str(index),kind='all_answer_codepoints_covered')
            spans.append(dict(message_index=index,start=start,end_exclusive=end,raw_answer=answer,nfc_answer=nfc,
                raw_character_span=[len(prefix),len(prefix)+len(answer)],normalized_character_span=[char_start,char_end],
                normalization_origins=origins,answer_tokens=tokens,includes_im_end=True,trailing_newline_supervised=False))
        return expanded,normalized,np.asarray(offsets,dtype=np.int64),spans

    def solo(self,record,context_limit=None,truncation=False):
        require(truncation is False,'E_TRUNCATION_POLICY',record['id'])
        occurrences,_=message_occurrences(record['messages'],self.store,record['id'])
        order=[x['asset_id'] for x in occurrences]
        require(record['image_order']==order,'E_VISUAL_ASSOCIATION',record['id'])
        raw=self.render(record['messages']);arrays=self.process([raw],[order],'right')
        image_mapping=self.image_trace(arrays,order)
        expanded,normalized,offsets,spans=self.assistant_spans(record['messages'],arrays,raw)
        require(spans,'E_ZERO_TARGET',record['id'])
        arrays['normalized_offsets']=offsets[None,:,:]
        for policy in POLICIES:
            labels=np.full_like(arrays['input_ids'],-100)
            for span in spans[-1:] if policy=='last_assistant' else spans:
                labels[0,span['start']:span['end_exclusive']]=arrays['input_ids'][0,span['start']:span['end_exclusive']]
            arrays['labels_'+policy]=labels
        metadata=dict(id=record['id'],raw_text=raw,expanded_text=expanded,nfc_expanded_text=normalized,
            image_order=order,images=image_mapping,assistant_spans=spans,input_tokens=int(arrays['input_ids'].shape[1]),
            targets={p:int(np.sum(arrays['labels_'+p][:,1:]!=-100)) for p in POLICIES},
            canonical_input_digest=digest(dict(messages=self.template_messages(record['messages']),
                assets=[self.store.rows[k]['identity'] for k in order],min_pixels=self.spec['min_pixels'],max_pixels=self.spec['max_pixels'])))
        result=dict(arrays=arrays,metadata=metadata)
        for policy in POLICIES:validate_solo(result,policy,self.spec['context_limit'] if context_limit is None else context_limit)
        return result

    def batch(self,items,padding_side,policy):
        arrays=self.process([x['metadata']['raw_text'] for x in items],[x['metadata']['image_order'] for x in items],padding_side)
        labels=np.full_like(arrays['input_ids'],-100);rows=[];patch_cursor=grid_cursor=0
        for row,item in enumerate(items):
            length=item['metadata']['input_tokens'];start=arrays['input_ids'].shape[1]-length if padding_side=='left' else 0
            labels[row,start:start+length]=item['arrays']['labels_'+policy][0]
            patches=len(item['arrays']['pixel_values']);grids=len(item['arrays']['image_grid_thw'])
            rows.append(dict(id=item['metadata']['id'],row=row,valid_interval=[start,start+length],
                patch_interval=[patch_cursor,patch_cursor+patches],grid_interval=[grid_cursor,grid_cursor+grids],
                targets=item['metadata']['targets'][policy],image_order=item['metadata']['image_order']))
            patch_cursor+=patches;grid_cursor+=grids
        arrays['labels']=labels
        result=dict(arrays=arrays,metadata=dict(padding_side=padding_side,policy=policy,rows=rows,
            input_shape=list(arrays['input_ids'].shape),effective_targets=int(np.sum(labels[:,1:]!=-100)),
            images=grid_cursor,patch_rows=patch_cursor))
        validate_batch(result,items,policy)
        return result


def validate_solo(item,policy,limit,truncation=False):
    require(truncation is False,'E_TRUNCATION_POLICY',item['metadata']['id'])
    arrays=item['arrays'];ids=arrays['input_ids'];labels=arrays['labels_'+policy]
    require(type(limit) is int and 0<limit<=32768,'E_SEQUENCE_BUDGET','limit')
    require(ids.shape[1]<=limit,'E_SEQUENCE_BUDGET',item['metadata']['id'],length=ids.shape[1],limit=limit)
    require(labels.shape==ids.shape,'E_LABEL_REGION','shape')
    require(not np.any(labels[np.isin(ids,[151652,151653,151655,151656])]!=-100),'E_VISUAL_TARGET',item['metadata']['id'])
    require(np.any(labels[:,1:]!=-100),'E_ZERO_TARGET',item['metadata']['id'])
    spans=item['metadata']['assistant_spans'];wanted=np.full_like(labels,-100)
    for span in spans[-1:] if policy=='last_assistant' else spans:
        require(0<span['start']<span['end_exclusive']<=ids.shape[1],'E_ASSISTANT_SPAN','bounds')
        wanted[0,span['start']:span['end_exclusive']]=ids[0,span['start']:span['end_exclusive']]
    require(np.array_equal(labels,wanted),'E_LABEL_REGION',item['metadata']['id'])


def validate_batch(batch,items,policy):
    arrays=batch['arrays'];ids=arrays['input_ids'];mask=arrays['attention_mask'];labels=arrays['labels']
    require(ids.shape==mask.shape==labels.shape,'E_LABEL_REGION','batch shapes')
    require(not np.any(labels[mask==0]!=-100),'E_PADDING_TARGET','batch')
    require(not np.any(labels[np.isin(ids,[151652,151653,151655,151656])]!=-100),'E_VISUAL_TARGET','batch')
    require(np.all(np.sum(labels[:,1:]!=-100,axis=1)>0),'E_ZERO_TARGET','batch')
    for row,(item,record) in enumerate(zip(items,batch['metadata']['rows'])):
        valid=mask[row].astype(bool);a,b=record['patch_interval'];c,d=record['grid_interval']
        require(np.array_equal(ids[row,valid],item['arrays']['input_ids'][0]),'E_BATCH_IDS',record['id'])
        require(np.array_equal(labels[row,valid],item['arrays']['labels_'+policy][0]),'E_LABEL_REGION',record['id'])
        require(np.array_equal(arrays['pixel_values'][a:b],item['arrays']['pixel_values']) and
                np.array_equal(arrays['image_grid_thw'][c:d],item['arrays']['image_grid_thw']),
                'E_VISUAL_ASSOCIATION',record['id'])
        require(np.array_equal(arrays['position_ids'][:,row,:][:,valid],item['arrays']['position_ids'][:,0,:]),
                'E_POSITION_ASSOCIATION',record['id'])
        require(int(arrays['rope_deltas'][row,0])+ids.shape[1]==int(item['arrays']['rope_deltas'][0,0])+item['metadata']['input_tokens'],
                'E_POSITION_ASSOCIATION',record['id'],kind='next_position_after_padding')
    count=sum(item['metadata']['targets'][policy] for item in items)
    require(int(np.sum(labels[:,1:]!=-100))==count,'E_LOSS_DENOMINATOR','batch')


def weight_branch(item,spans,gamma):
    require(isinstance(gamma,(int,float)) and not isinstance(gamma,bool) and math.isfinite(gamma) and gamma>1,
            'E_PREF_NONFINITE','gamma')
    arrays=item['arrays'];span=item['metadata']['assistant_spans'][-1];ids=arrays['input_ids'][0]
    require(span['end_exclusive']<=len(ids),'E_SPAN_TOKEN_MAPPING','truncated encoded answer')
    changed=set()
    for a,b in spans:
        require(type(a) is int and type(b) is int and 0<=a<=b<=len(span['raw_answer']),'E_SPAN_TOKEN_MAPPING','edit bounds')
        changed.update(range(a,b))
    weights=(arrays['labels_last_assistant'][0]!=-100).astype(np.float64)
    selected=[];covered=set()
    for token in span['answer_tokens']:
        require(token['position']<len(ids) and ids[token['position']]==token['id'],'E_SPAN_TOKEN_MAPPING','token identity')
        overlap=changed.intersection(token['original_codepoints'])
        if overlap:
            weights[token['position']]=gamma;covered.update(overlap);selected.append(token)
    require(covered==changed,'E_SPAN_TOKEN_MAPPING','all edited codepoints represented',missing=sorted(changed-covered))
    return weights,dict(changed_codepoints=sorted(changed),modified_token_positions=[t['position'] for t in selected],
                        modified_tokens=selected,effective_weight_sum=float(weights[1:].sum()),max_weight=float(weights.max()))


def same_condition(chosen,rejected):
    a,b=chosen['metadata']['assistant_spans'][-1],rejected['metadata']['assistant_spans'][-1]
    x,y=chosen['arrays'],rejected['arrays']
    require(np.array_equal(x['input_ids'][0,:a['start']],y['input_ids'][0,:b['start']]) and
            np.array_equal(x['pixel_values'],y['pixel_values']) and np.array_equal(x['image_grid_thw'],y['image_grid_thw']) and
            chosen['metadata']['image_order']==rejected['metadata']['image_order'] and
            np.array_equal(x['position_ids'][:,0,:a['start']],y['position_ids'][:,0,:b['start']]),'E_PREF_CONDITION','preference branches')
    require(not np.array_equal(x['input_ids'][0,a['start']:a['end_exclusive']],y['input_ids'][0,b['start']:b['end_exclusive']]),
            'E_PREF_IDENTICAL','encoded answers')


def prepare_pair(encoder,pair,edit_mode=True,encoded_mutation=None):
    require(pair['chosen']!=pair['rejected'],'E_PREF_IDENTICAL',pair['id'])
    if edit_mode:replay_edits(pair['rejected'],pair['chosen'],pair['edits'])
    order=[i['asset_id'] for m in pair['condition'] if m['role']=='user' for i in m['content'] if i['type']=='image']
    branches={}
    for name in ['chosen','rejected']:
        record=dict(id=pair['id']+'-'+name,messages=pair['condition']+[dict(role='assistant',content=pair[name])],image_order=order)
        branches[name]=encoder.solo(record)
    same_condition(branches['chosen'],branches['rejected'])
    if encoded_mutation=='remove_answer_tokens_but_keep_mapping_metadata':
        item=branches['chosen'];start=item['metadata']['assistant_spans'][-1]['start']
        item['arrays']['input_ids']=item['arrays']['input_ids'][:,:start]
    for name,item in branches.items():
        spans=[e[name+'_span'] for e in pair['edits']] if edit_mode else []
        weights,mapping=weight_branch(item,spans,encoder.spec['preference_gamma'])
        item['arrays']['preference_weights']=weights[None,:]
        item['metadata']['preference_mapping']=mapping
        item['metadata']['feedback_mode']='segment_correction' if edit_mode else 'response_preference'
    return branches


def reference_identity(item,backend_metadata,spec,reference_model):
    arrays=item['arrays']
    return dict(reference_model=reference_model,model_revision=spec['model_revision'],
                packages=backend_metadata['packages'],backend_source=spec['backend_source'],
                fast_wrapper_sha256=spec['fast_wrapper_sha256'],input_digest=item['metadata']['canonical_input_digest'],
                supervision='last_assistant',shift='logits[:-1] predicts labels[1:]',
                logp_dtype='float64',logp_shape=list(arrays['input_ids'][:,1:].shape),
                arrays={k:array_identity(arrays[k]) for k in ['input_ids','attention_mask','labels_last_assistant',
                       'pixel_values','image_grid_thw','position_ids']})


def validate_reference(values,recorded_identity,current_identity,labels):
    require(recorded_identity==current_identity,'E_REF_IDENTITY','reference cache')
    require(str(values.dtype)==current_identity['logp_dtype'] and list(values.shape)==current_identity['logp_shape'],
            'E_REF_IDENTITY','reference logp dtype and shape')
    require(values.shape==labels[:,1:].shape,'E_REF_IDENTITY','reference length')
    effective=labels[:,1:]!=-100
    require(np.any(effective),'E_PREF_ZERO_TARGET','reference targets')
    require(np.all(np.isfinite(values[effective])),'E_PREF_NONFINITE','reference logp')


def aggregate_score(logps,labels,weights,mode):
    mask=labels[:,1:]!=-100
    require(np.any(mask),'E_PREF_ZERO_TARGET','score')
    require(np.all(np.isfinite(logps[mask])),'E_PREF_NONFINITE','score')
    if mode=='sequence_sum':return float(logps[mask].sum())
    if mode=='target_mean':return float(logps[mask].mean())
    require(mode=='weighted_mean','E_SCORE_MODE','score')
    active=np.where(mask,weights[:,1:],0.0)
    require(np.all(np.isfinite(active)) and active.sum()>0,'E_PREF_NONFINITE','score weights')
    return float(np.sum(np.where(mask,logps,0.0)*active)/active.sum())
