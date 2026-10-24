"""One unpadded request at a time, target-confirmed block proposals and resumable KV."""
import torch
import codec
from common import require
from sampling import Stream,choose
import checkpoint

def counters():return {'target_attempts':0,'target_completed':0,'draft_attempts':0,'draft_completed':0,'vision_calls':0,'verified_tokens':0,'committed_tokens':0,'discarded_verified_tokens':0,'replay_target_calls':0}
def target_call(model,counts,*args,**kwargs):
    counts['target_attempts']+=1
    if kwargs.get('pixels') is not None:counts['vision_calls']+=1
    result=model(*args,**kwargs);counts['target_completed']+=1;return result
def validate_settings(s):
    require(type(s) is dict and set(s)=={'algorithm','sampling','temperature','seed','max_tokens'},'generation settings')
    require(s['algorithm'] in ['ar','draft'] and s['sampling'] in ['greedy','sample'],'algorithm/sampling')
    require(type(s['seed']) is int and 0<=s['seed']<2**31 and type(s['max_tokens']) is int and 1<=s['max_tokens']<=256,'seed/budget')
    require(type(s['temperature']) in [int,float] and 0<s['temperature']<=10,'temperature')
def selection(logits,stream,index,s):return choose(logits,s['sampling'],s['temperature'],stream.at(index))

@torch.no_grad()
def start(target,data,row,s,counts):
    validate_settings(s);ids=torch.tensor([codec.prompt(row['mode'],target.config.merge)]);pixels=data.pixels(row).unsqueeze(0);r=target_call(target,counts,ids,pixels=pixels);stream=Stream(s['seed'],row['request_id'])
    active={'row':row,'prompt':ids[0].tolist(),'tokens':[],'features':r['image_features'],'cache':r['cache'],'states':r['states'],'last_logits':r['logits'][0,-1],'pending':selection(r['logits'][0,-1],stream,0,s),'stream':None,'finished':False,'end_reason':None}
    active['stream']=stream.state(1);return active

def crop(cache,length):return {'valid':cache['valid'][:,:length].clone(),'layers':[(k[:,:,:length].clone(),v[:,:,:length].clone()) for k,v in cache['layers']]}

@torch.no_grad()
def step(target,draft,active,s,counts,commit_limit=None):
    require(not active['finished'],'finished request');old=len(active['tokens']);stream=Stream.restore(active['stream']);pending=active['pending'];remaining=s['max_tokens']-old
    require(remaining>0 and pending in codec.ALLOWED,'pending/budget');candidates=[]
    if s['algorithm']=='draft' and pending!=codec.EOS and remaining>1:
        require(draft is not None,'draft required');prefix=active['prompt']+active['tokens'];ids=torch.tensor([prefix+[pending]]);states=[torch.cat([h,torch.zeros(1,1,64,dtype=h.dtype)],1) for h in active['states']]
        counts['draft_attempts']+=1;dlog=draft(target,ids,states,torch.ones_like(ids,dtype=torch.bool),torch.tensor([[len(prefix)]]));counts['draft_completed']+=1
        candidates=[choose(dlog[0,0,j],'greedy',1.,0.) for j in range(1,min(4,remaining))]
    block=[pending]+candidates;result=target_call(target,counts,torch.tensor([block]),image_features=active['features'],cache=active['cache']);counts['verified_tokens']+=len(block)
    accepted=1
    if pending!=codec.EOS:
        for j,candidate in enumerate(candidates,1):
            actual=selection(result['logits'][0,j-1],stream,old+j,s)
            if candidate!=actual:break
            accepted+=1
            if candidate==codec.EOS:break
    if commit_limit is not None:require(type(commit_limit) is int and commit_limit>old,'stop boundary');accepted=min(accepted,commit_limit-old)
    tokens=active['tokens']+block[:accepted];finished=tokens[-1]==codec.EOS or len(tokens)==s['max_tokens'];length=len(active['prompt'])+len(tokens)
    active['tokens']=tokens;active['cache']=crop(result['cache'],length);active['states']=[torch.cat([h,z[:,:accepted]],1) for h,z in zip(active['states'],result['states'])];active['last_logits']=result['logits'][0,accepted-1].clone();active['finished']=finished;active['end_reason']='eos' if tokens[-1]==codec.EOS else 'budget' if finished else None
    active['pending']=None if finished else selection(active['last_logits'],stream,len(tokens),s)
    active['stream']=stream.state(len(tokens)+(not finished));counts['committed_tokens']+=accepted;counts['discarded_verified_tokens']+=len(block)-accepted
    return active

