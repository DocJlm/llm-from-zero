"""Prompt-only projection and complete-sequence extraction; never calls a model."""
import copy
import numpy as np

from audit import message_occurrences
from model_inputs import require


def project_request(record):
    require(record['messages'][-1]['role']=='assistant','E_FINAL_ASSISTANT',record['id'])
    return dict(id=record['id'],messages=copy.deepcopy(record['messages'][:-1]),image_order=list(record['image_order']))


def check_budget(length,reserve,limit):
    require(type(length) is int and type(reserve) is int and type(limit) is int and length>0 and reserve>0 and 0<limit<=32768,
            'E_SEQUENCE_BUDGET','generation budget types')
    require(length+reserve<=limit,'E_SEQUENCE_BUDGET','prompt plus reserved generation',length=length,reserve=reserve,limit=limit)


def prepare_prompt(encoder,request,spec):
    require(set(request)=={'id','messages','image_order'},'E_REQUEST_SCHEMA','prompt-only request')
    occurrences,_=message_occurrences(request['messages'],encoder.store,request['id'],prefix=True)
    order=[o['asset_id'] for o in occurrences]
    require(order==request['image_order'],'E_VISUAL_ASSOCIATION',request['id'])
    raw=encoder.render(request['messages'],generation=True)
    require(raw.endswith('<|im_start|>assistant\n'),'E_REQUEST_SCHEMA','generation header')
    arrays=encoder.process([raw],[order],'left');trace=encoder.image_trace(arrays,order)
    length=int(arrays['input_ids'].shape[1]);check_budget(length,spec['generation']['max_new_tokens'],spec['context_limit'])
    require(not any(k.startswith('labels') for k in arrays),'E_REQUEST_SCHEMA','no training labels')
    return dict(arrays=arrays,metadata=dict(id=request['id'],raw_text=raw,image_order=order,images=trace,
                input_tokens=length,reserved_generation=spec['generation']['max_new_tokens'],history='authored fixed history',final_answer_included=False))


def generation_array_inputs(arrays):
    """Convert these NumPy arrays to device tensors before generate; positions are audit-only here."""
    names=['input_ids','attention_mask']
    if len(arrays['pixel_values']):names+=['pixel_values','image_grid_thw']
    return {k:arrays[k] for k in names}


def decode_sequences(sequences,input_ids,tokenizer,generation):
    sequences=np.asarray(sequences);inputs=np.asarray(input_ids)
    require(sequences.ndim==inputs.ndim==2 and sequences.shape[0]==inputs.shape[0] and sequences.shape[1]>=inputs.shape[1]
            and np.issubdtype(sequences.dtype,np.integer),'E_GEN_SHAPE','full generated sequences')
    width=inputs.shape[1]
    require(np.array_equal(sequences[:,:width],inputs),'E_GEN_PREFIX','generated prefix')
    suffix=sequences[:,width:];limit=generation['max_new_tokens']
    require(suffix.shape[1]<=limit,'E_GEN_BUDGET','generated width')
    require(suffix.shape[1]>0,'E_GEN_STOP','no generated tokens')
    known=set(tokenizer.get_vocab().values());special=set(tokenizer.all_special_ids);eos=set(generation['eos_token_id']);pad=generation['pad_token_id']
    rows=[]
    for index,values in enumerate(suffix):
        ids=[int(v) for v in values]
        require(all(v in known for v in ids),'E_GEN_TOKEN',str(index))
        stops=[i for i,v in enumerate(ids) if v in eos]
        if stops:
            end=stops[0];body=ids[:end]
            require(all(v==pad for v in ids[end+1:]),'E_GEN_TAIL',str(index),first_eos=end)
            finish='eos';generated_count=end+1
        else:
            require(len(ids)==limit,'E_GEN_STOP',str(index),length=len(ids),reason='stopped before limit without EOS')
            body=ids;finish='length';end=None;generated_count=len(ids)
        require(not any(v in special for v in body),'E_GEN_CONTROL',str(index),reason='control tokens cannot be silently stripped')
        rows.append(dict(row=index,status='ok',finish_reason=finish,text=tokenizer.decode(body,skip_special_tokens=False,clean_up_tokenization_spaces=False),
            new_ids=ids,body_ids=body,first_eos=end,generated_tokens=generated_count,returned_suffix_width=len(ids),
            raw_decode=tokenizer.decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False),input_width=width))
    return rows
