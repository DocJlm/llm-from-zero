"""Original learnable index-card experiment; synthetic sequences, PyTorch CPU, no network."""
from __future__ import annotations
import argparse,copy,hashlib,json,math,platform,sys,time
from pathlib import Path
import torch

PREFIXES=[16,32,64,96,128]
def write_json(path,value):
    path.write_bytes((json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode())
def tensor_sha(value):
    return hashlib.sha256(value.detach().cpu().contiguous().numpy().tobytes()).hexdigest()

class Gate(torch.nn.Module):
    def __init__(self,dim=32,pool=4,dtype=torch.float32):
        super().__init__();self.pool=pool
        self.weight=torch.nn.Parameter(torch.zeros(dim,dim,dtype=dtype))
        self.position=torch.nn.Parameter(torch.zeros(pool,dim,dtype=dtype))
    def forward(self,keys,queries,lengths):
        b,t,d=keys.shape
        blocks=keys.reshape(b,t//self.pool,self.pool,d)
        logits=(keys@self.weight).reshape_as(blocks)+self.position
        cards=(logits.softmax(dim=2)*blocks).sum(dim=2)
        scores=(cards*queries[:,None,:]).sum(-1)/math.sqrt(d)
        valid=torch.arange(t//self.pool)[None,:]<(lengths[:,None]//self.pool)
        return scores.masked_fill(~valid,-1e9),valid

def teacher(keys,queries,lengths,pool=4):
    raw=(keys*queries[:,None,:]).sum(-1)/math.sqrt(keys.shape[-1])
    visible=torch.arange(keys.shape[1])[None,:]<lengths[:,None]
    raw=raw.masked_fill(~visible,-1e9)
    probability=raw.softmax(-1).detach()
    groups=probability.reshape(len(keys),-1,pool).sum(-1)
    return raw,probability,groups

def objective(scores,target):
    # Invalid groups have zero target mass. The finite mask avoids 0 * infinity.
    logs=scores.log_softmax(-1)
    terms=target*(target.clamp_min(torch.finfo(target.dtype).tiny).log()-logs)
    return terms.sum(-1).mean()

def generate():
    generator=torch.Generator().manual_seed(133)
    keys=torch.randn(512,128,32,generator=generator)
    targets=torch.stack([torch.randint(n,(512,),generator=generator) for n in PREFIXES],dim=1)
    noise=torch.randn(512,5,32,generator=generator)*.1
    queries=keys[torch.arange(512)[:,None],targets]+noise
    identity=torch.randperm(512,generator=torch.Generator().manual_seed(133))
    return {'keys':keys,'queries':queries,'targets':targets,'noise':noise,'train_ids':identity[:384],
            'validation_ids':identity[384:448],'test_ids':identity[448:]}

def get_batch(data,ids,flat_indices):
    seq=ids[flat_indices//5];query=flat_indices%5
    lengths=torch.tensor(PREFIXES)[query]
    return data['keys'][seq],data['queries'][seq,query],lengths

def evaluate(model,data,ids):
    keys,queries,lengths=get_batch(data,ids,torch.arange(len(ids)*5))
    with torch.no_grad():
        scores,valid=model(keys,queries,lengths);raw,prob,target=teacher(keys,queries,lengths)
        group_ids=torch.argsort(scores,dim=-1,descending=True,stable=True)[:,:2]
        selected=(group_ids[:,:,None]*4+torch.arange(4)).reshape(-1,8)
        true_top=torch.argsort(raw,dim=-1,descending=True,stable=True)[:,:8]
        recall=(selected[:,:,None]==true_top[:,None,:]).any(-1).float().mean(-1)
        mass=prob.gather(1,selected).sum(-1)
        kl=(target*(target.clamp_min(torch.finfo(target.dtype).tiny).log()-scores.log_softmax(-1))).sum(-1)
        assert (selected<lengths[:,None]).all() and torch.isfinite(kl).all()
        per_sequence=torch.stack([kl,recall,mass],dim=-1).reshape(len(ids),5,3).mean(1)
        return {'query_count':len(keys),'mean_KL':float(kl.mean()),'mean_top8_recall':float(recall.mean()),
                'mean_teacher_mass':float(mass.mean()),'selected_positions_per_query':8,
                'future_or_invalid_selected':0,'sequence_ids':ids.tolist(),
                'per_sequence_KL_recall_mass':per_sequence.tolist()}

def interval(rows,seed):
    values=torch.tensor(rows,dtype=torch.float64);g=torch.Generator().manual_seed(seed)
    sampled=torch.randint(len(values),(1000,len(values)),generator=g)
    means=values[sampled].mean(1)
    return {'resampling_unit':'whole sequence (all five query positions)','bootstrap_resamples':1000,'seed':seed,
      'percentile_95_KL_recall_mass':torch.quantile(means,torch.tensor([.025,.975],dtype=torch.float64),dim=0).T.tolist()}

def make_optimizer(model):
    return torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=0.0)

def step(model,optimizer,data,generator,number):
    sampled=torch.randint(1920,(16,),generator=generator)
    keys,queries,lengths=get_batch(data,data['train_ids'],sampled)
    scores,_=model(keys,queries,lengths);_,_,target=teacher(keys,queries,lengths)
    loss=objective(scores,target)
    optimizer.zero_grad(set_to_none=True);loss.backward()
    norm=torch.nn.utils.clip_grad_norm_(model.parameters(),1.0)
    lr=.001*min(number/32,1.0)
    for group in optimizer.param_groups:group['lr']=lr
    optimizer.step()
    assert math.isfinite(float(loss)) and math.isfinite(float(norm))
    return {'step':number,'KL_before_update':float(loss.detach()),'grad_norm_before_clip':float(norm),
            'lr':lr,'batch_index_sha256':tensor_sha(sampled)}

def finite_difference_check():
    g=torch.Generator().manual_seed(133)
    keys=torch.randn(2,8,4,generator=g,dtype=torch.float64)
    queries=torch.randn(2,4,generator=g,dtype=torch.float64);lengths=torch.tensor([4,8])
    model=Gate(dim=4,dtype=torch.float64)
    with torch.no_grad():
        model.weight.copy_(torch.randn(4,4,generator=g,dtype=torch.float64)*.1)
        model.position.copy_(torch.randn(4,4,generator=g,dtype=torch.float64)*.1)
    target=teacher(keys,queries,lengths)[2]
    loss=objective(model(keys,queries,lengths)[0],target)
    grads=torch.autograd.grad(loss,list(model.parameters()))
    rows=[]
    for parameter,gradient in zip(model.parameters(),grads):
        for flat in [0,3,7,15]:
            i,j=divmod(flat,4);original=float(parameter[i,j].detach());eps=1e-5
            with torch.no_grad():
                parameter[i,j]=original+eps;plus=float(objective(model(keys,queries,lengths)[0],target))
                parameter[i,j]=original-eps;minus=float(objective(model(keys,queries,lengths)[0],target))
                parameter[i,j]=original
            numeric=(plus-minus)/(2*eps);error=abs(numeric-float(gradient[i,j]))
            assert error<1e-8
            rows.append({'parameter':'weight' if parameter is model.weight else 'position','index':[i,j],
                         'autograd':float(gradient[i,j]),'central_difference':numeric,'absolute_error':error})
    return {'components':rows,'backward_calls':1,'optimizer_steps':0}

def train(out):
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    start=time.perf_counter();data=generate()
    sets=[set(data[k].tolist()) for k in ['train_ids','validation_ids','test_ids']]
    assert [len(s) for s in sets]==[384,64,64] and not (sets[0]&sets[1] or sets[0]&sets[2] or sets[1]&sets[2])
    datafile=out/'dataset.pt';torch.save(data,datafile)
    manifest={k:{'shape':list(v.shape),'dtype':str(v.dtype),'raw_tensor_sha256':tensor_sha(v)} for k,v in data.items()}
    write_json(out/'dataset-manifest.json',{'seed':133,'noise_std':.1,'prefix_lengths':PREFIXES,'tensors':manifest,
      'split_by_sequence_identity':True,'split_sizes':[384,64,64],'file_sha256':hashlib.sha256(datafile.read_bytes()).hexdigest()})
    gradient=finite_difference_check();write_json(out/'gradient-check.json',gradient)
    baseline=evaluate(Gate(),data,data['test_ids']);baseline['bootstrap']=interval(baseline['per_sequence_KL_recall_mass'],133)
    # Direct raw top8 retrieval has no group KL because its support is individual tokens.
    k,q,l=get_batch(data,data['test_ids'],torch.arange(320))
    raw,prob,_=teacher(k,q,l);top=torch.argsort(raw,descending=True,stable=True)[:,:8]
    direct={'top8_recall':1.0,'mean_teacher_mass':float(prob.gather(1,top).sum(-1).mean()),'selected_positions':8}
    reports=[];total_backwards=1;total_updates=0
    for seed in [133,134,135]:
        directory=out/f'seed-{seed}';directory.mkdir()
        model=Gate();optimizer=make_optimizer(model);rng=torch.Generator().manual_seed(seed)
        best=float('inf');best_step=None;best_state=None;validations=[];reference_resume=None
        with (directory/'training.jsonl').open('w',encoding='utf-8') as log:
            for number in range(1,1025):
                row=step(model,optimizer,data,rng,number);total_backwards+=1;total_updates+=1
                log.write(json.dumps(row)+'\n')
                if number==512:
                    checkpoint={'step':number,'seed':seed,'model':copy.deepcopy(model.state_dict()),
                      'optimizer':copy.deepcopy(optimizer.state_dict()),'sampling_rng':rng.get_state(),
                      'torch_rng':torch.get_rng_state(),'settings':{'pool':4,'dimension':32,'batch':16,'steps':1024}}
                    torch.save(checkpoint,directory/'resume-step512.pt')
                if number==513:
                    reference_resume={'row':row,'parameters':[p.detach().clone() for p in model.parameters()],
                      'optimizer':copy.deepcopy(optimizer.state_dict()),'sampling_rng':rng.get_state().clone()}
                if number%256==0:
                    val=evaluate(model,data,data['validation_ids'])
                    validations.append({'step':number,**{k:val[k] for k in ['mean_KL','mean_top8_recall','mean_teacher_mass']}})
                    if val['mean_KL']<best:
                        best=val['mean_KL'];best_step=number;best_state=copy.deepcopy(model.state_dict())
                    print(json.dumps({'seed':seed,'step':number,'validation_KL':val['mean_KL']}),flush=True)
        torch.save({'step':1024,'model':model.state_dict(),'optimizer':optimizer.state_dict(),
                    'sampling_rng':rng.get_state(),'torch_rng':torch.get_rng_state()},directory/'final-step1024.pt')
        torch.save({'selected_step':best_step,'validation_KL':best,'model':best_state},directory/'best-validation.pt')
        model.load_state_dict(best_state);test=evaluate(model,data,data['test_ids'])
        test['bootstrap']=interval(test['per_sequence_KL_recall_mass'],seed)
        # One update from a reloaded checkpoint, kept separate from the 1024-step training budget.
        checkpoint=torch.load(directory/'resume-step512.pt',weights_only=True)
        resumed=Gate();resumed.load_state_dict(checkpoint['model']);ropt=make_optimizer(resumed)
        ropt.load_state_dict(checkpoint['optimizer']);rrng=torch.Generator();rrng.set_state(checkpoint['sampling_rng'])
        torch.set_rng_state(checkpoint['torch_rng'])
        rrow=step(resumed,ropt,data,rrng,513);total_backwards+=1;total_updates+=1
        assert rrow==reference_resume['row'] and torch.equal(rrng.get_state(),reference_resume['sampling_rng'])
        assert all(torch.equal(a,b) for a,b in zip(resumed.parameters(),reference_resume['parameters']))
        ra=ropt.state_dict();rb=reference_resume['optimizer'];assert ra['param_groups']==rb['param_groups']
        for key,state in ra['state'].items():
            for name,value in state.items():
                assert torch.equal(value,rb['state'][key][name]) if isinstance(value,torch.Tensor) else value==rb['state'][key][name]
        report={'seed':seed,'parameter_count':sum(p.numel() for p in model.parameters()),'selected_step':best_step,
          'validation':validations,'test':test,'resume_step513_exact_parameters_optimizer_and_RNG':True,
          'training_updates':1024,'resume_verification_updates':1}
        assert report['parameter_count']==1152
        write_json(directory/'report.json',report);reports.append(report)
    assert total_backwards==3076 and total_updates==3075
    summary={'scope':'synthetic index-card gate learning; not language model training','dataset_sequences':512,
      'split_sizes':[384,64,64],'queries_per_sequence':5,'train_query_keys':1920,'validation_query_keys':320,'test_query_keys':320,
      'three_run_training_updates':3072,'training_query_presentations':49152,'extra_resume_query_presentations':48,
      'backward_calls_including_gradient_and_resume_checks':total_backwards,'optimizer_steps_including_resume_checks':total_updates,
      'parameter_count':1152,'uniform_pool_test':baseline,'direct_raw_top8_test':direct,
      'runs':reports,'GPU_calls':0,'language_model_calls':0,'network_calls':0,
      'torch_version':torch.__version__,'python':platform.python_version(),'elapsed_seconds':time.perf_counter()-start,
      'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    write_json(out/'summary.json',summary)
    print(json.dumps({'completed':True,'backwards':total_backwards,'optimizer_steps':total_updates,
      'selected_steps':[r['selected_step'] for r in reports],
      'test_KL':[r['test']['mean_KL'] for r in reports],
      'test_recall':[r['test']['mean_top8_recall'] for r in reports]}),flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    if not __debug__:parser.error('do not use -O')
    out=args.out.resolve()
    if out.exists():parser.error('output directory must not already exist')
    out.mkdir(parents=True,exist_ok=False);train(out)
if __name__=='__main__':main()
