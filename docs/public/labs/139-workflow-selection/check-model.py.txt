"""Bounded CPU loss/gradient and two-update resume checks; no complete SFT or generation."""
import argparse,copy,io,hashlib,sys
from pathlib import Path
import torch
from common import fresh,save,load,read_lines,file_sha,digest
from tiny_model import Decoder,numerator,backward,step,COUNTS,validate_record

def state_sha(model):
    h=hashlib.sha256()
    for name,p in model.state_dict().items():h.update(name.encode());h.update(p.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()
def snapshot(model,opt,records,cursor):
    buf=io.BytesIO();torch.save({'model':model.state_dict(),'optimizer':opt.state_dict(),'grads':{k:None if v.grad is None else v.grad for k,v in model.named_parameters()},'rng':torch.get_rng_state(),'cursor':cursor,'records_sha':digest(records)},buf)
    return buf.getvalue()
def restore(blob,records):
    payload=torch.load(io.BytesIO(blob),weights_only=True,map_location='cpu')
    if set(payload)!=set(['model','optimizer','grads','rng','cursor','records_sha']) or payload['records_sha']!=digest(records) or type(payload['cursor']) is not int or not 0<=payload['cursor']<=8:raise ValueError('Checkpoint identity/cursor')
    m=Decoder().double();m.load_state_dict(payload['model']);o=torch.optim.AdamW(m.parameters(),lr=.003);o.load_state_dict(payload['optimizer'])
    if set(payload['grads'])!=dict(m.named_parameters()).keys():raise ValueError('Checkpoint gradients')
    for name,p in m.named_parameters():
        g=payload['grads'][name]
        if g is not None and (g.shape!=p.shape or not torch.isfinite(g).all()):raise ValueError('Checkpoint gradient shape/value')
        p.grad=None if g is None else g.clone()
    if payload['cursor']%4 and any(p.grad is None for p in m.parameters()):raise ValueError('Missing accumulated gradients')
    torch.set_rng_state(payload['rng']);return m,o,payload['cursor']
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--requests',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    manifest=load(args.requests.parent/'manifest.json')
    if manifest['request_sha256']!=file_sha(args.requests) or manifest['split']!='train':raise ValueError('Exported request manifest')
    raw=read_lines(args.requests);assert all(r['split']=='train' for r in raw) and len(raw)==manifest['records']
    for record in raw:validate_record(record)
    # First world supplies all four lengths and both query types, never test records.
    first=min(r['world_id'] for r in raw);records=[r for r in raw if r['world_id']==first];assert len(records)==8
    out=fresh(args.output);torch.set_num_threads(1);torch.use_deterministic_algorithms(True);torch.manual_seed(139)
    base=Decoder().double();parameters=sum(p.numel() for p in base.parameters());assert parameters==524928
    total=sum(r['target_length'] for r in records);m=copy.deepcopy(base);loss,den=numerator(m,records);assert den==total
    backward(loss/total);reference_loss=float((loss/total).detach());reference={n:p.grad.detach().clone() for n,p in m.named_parameters()}
    assert all(torch.isfinite(x).all() for x in reference.values())
    accumulated=copy.deepcopy(base);terms=[]
    for i in range(0,8,2):
        loss,_=numerator(accumulated,records[i:i+2]);terms.append(float(loss.detach()/total));backward(loss/total)
    gradient_acc=max(float((p.grad-reference[n]).abs().max()) for n,p in accumulated.named_parameters())
    assert abs(sum(terms)-reference_loss)<1e-12 and gradient_acc<1e-12
    single=copy.deepcopy(base).float();loss32,_=numerator(single,records);backward(loss32/total)
    gradient32=max(float((p.grad.double()-reference[n]).abs().max()) for n,p in single.named_parameters());error32=abs(float((loss32/total).detach())-reference_loss)
    assert error32<=1e-6 and gradient32<=1e-5,(error32,gradient32)
    padded=copy.deepcopy(base);padded_loss,_=numerator(padded,records,padding=3);assert abs(float((padded_loss/total).detach())-reference_loss)<1e-12
    # Future response tokens cannot affect earlier positions.
    sample=records[0];ids=torch.tensor(sample['input_ids'][:-1])[None];prefix=sample['prompt_length']
    with torch.no_grad():
        a=base(ids);changed=ids.clone();changed[:,prefix:]=3;b=base(changed)
    assert torch.equal(a[:,:prefix],b[:,:prefix])
    training=copy.deepcopy(base);opt=torch.optim.AdamW(training.parameters(),lr=.003);captures={};losses=[]
    def micro(model,optimizer,cursor):
        if cursor%4==0:optimizer.zero_grad(set_to_none=True)
        start=(cursor%4)*2;loss,_=numerator(model,records[start:start+2]);backward(loss/total)
        if cursor%4==3:step(optimizer)
        return float(loss.detach()/total)
    for cursor in range(8):
        losses.append(micro(training,opt,cursor))
        if cursor+1 in [2,4]:captures[cursor+1]=snapshot(training,opt,records,cursor+1)
    final=state_sha(training);replays=[]
    for boundary,blob in captures.items():
        restored,optimizer,cursor=restore(blob,records);tail=[]
        for j in range(cursor,8):tail.append(micro(restored,optimizer,j))
        assert tail==losses[boundary:] and state_sha(restored)==final
        replays.append({'boundary_microsteps':boundary,'replayed_microsteps':8-boundary,'checkpoint_bytes':len(blob),'checkpoint_sha256':hashlib.sha256(blob).hexdigest(),'final_parameter_sha256':final})
    rejected=[]
    for change in ['missing_rng','missing_accumulated_gradient','wrong_records','wrong_cursor']:
        payload=torch.load(io.BytesIO(captures[2]),weights_only=True)
        if change=='missing_rng':del payload['rng']
        if change=='missing_accumulated_gradient':payload['grads'][next(iter(payload['grads']))]=None
        if change=='wrong_records':payload['records_sha']='0'*64
        if change=='wrong_cursor':payload['cursor']=True
        buf=io.BytesIO();torch.save(payload,buf)
        try:restore(buf.getvalue(),records)
        except (ValueError,TypeError):rejected.append(change)
        else:raise AssertionError('Accepted bad checkpoint')
    result={'passed':True,'parameters':parameters,'seed':139,'records':8,'worlds':1,'dtype_reference':'float64','dtype_comparison':'float32','loss':reference_loss,'loss_FP32_absolute_error':error32,'gradient_FP32_max_absolute_error':gradient32,'gradient_accumulation_max_absolute_error':gradient_acc,'padding_loss_invariant':True,'causal_prefix_exact':True,'two_update_micro_losses':losses,'replays':replays,'corruption_rejections':rejected,'actual_counts':COUNTS,'longest_continuous_optimizer_updates':2,'full_SFT_runs':0,'autoregressive_generated_answers':0,'GPU_runs':0,'checkpoint_scope':'CPU in-memory torch serialization;no checkpoint files distributed;diagnostic state only','torch':torch.__version__,'python':sys.version,'request_source_sha256':file_sha(args.requests),'script_sha256':file_sha(__file__),'model_source_sha256':file_sha(Path(__file__).with_name('tiny_model.py'))}
    save(out/'results.json',result);print({k:result[k] for k in ['passed','parameters','loss_FP32_absolute_error','gradient_FP32_max_absolute_error','actual_counts','longest_continuous_optimizer_updates']})
if __name__=='__main__':main()
