"""Fusion SFT with input-only candidate features and validation-only selection."""
from pathlib import Path
import copy,json,random,time
import torch
from reservation_io import Vocabulary,read_jsonl
from reservation_candidates import align_candidates
from reservation_fusion_io import encode_fusion
from reservation_fusion import FusionTranslator,fusion_architecture,fusion_translate
from reservation_model import state_digest,token_loss
from reservation_infer import pad
from reservation_score import score_dataset,summarize
from reservation_train import Sampler,lr_at,file_hash,json_atomic,torch_atomic,normalized,validate_checkpoint

HERE=Path(__file__).resolve().parent
SOURCES=['reservation_fusion_train.py','fusion_train_cli.py','reservation_fusion.py','reservation_fusion_io.py','reservation_candidates.py',
         'reservation_model.py','reservation_io.py','reservation_infer.py','reservation_score.py','reservation_train.py','protocol_contract.py']

@torch.no_grad()
def evaluate_fusion(model,vocab,inputs,candidates,truth,batch_size):
    by={(t['id'],t['instruction_lang']):t for t in truth};keys=[(r['id'],r['instruction_lang']) for r in inputs]
    if len(by)!=len(truth) or len(set(keys))!=len(keys) or set(by)!=set(keys) or not keys or batch_size<1:raise ValueError('fusion validation identity/batch contract')
    truth=[by[k] for k in keys];candidates=align_candidates(inputs,candidates)
    previous=model.training;model.eval();total=0.;count=0;responses=[]
    try:
        for start in range(0,len(inputs),batch_size):
            x=inputs[start:start+batch_size];c=candidates[start:start+batch_size];t=truth[start:start+batch_size]
            source=pad(encode_fusion(x,c,vocab,model.config['input_limit']));target=pad([vocab.encode(y['reference'],128,bos=True) for y in t])
            loss,n=token_loss(model(source,target[:,:-1]),target[:,1:]);total+=float(loss);count+=n
            responses.extend(fusion_translate(model,vocab,x,c))
        return {'loss':total/count,'tokens':count,'summary':summarize(score_dataset(inputs,truth,responses)),'responses':responses,
                'budget_exhausted':sum(r['generation_status']=='budget_exhausted' for r in responses)}
    finally:model.train(previous)