def record(active):
    require(active['finished'],'unfinished record');tokens=active['tokens'];return {'request_id':active['row']['request_id'],'mode':active['row']['mode'],'tokens':tokens,'raw_text':codec.decode(tokens[:-1] if tokens[-1]==codec.EOS else tokens),'end_reason':active['end_reason'],'sampling_state_sha256':checkpoint.identity(active['stream'])}

@torch.no_grad()
def complete(target,draft,data,row,s,counts=None):
    counts=counters() if counts is None else counts;active=start(target,data,row,s,counts)
    while not active['finished']:step(target,draft,active,s,counts)
    return record(active)

@torch.no_grad()
def validate_active(active,target,data,row,s,counts):
    expected_fields={'row','prompt','tokens','features','cache','states','last_logits','pending','stream','finished','end_reason'}
    require(type(active) is dict and set(active)==expected_fields and active['row']==row and active['prompt']==codec.prompt(row['mode'],target.config.merge),'active identity')
    tokens=active['tokens'];require(type(tokens) is list and len(tokens)<=s['max_tokens'] and all(type(t) is int and t in codec.ALLOWED for t in tokens),'active tokens')
    require(codec.EOS not in tokens[:-1],'tokens after EOS');finished=bool(tokens) and (tokens[-1]==codec.EOS or len(tokens)==s['max_tokens'])
    require(type(active['finished']) is bool and active['finished']==finished and active['end_reason']==('eos' if tokens and tokens[-1]==codec.EOS else 'budget' if finished else None),'termination')
    stream=Stream.restore(active['stream']);require(stream.seed==s['seed'] and stream.request_id==row['request_id'] and len(stream.values)==len(tokens)+(not finished),'stream length/identity')
    length=len(active['prompt'])+len(tokens);cache=active['cache']
    require(type(cache) is dict and set(cache)=={'valid','layers'} and isinstance(cache['valid'],torch.Tensor) and cache['valid'].dtype==torch.bool and cache['valid'].shape==(1,length) and bool(cache['valid'].all()),'valid cache mask')
    require(type(cache['layers']) is list and len(cache['layers'])==4 and type(active['states']) is list and len(active['states'])==4,'cache layers')
    for layer,h in zip(cache['layers'],active['states']):
        require(type(layer) in [list,tuple] and len(layer)==2,'KV pair')
        for x in layer:require(isinstance(x,torch.Tensor) and x.dtype==torch.float32 and x.shape==(1,2,length,16) and bool(torch.isfinite(x).all()),'KV tensor')
        require(isinstance(h,torch.Tensor) and h.dtype==torch.float32 and h.shape==(1,length,64) and bool(torch.isfinite(h).all()),'hidden context')
    for value,shape in [(active['features'],(1,codec.features(target.config.merge),64)),(active['last_logits'],(136,))]:require(isinstance(value,torch.Tensor) and value.dtype==torch.float32 and value.shape==shape and bool(torch.isfinite(value).all()),'features/logits')
    # Replay authentic pixel input and committed IDs, never speculative rejected IDs.
    counts['replay_target_calls']+=1;r=target_call(target,counts,torch.tensor([active['prompt']+tokens]),pixels=data.pixels(row).unsqueeze(0))
    def equal(a,b):return torch.allclose(a,b,atol=5e-6,rtol=5e-6)
    require(equal(active['features'],r['image_features']) and equal(active['last_logits'],r['logits'][0,-1]),'replayed image/logits')
    for got,want in zip(active['states'],r['states']):require(equal(got,want),'replayed context')
    for got,want in zip(cache['layers'],r['cache']['layers']):
        for a,b in zip(got,want):require(equal(a,b),'replayed KV')
    require(active['pending']==(None if finished else selection(active['last_logits'],stream,len(tokens),s)),'pending choice')
    return True
