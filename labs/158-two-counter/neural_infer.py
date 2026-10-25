"""Input-only neural generation: no truth, generator, scripted oracle or trainer imports."""
import torch
from counter_io import TOKENS,encode_input,prefill_ids,digest,unique_tasks,validate_policy
from budget_controller import run_producer
from neural_model import CounterDecoder,validate_arch
from neural_state import load_state,tree_hash

class NeuralProducer:
    def __init__(self,model,task,p,use_cache=True):
        self.model=model;self.use_cache=use_cache;self.base=encode_input(task,p);prefill=prefill_ids(p)
        if prefill:self.base=self.base[:-len(prefill)]
        self.processed=[];self.cache=None;self.draws=[]
    @torch.no_grad()
    def __call__(self,visible):
        full=self.base+list(visible)
        if self.use_cache:
            if full[:len(self.processed)]!=self.processed:raise ValueError('generation prefix diverged')
            new=full[len(self.processed):]
            if not new:raise ValueError('empty generation delta')
            logits,self.cache=self.model(torch.tensor([new],dtype=torch.long),past=self.cache,use_cache=True)
            self.processed=full
        else:logits,_=self.model(torch.tensor([full],dtype=torch.long))
        lp=logits[0,-1].log_softmax(dim=-1)
        if not bool(torch.isfinite(lp).all()):raise ValueError('non-finite generation logits')
        token=int(lp.argmax());self.draws.append({'token_id':token,'logprob':float(lp[token]),'visible_prefix_hash':digest(full)})
        return token

def infer_one(model,task,p,use_cache=True):
    validate_policy(p);model.eval();before=dict(model.work);producer=NeuralProducer(model,task,p,use_cache)
    response=run_producer(task,p,producer,'neural');generated=[e for e in response['events'] if e['kind']=='generated']
    if len(generated)!=len(producer.draws):raise AssertionError('draw ledger mismatch')
    for event,draw in zip(generated,producer.draws):
        if event['token_id']!=draw['token_id']:raise AssertionError('draw identity')
        event['logprob']=draw['logprob']
    work={k:model.work[k]-before[k] for k in before}
    work.update(generated_tokens=len(generated),forced_tokens=sum(e['kind']=='forced' for e in response['events']),prefill_tokens=sum(e['kind']=='prefill' for e in response['events']))
    return response,work

def infer(model,tasks,p,use_cache=True):
    unique_tasks(tasks);responses=[];ledger=[]
    for task in tasks:
        response,work=infer_one(model,task,p,use_cache);responses.append(response);ledger.append({'id':task['id'],**work})
    return responses,ledger

def load_export(path):
    state=load_state(path)
    if set(state)!={'format','arch','vocabulary','weights','weights_hash','trained_step','selection'} or state['format']!='two-counter-inference-v1':raise ValueError('inference export schema')
    validate_arch(state['arch'])
    if state['vocabulary']!=list(TOKENS) or tree_hash(state['weights'])!=state['weights_hash']:raise ValueError('inference vocabulary/weights')
    if any(not bool(torch.isfinite(t).all()) for t in state['weights'].values()):raise ValueError('non-finite model weights')
    model=CounterDecoder(state['arch']);model.load_state_dict(state['weights'],strict=True);model.eval()
    return model,state
