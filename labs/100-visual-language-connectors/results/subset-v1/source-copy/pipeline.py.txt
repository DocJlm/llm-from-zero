"""Original NumPy mechanisms. No files, references, case IDs or models are read."""
import json
import math
import numpy as np

FIELDS={
 'projection':'features weight bias','chain':'x w a target',
 'qformer_mask':'query_count mode values','resampler':'features queries include_latents',
 'gates':'x v theta_cross theta_ffw alpha_cross alpha_ffw a target learning_rate',
 'media_memory':'length images policy','decoder_labels':'tokens logits',
 'seq2seq_labels':'encoder_tokens labels logits decoder_start_id pad_id',
 'weighted_loss':'loss_sums target_counts'}


class Rejected(ValueError):pass
def reject(code):raise Rejected(code)
def keys(obj,fields):
    if type(obj) is not dict:reject('TYPE')
    if set(obj)!=set(fields):reject('KEYS')
def integer(x,lo,hi,code='RANGE'):
    if type(x) is not int:reject('TYPE')
    if not lo<=x<=hi:reject(code)
    return x
def real(x):
    if type(x) not in (int,float):reject('TYPE')
    if not math.isfinite(x) or abs(x)>100:reject('RANGE')
    return x
def array(x,lo,hi):
    if type(x) is not list:reject('TYPE')
    if not lo<=len(x)<=hi:reject('SHAPE')
def vector(x):
    array(x,1,16)
    for v in x:real(v)
def matrix(x,maxrows=16):
    array(x,1,maxrows)
    for row in x:vector(row)
    if any(len(row)!=len(x[0]) for row in x):reject('SHAPE')
def choice(x,choices):
    if type(x) is not str:reject('TYPE')
    if x not in choices:reject('VALUE')


def validate_tokens(tokens,vocab,encoder=False):
    array(tokens,1,32);seen=set();padding=False
    for t in tokens:
        keys(t,['id','role','token_id'])
        if type(t['id']) is not str or not t['id'] or t['id'] in seen:reject('TOKEN_IDENTITY')
        seen.add(t['id']);choice(t['role'],['condition','target','visual','padding'])
        if encoder and t['role']=='target':reject('ENCODER_ROLE')
        if t['role'] in ['visual','padding']:
            if t['token_id'] is not None:reject('TOKEN_ID')
        else:integer(t['token_id'],0,vocab-1,'TOKEN_ID')
        if padding and t['role']!='padding':reject('PADDING_ORDER')
        padding=padding or t['role']=='padding'


def validate(doc):
    keys(doc,['schema_version','route','data']);integer(doc['schema_version'],1,1)
    choice(doc['route'],FIELDS);route=doc['route'];d=doc['data'];keys(d,FIELDS[route].split())
    if route=='projection':
        matrix(d['features']);matrix(d['weight']);vector(d['bias'])
        if len(d['features'][0])!=len(d['weight']) or len(d['weight'][0])!=len(d['bias']):reject('SHAPE')
    elif route in ['chain','gates']:
        for v in d.values():real(v)
        if route=='gates' and not 0<d['learning_rate']<=1:reject('RANGE')
    elif route=='qformer_mask':
        matrix(d['values']);integer(d['query_count'],1,16);choice(d['mode'],['itc','itg','itm'])
        if d['query_count']>=len(d['values']):reject('SHAPE')
    elif route=='resampler':
        matrix(d['features']);matrix(d['queries'])
        if len(d['features'][0])!=len(d['queries'][0]):reject('SHAPE')
        if type(d['include_latents']) is not bool:reject('TYPE')
    elif route=='media_memory':
        integer(d['length'],1,32);array(d['images'],0,8);choice(d['policy'],['previous','next'])
        seen=set();last=-1
        for item in d['images']:
            keys(item,['id','before','value'])
            if type(item['id']) is not str or not item['id'] or item['id'] in seen:reject('IMAGE_ID')
            seen.add(item['id']);integer(item['before'],0,d['length']-1,'IMAGE_POSITION');real(item['value'])
            if item['before']<=last:reject('IMAGE_ORDER')
            last=item['before']
    elif route in ['decoder_labels','seq2seq_labels']:
        matrix(d['logits'],32);vocab=len(d['logits'][0])
        if route=='decoder_labels':
            validate_tokens(d['tokens'],vocab);array(d['tokens'],2,32)
            if len(d['tokens'])!=len(d['logits']):reject('SHAPE')
            if d['tokens'][0]['role']=='target':reject('FIRST_TARGET')
            if not any(t['role']=='target' for t in d['tokens']):reject('EMPTY_TARGET')
        else:
            validate_tokens(d['encoder_tokens'],vocab,True)
            if all(t['role']=='padding' for t in d['encoder_tokens']):reject('EMPTY_ENCODER')
            array(d['labels'],1,32)
            if len(d['labels'])!=len(d['logits']):reject('SHAPE')
            pad=False;count=0
            for label in d['labels']:
                if label is None:pad=True
                else:
                    if pad:reject('PADDING_ORDER')
                    integer(label,0,vocab-1,'TOKEN_ID');count+=1
            if count==0:reject('EMPTY_TARGET')
            integer(d['decoder_start_id'],0,vocab-1,'TOKEN_ID');integer(d['pad_id'],0,vocab-1,'TOKEN_ID')
    else:
        array(d['loss_sums'],1,8);array(d['target_counts'],1,8)
        if len(d['loss_sums'])!=len(d['target_counts']):reject('SHAPE')
        for s,c in zip(d['loss_sums'],d['target_counts']):
            real(s);integer(c,0,32)
            if s<0:reject('RANGE')
            if c==0 and s!=0:reject('EMPTY_RANK_SUM')
        if sum(d['target_counts'])==0:reject('EMPTY_TARGET')