def train_fusion(args):
    started=time.perf_counter();data=Path(args.data);out=Path(args.out);vocab_path=Path(args.vocabulary)
    if not 0<args.until<=args.steps or min(args.batch_size,args.microbatch,args.threads,args.eval_every,args.eval_batch_size,args.warmup)<1:raise ValueError('invalid fusion run budget')
    torch.set_num_threads(args.threads);torch.use_deterministic_algorithms(True);torch.manual_seed(args.seed);random.seed(args.seed)
    raw_vocab=json.loads(vocab_path.read_text('utf8'));vocab=Vocabulary(raw_vocab['tokens'])
    for rel,digest in raw_vocab['training_files'].items():
        if file_hash(data/rel)!=digest:raise ValueError('fusion vocabulary must match training material')
    x=read_jsonl(data/'train/inputs.jsonl');targets=read_jsonl(data/'train/targets.jsonl');by={(t['id'],t['instruction_lang']):t['reference'] for t in targets}
    keys=[(r['id'],r['instruction_lang']) for r in x]
    if not keys or len(set(keys))!=len(keys) or len(by)!=len(targets) or set(by)!=set(keys):raise ValueError('fusion training target identity mismatch')
    train_candidates=align_candidates(x,read_jsonl(args.train_candidates));vx=read_jsonl(data/'validation/inputs.jsonl');vt=read_jsonl(data/'validation/truth.jsonl')
    vc=align_candidates(vx,read_jsonl(args.validation_candidates))
    if any(r['origin']!=args.origin for r in train_candidates+vc):raise ValueError('fusion candidate origin mismatch')
    model=FusionTranslator(fusion_architecture(len(vocab.tokens),args.seed+4096))
    encoded=encode_fusion(x,train_candidates,vocab,model.config['input_limit']);train=[]
    for k,s in zip(keys,encoded):
        if not isinstance(by[k],str) or not by[k].strip():raise ValueError('empty supervised fusion target')
        train.append((s,vocab.encode(by[k],128,bos=True)))
    # Fail before creating a run if any validation input exceeds the fixed fusion budget.
    encode_fusion(vx,vc,vocab,model.config['input_limit'])
    config={'mode':'fusion','origin':args.origin,'architecture':model.config,'seed':args.seed,'total_steps':args.steps,'batch_size':args.batch_size,'microbatch':args.microbatch,
            'threads':args.threads,'torch_version':str(torch.__version__),'device':'cpu','dtype':'float32','learning_rate':3e-4,'warmup':min(args.warmup,args.steps),
            'weight_decay':.01,'clip_norm':1.,'validation_every':args.eval_every,'validation_batch_size':args.eval_batch_size,'validation_tokens':127,
            'common_initial_digest':model.common_initial_digest,'initial_digest':state_digest(model.state_dict()),'vocabulary_sha256':file_hash(vocab_path),
            'files':{p:file_hash(data/p) for p in ['train/inputs.jsonl','train/targets.jsonl','validation/inputs.jsonl','validation/truth.jsonl']},
            'candidates':{'train':file_hash(args.train_candidates),'validation':file_hash(args.validation_candidates)},'sources':{p:file_hash(HERE/p) for p in SOURCES}}
    optimizer=torch.optim.AdamW(model.parameters(),lr=config['learning_rate'],weight_decay=config['weight_decay'],foreach=False)
    sampler=Sampler(len(train),args.seed+101);history=[];validations=[];step=0;best_state=None;best_key=None;best_step=0
    if args.resume:
        c=torch.load(out/'checkpoint.pt',map_location='cpu',weights_only=True);validate_checkpoint(c,config,model)
        if c['step']>args.until:raise ValueError('cannot resume fusion backwards')
        model.load_state_dict(c['model']);optimizer.load_state_dict(c['optimizer']);sampler.restore(c['sampler']);torch.set_rng_state(c['torch_rng']);random.setstate(c['python_rng'])
        history=c['history'];validations=c['validations'];step=c['step'];best_state=c['best_state'];best_key=c['best_key'];best_step=c['best_step'];model.calls.update(c['model_calls'])
        for name,rows in [('history.json',history),('validation.json',validations)]:
            disk=json.loads((out/name).read_text('utf8'))
            if disk!=normalized(rows[:len(disk)]):raise ValueError('fusion journal diverges from committed checkpoint')
            json_atomic(out/name,rows)
    else:out.mkdir(parents=True,exist_ok=False);json_atomic(out/'config.json',config)
    def validate():
        nonlocal best_state,best_key,best_step
        result=evaluate_fusion(model,vocab,vx,vc,vt,args.eval_batch_size);result['step']=step;validations.append(result)
        key=[result['summary']['joint_rate'],-result['loss']]
        if best_key is None or key>best_key:best_key=key;best_step=step;best_state=copy.deepcopy(model.state_dict())
    if not validations:validate()
    first_step=step
    def checkpoint():
        state={'format':'reservation-checkpoint-1','config':config,'step':step,'model':model.state_dict(),'model_digest':state_digest(model.state_dict()),
               'optimizer':optimizer.state_dict(),'scheduler_step':step,'sampler':sampler.state(),'torch_rng':torch.get_rng_state(),'python_rng':random.getstate(),
               'history':history,'validations':validations,'best_state':best_state,'best_digest':state_digest(best_state),'best_step':best_step,'best_key':best_key,
               'model_calls':dict(model.calls),'teacher_calls':{}}
        torch_atomic(out/'checkpoint.pt',state);json_atomic(out/'history.json',history);json_atomic(out/'validation.json',validations)
    while step<args.until:
        indices=sampler.take(args.batch_size);source=pad([train[i][0] for i in indices]);target=pad([train[i][1] for i in indices]);denominator=int(target[:,1:].ne(0).sum())
        if not denominator:raise ValueError('fusion has no valid target tokens')
        lr=lr_at(step,args.steps,config['warmup'],config['learning_rate'])
        for group in optimizer.param_groups:group['lr']=lr
        model.train();optimizer.zero_grad(set_to_none=True);total_value=0.;backward_calls=0
        for begin in range(0,len(indices),args.microbatch):
            sx=source[begin:begin+args.microbatch];sy=target[begin:begin+args.microbatch]
            loss,_=token_loss(model(sx,sy[:,:-1]),sy[:,1:]);(loss/denominator).backward();total_value+=float(loss.detach());backward_calls+=1
        norm=torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True);optimizer.step();step+=1
        history.append({'step':step,'indices':indices,'input_lengths':[len(train[i][0]) for i in indices],'valid_tokens':denominator,'loss':total_value/denominator,
                        'lr':lr,'grad_norm':float(norm),'backward_calls':backward_calls,'candidate_origin':args.origin})
        if step%args.eval_every==0 or step==args.steps:validate()
        checkpoint()
    selected=next(v for v in validations if v['step']==best_step)
    bundle={'format':'reservation-fusion-1','architecture':model.config,'vocabulary':vocab.tokens,'state':best_state,'state_digest':state_digest(best_state),
            'selected_step':best_step,'completed_steps':step,'validation_joint_rate':selected['summary']['joint_rate'],'validation_loss':selected['loss'],
            'training_signature':config,'common_initial_digest':config['common_initial_digest']}
    torch_atomic(out/'model.pt',bundle)
    report={'completed_steps':step,'updates_this_process':step-first_step,'backward_calls_this_process':sum(r['backward_calls'] for r in history[first_step:]),
            'parameters':sum(p.numel() for p in model.parameters()),'common_initial_digest':config['common_initial_digest'],'final_digest':state_digest(model.state_dict()),
            'selected_step':best_step,'selected_joint_rate':bundle['validation_joint_rate'],'selected_loss':bundle['validation_loss'],'model_calls_cumulative':dict(model.calls),
            'seconds_this_process':time.perf_counter()-started,'candidate_generation_included':False,'candidate_files':config['candidates'],
            'checkpoint_sha256':file_hash(out/'checkpoint.pt'),'model_sha256':file_hash(out/'model.pt'),'scope':'original bounded fusion run; candidate provider costs reported separately'}
    path=out/f'process-{first_step:04d}-{step:04d}.json'
    if path.exists():raise ValueError('fusion process report exists')
    json_atomic(path,report);print(json.dumps(report));return report
