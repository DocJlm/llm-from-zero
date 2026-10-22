"""Bounded CPU diagnostics on synthetic teacher controls; not an RL benchmark."""
from pathlib import Path
import argparse,copy,hashlib,json,math,sys,time
import torch
from task_data import VOCAB,TOKEN,worlds,prompt,teacher,evaluate_response,population_advantages
from toy_model import TinyDecoder,pack_sequences,selected_logprobs,group_objective
def main():
    if sys.flags.optimize:raise SystemExit('Run without -O; diagnostics use assertions')
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);args=ap.parse_args();out=Path(args.out)
    if out.exists():raise SystemExit('output already exists; no overwrite')
    start=time.perf_counter();torch.set_num_threads(1);torch.use_deterministic_algorithms(True);torch.manual_seed(137)
    counts={'model_forwards':0,'backward_calls':0,'optimizer_steps':0};report={};L=Path(__file__).resolve().parent
    def infer(model,batch):
        counts['model_forwards']+=1;x,y,lengths,mask=batch;return selected_logprobs(model(x,lengths),y)
    def grad(obj,model):
        counts['backward_calls']+=1;return tuple(g.detach().clone() for g in torch.autograd.grad(obj,tuple(model.parameters())))
    def maxdiff(a,b):return max(float((x-y).abs().max()) for x,y in zip(a,b))
    def literal_reference(new,old,adv,mask,groups,method,norm):
        # Derivative reference: fixed scalar coefficients, independently grouped loops.
        total=[]
        for g in sorted(set(groups.tolist())):
            rows=[i for i,x in enumerate(groups.tolist()) if x==g];values=[];ntokens=int(mask[rows].sum())
            for i in rows:
                positions=torch.where(mask[i])[0].tolist();den=len(rows)*len(positions) if norm=='sample' else ntokens
                for t in positions:
                    ratio=math.exp(float(new[i,t].detach()-old[i,t]));a=float(adv[i]);active=not ((a>0 and ratio>1.2) or (a<0 and ratio<.8))
                    coefficient=(min(ratio,1.2)*a if method=='cispo' else ratio*a if active else 0)/den
                    values.append(coefficient*new[i,t])
            total.append(sum(values))
        return sum(total)/len(total)
    scalar=json.loads((L/'cpu-reference-v1/results.json').read_bytes());errors=[]
    for row in scalar['scalar_rows']:
        from fractions import Fraction
        p=float(Fraction(row['current_probability_action1']));q=float(Fraction(row['old_probability_action1']));act=row['action']
        for method in ['ppo','cispo']:
            z=torch.tensor(math.log(p/(1-p)),dtype=torch.float64,requires_grad=True);lp=torch.nn.functional.logsigmoid(z if act else -z);new=torch.stack([lp,lp.detach()])[:,None]
            old=torch.full_like(new,math.log(q if act else 1-q));adv=torch.tensor([row['advantage'],0],dtype=torch.float64)
            objective=2*group_objective(new,old,adv,torch.ones_like(new,dtype=torch.bool),torch.tensor([0,0]),method=method,normalization='token',group_size=2)
            counts['backward_calls']+=1;actual=float(torch.autograd.grad(objective,z)[0]);expected=float(Fraction(row[method+'_logit_gradient_exact']));errors.append(abs(actual-expected));assert errors[-1]<1e-11
    report['scalar_autograd']={'comparisons':len(errors),'max_error':max(errors)}
    model=TinyDecoder();parameters=sum(p.numel() for p in model.parameters());assert parameters==398976
    chosen=[x for x in worlds() if x['split']=='RL'][:4];prompts=[];responses=[];advantages=[];groups=[]
    for g,row in enumerate(chosen):
        a,b=row['a'],row['b'];good=teacher(a,b);wrong=teacher(a,b,True);ans=wrong.index(TOKEN['ANS']);wrong=wrong[:ans+1]+[TOKEN[x] for x in str(a+b+1)]+[TOKEN['EOS']]
        rs=[evaluate_response(a,b,x,stop_reason='eos',max_response=32)['reward'] for x in [good,wrong]];assert rs==[1,0]
        prompts += [prompt(a,b)]*2;responses += [good,wrong];advantages += population_advantages(rs);groups += [g,g]
    batch=pack_sequences(prompts,responses);mask=batch[3];adv=torch.tensor(advantages);groups=torch.tensor(groups)
    with torch.no_grad():old=infer(model,batch).detach()
    # Synthetic importance ratios exercise both clipped and active regions, not a rollout.
    ratios=torch.tensor([.5,1.,2.,.5,1.,2.,.5,2.])[:,None];diagnostic_old=old-ratios.log()
    methods=[]
    for method in ['ppo','cispo']:
        for norm in ['sample','token']:
            new=infer(model,batch);obj=group_objective(new,diagnostic_old,adv,mask,groups,method=method,normalization=norm,group_size=2);actual=grad(obj,model)
            other=infer(model,batch);ref=literal_reference(other,diagnostic_old,adv,mask,groups,method,norm);expected=grad(ref,model);error=maxdiff(actual,expected);assert error<2e-6,error
            assert all(torch.isfinite(x).all() for x in actual)
            methods.append({'method':method,'normalization':norm,'objective':float(obj.detach()),'max_parameter_gradient_error':error,'nonzero_gradient_tensors':sum(bool(x.abs().max()>0) for x in actual)})
    report['model_gradients']=methods;report['parameters']=parameters
    padded=pack_sequences(prompts,responses,extra_padding=7)
    with torch.no_grad():pad_new=infer(model,padded)
    valid_error=float((pad_new[:,:old.shape[1]][mask]-old[mask]).abs().max());assert valid_error<2e-6
    # Loss masking follows captured lengths, even when an emitted action has PAD's ID.
    test=pack_sequences([prompt(3,12)],[[TOKEN['PAD'],TOKEN['ANS'],TOKEN['1'],TOKEN['5'],TOKEN['EOS']]],extra_padding=3)
    assert int(test[3].sum())==5 and test[3][0,7] and not test[3][0,-1]
    report['padding']={'extra_positions':7,'valid_logprob_max_error':valid_error,'emitted_PAD_is_an_action_not_padding':True,'EOS_counted_once':True}
    # Changing an unseen future token cannot change earlier causal predictions.
    altered=[r.copy() for r in responses];changed_full_position=len(prompts[0])+2;altered[0][2]=(altered[0][2]+1)%len(VOCAB)
    with torch.no_grad():after=infer(model,pack_sequences(prompts,altered))
    causal_error=float((after[0,:changed_full_position-1]-old[0,:changed_full_position-1]).abs().max());assert causal_error<2e-6;report['causal_prefix_max_error']=causal_error
    # Whole-group gradient accumulation has the same global group denominator.
    new=infer(model,batch);full=grad(group_objective(new,old,adv,mask,groups,method='cispo',normalization='token',group_size=2),model);parts=[]
    for g in range(4):
        indices=torch.where(groups==g)[0];sub=tuple(t[indices] for t in batch);new=infer(model,sub)
        parts.append(grad(group_objective(new,old[indices],adv[indices],sub[3],groups[indices],method='cispo',normalization='token',group_size=2)/4,model))
    accum=tuple(sum(x[i] for x in parts) for i in range(len(full)));accum_error=maxdiff(full,accum);assert accum_error<2e-6;report['group_accumulation_max_gradient_error']=accum_error
    pad_old=torch.zeros_like(pad_new);pad_old[:,:old.shape[1]]=old
    final_padded=infer(model,padded);padded_grad=grad(group_objective(final_padded,pad_old,adv,padded[3],groups,method='cispo',normalization='token',group_size=2),model)
    padded_grad_error=maxdiff(full,padded_grad);assert padded_grad_error<2e-6;report['padding']['max_parameter_gradient_error']=padded_grad_error
    # Diagnostic update, serialization, then one identical next update on two branches.
    out.mkdir(parents=True);optimizer=torch.optim.AdamW(model.parameters(),lr=1e-5,betas=(.9,.95),eps=1e-8,weight_decay=0)
    def step(m,opt):
        opt.zero_grad(set_to_none=True);new=infer(m,batch);loss=-group_objective(new,old,adv,mask,groups,method='cispo',normalization='token',group_size=2)
        counts['backward_calls']+=1;loss.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1.,error_if_nonfinite=True);opt.step();counts['optimizer_steps']+=1;return float(loss.detach())
    first=step(model,optimizer);snapshot={'model':model.state_dict(),'optimizer':optimizer.state_dict(),'rng':torch.get_rng_state(),'old_logprobs':old,'advantages':adv,'groups':groups,'batch':batch,'diagnostic_step':1,'source_kind':'synthetic_teacher_controls_no_policy_rollout'}
    checkpoint=out/'checkpoint-smoke.pt';torch.save(snapshot,checkpoint);continued=step(model,optimizer);rng_a=torch.rand(4);target=tuple(p.detach().clone() for p in model.parameters())
    saved=torch.load(checkpoint,map_location='cpu',weights_only=True);restored=TinyDecoder();restored.load_state_dict(saved['model']);opt2=torch.optim.AdamW(restored.parameters(),lr=1e-5,betas=(.9,.95),eps=1e-8,weight_decay=0);opt2.load_state_dict(saved['optimizer']);torch.set_rng_state(saved['rng'])
    assert torch.equal(saved['old_logprobs'],old) and torch.equal(saved['advantages'],adv) and all(torch.equal(a,b) for a,b in zip(saved['batch'],batch))
    resumed=step(restored,opt2);rng_b=torch.rand(4);assert continued==resumed and all(torch.equal(a,b) for a,b in zip(target,restored.parameters())) and torch.equal(rng_a,rng_b)
    state1=optimizer.state_dict();state2=opt2.state_dict()
    for key in state1['state']:
        for field in state1['state'][key]:assert torch.equal(state1['state'][key][field],state2['state'][key][field])
    report['restore']={'first_loss':first,'next_loss_uninterrupted':continued,'next_loss_restored':resumed,'parameters_optimizer_rng_exact':True,'checkpoint_sha256':hashlib.sha256(checkpoint.read_bytes()).hexdigest(),'scope':'Fixed synthetic batch, CPU deterministic state. No sampler, online rewards, DDP or full-training resumption.'}
    rejections=[]
    base=dict(new=old.clone().requires_grad_(),old=old,advantages=adv,mask=mask,group_ids=groups,method='cispo',normalization='token',group_size=2)
    bads={'old_requires_grad':{'old':old.clone().requires_grad_()},'adv_requires_grad':{'advantages':adv.clone().requires_grad_()},'mask_type':{'mask':mask.float()},'wrong_shape':{'old':old[:,:-1]},'empty_response':{'mask':torch.zeros_like(mask)},'incomplete_group':{'group_size':8},'unknown_method':{'method':'other'},'unknown_normalization':{'normalization':'batch'},'float_groups':{'group_ids':groups.float()},'nonfinite_advantage':{'advantages':adv*float('nan')},'ratio_overflow':{'new':old+1000}}
    for name,changes in bads.items():
        try:group_objective(**(base|changes))
        except ValueError as e:rejections.append({'case':name,'error':str(e)})
        else:raise AssertionError('accepted '+name)
    report.update(passed=True,torch=torch.__version__,device='cpu',counts=counts,contract_rejections=rejections,real_model_generated_responses=0,full_SFT_or_RL_runs=0,GPU_calls=0,scope='Random398976parameter original decoder; synthetic teacher controls; mathematical and continuation diagnostics only')
    data=(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode();(out/'results.json').write_bytes(data)
    provenance={'python':sys.version,'duration_seconds':time.perf_counter()-start,'result_sha256':hashlib.sha256(data).hexdigest(),'sources':{name:hashlib.sha256((L/name).read_bytes()).hexdigest() for name in ['check-model.py','toy_model.py','task_data.py']},'command':['python','-B','-X','utf8','check-model.py','--out',str(out)]}
    (out/'provenance.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:report[k] for k in ['passed','parameters','counts','scalar_autograd','padding','group_accumulation_max_gradient_error','restore']},ensure_ascii=False))
if __name__=='__main__':main()