def float_array(x):return np.asarray(x,dtype=np.float64)
def probs(scores):
    shifted=scores-np.max(scores,axis=-1,keepdims=True)
    exp=np.exp(shifted)
    return exp/np.sum(exp,axis=-1,keepdims=True)


def cross_entropy(logits,targets):
    x=float_array(logits);grad=np.zeros_like(x);positions=[s for s,_,_ in targets];classes=np.array([t for _,_,t in targets])
    chosen=x[positions];maximum=np.max(chosen,axis=1);shifted=chosen-maximum[:,None]
    ex=np.exp(shifted);denom=ex.sum(axis=1);p=ex/denom[:,None]
    terms=np.log(denom)-shifted[np.arange(len(classes)),classes]
    g=p.copy();g[np.arange(len(classes)),classes]-=1;g/=len(classes)
    np.add.at(grad,positions,g)
    return dict(targets=[dict(logit_position=s,target_position=i,target_id=t) for s,i,t in targets],
                per_target_loss=terms.tolist(),probabilities=p.tolist(),target_count=len(targets),
                loss=float(terms.mean()),grad_logits=grad.tolist())


def compute(doc):
    d=doc['data'];route=doc['route']
    if route=='projection':
        h,w,b=map(float_array,[d['features'],d['weight'],d['bias']]);z=h@w+b
        return dict(output=z.tolist(),input_shape=list(h.shape),output_shape=list(z.shape),parameter_count=int(w.size+b.size))
    if route=='chain':
        x,w,a,t=[float(d[k]) for k in ['x','w','a','target']];z=w*x;y=a*z;e=y-t
        return dict(z=z,y=y,loss=.5*e**2,mathematical_derivatives=dict(x=e*a*w,w=e*a*x,a=e*z))
    if route=='qformer_mask':
        v=float_array(d['values']);n=len(v);q=d['query_count'];i=np.arange(n)[:,None];j=np.arange(n)[None,:]
        if d['mode']=='itc':mask=(i<q)==(j<q)
        elif d['mode']=='itg':mask=(j<q)|((i>=q)&(j<=i))
        else:mask=np.ones((n,n),dtype=bool)
        weights=mask.astype(np.float64)/mask.sum(axis=1,keepdims=True)
        return dict(mask=mask.tolist(),weights=weights.tolist(),output=(weights@v).tolist(),visual_reader=(np.arange(n)<q).tolist())
    if route=='resampler':
        f,q=map(float_array,[d['features'],d['queries']]);kv=np.concatenate((f,q),axis=0) if d['include_latents'] else f
        s=q@kv.T/math.sqrt(q.shape[1]);p=probs(s);attention=p@kv
        return dict(kv=kv.tolist(),scores=s.tolist(),probabilities=p.tolist(),attention=attention.tolist(),output=(q+attention).tolist(),score_shape=list(s.shape))
    if route=='gates':
        x,v,tc,tf,ac,af,a,t,lr=[float(d[k]) for k in ['x','v','theta_cross','theta_ffw','alpha_cross','alpha_ffw','a','target','learning_rate']]
        gc=math.tanh(ac);gf=math.tanh(af);u=x+gc*tc*v;multiplier=1+gf*tf;h=u*multiplier;y=a*h;error=y-t;upstream=error*a
        grads=dict(theta_cross=upstream*multiplier*gc*v,theta_ffw=upstream*u*gf,
                   alpha_cross=upstream*multiplier*tc*v*(1-gc**2),alpha_ffw=upstream*u*tf*(1-gf**2))
        before={k:float(d[k]) for k in grads}
        return dict(gates=dict(cross=gc,ffw=gf),u=u,h=h,y=y,loss=.5*error**2,gradients=grads,before=before,
                    after={k:before[k]-lr*grads[k] for k in before},unchanged={k:float(d[k]) for k in ['x','v','a','target']})
    if route=='media_memory':
        n=d['length'];images=d['images'];events=np.array([a['before'] for a in images],dtype=np.int64)
        insertion=np.searchsorted(events,np.arange(n),side='right')
        phi=insertion if d['policy']=='previous' else np.where(insertion<len(images),insertion+1,0)
        values=float_array([0]+[a['value'] for a in images]);direct=values[phi]
        return dict(image_ids=[a['id'] for a in images],phi=phi.tolist(),self_mask=np.tri(n,dtype=bool).tolist(),
                    cross_mask=(phi[:,None]==np.arange(1,len(images)+1)[None,:]).tolist(),direct_values=direct.tolist(),
                    history_values=(np.cumsum(direct)/np.arange(1,n+1)).tolist())
    if route=='decoder_labels':
        tokens=d['tokens'];valid=np.array([t['role']!='padding' for t in tokens]);n=len(tokens)
        labels=[t['token_id'] if t['role']=='target' else -100 for t in tokens]
        result=dict(labels=labels,valid=valid.tolist(),position_ids=[i if bool(v) else None for i,v in enumerate(valid)],
                    self_mask=(valid[:,None]&valid[None,:]&np.tri(n,dtype=bool)).tolist())
        result.update(cross_entropy(d['logits'],[(i-1,i,t) for i,t in enumerate(labels) if t!=-100]));return result
    if route=='seq2seq_labels':
        enc=np.array([t['role']!='padding' for t in d['encoder_tokens']]);labels=d['labels'];dec=np.array([t is not None for t in labels])
        result=dict(encoder_valid=enc.tolist(),encoder_mask=(enc[:,None]&enc[None,:]).tolist(),labels=[t if t is not None else -100 for t in labels],
                    decoder_input_ids=[d['decoder_start_id']]+[t if t is not None else d['pad_id'] for t in labels[:-1]],
                    decoder_mask=(dec[:,None]&dec[None,:]&np.tri(len(labels),dtype=bool)).tolist())
        result.update(cross_entropy(d['logits'],[(i,i,t) for i,t in enumerate(labels) if t is not None]));return result
    sums=float_array(d['loss_sums']);counts=np.array(d['target_counts']);total=int(counts.sum());world=len(counts)
    means=[float(s/c) if c else None for s,c in zip(sums,counts)];nonempty=[m for m in means if m is not None];scaled=world*sums/total
    return dict(global_sum=float(sums.sum()),global_count=total,global_mean=float(sums.sum()/total),local_means=means,
                naive_nonempty_rank_mean=sum(nonempty)/len(nonempty),per_rank_scaled_loss=scaled.tolist(),ddp_mean_scaled=float(scaled.mean()))


def decode(raw):
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:reject('DUPLICATE_KEY')
            result[k]=v
        return result
    try:return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=lambda _:reject('NONFINITE_JSON'))
    except (UnicodeDecodeError,json.JSONDecodeError):reject('JSON_SYNTAX')


def execute(raw):
    history=['decode'];stage='decode'
    try:
        doc=decode(raw);stage='validate';history.append(stage);validate(doc)
        stage='compute';history.append(stage);result=compute(doc)
        # Serialization is also an explicit finiteness boundary.
        json.dumps(result,allow_nan=False)
        history.append('complete')
        return dict(status='complete',stage='complete',history=history,route=doc['route'],result=result)
    except Rejected as exc:return dict(status='rejected',stage=stage,history=history,error=str(exc))
    except Exception as exc:return dict(status='error',stage=stage,history=history,error=f'{type(exc).__name__}: {exc}')
