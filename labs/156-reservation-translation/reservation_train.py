"""CPU FP32 training, validation-only selection and exact same-runtime recovery."""
from pathlib import Path
import copy,hashlib,json,math,os,random,time
import torch
from reservation_io import Vocabulary,prompt,read_jsonl
from reservation_model import Translator,architecture,state_digest,token_loss
from reservation_infer import inputs_tensor,pad,load_bundle,translate
from reservation_score import score_dataset,summarize

HERE=Path(__file__).resolve().parent
SOURCE_FILES=['reservation_model.py','reservation_io.py','reservation_infer.py','reservation_train.py','reservation_score.py','protocol_contract.py','train_cli.py']

def file_hash(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def json_atomic(p,value):
    temp=p.with_name(p.name+'.tmp');temp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');os.replace(temp,p)
def torch_atomic(p,value):
    temp=p.with_name(p.name+'.tmp');torch.save(value,temp);os.replace(temp,p)
def normalized(x):return json.loads(json.dumps(x,ensure_ascii=False))
def lr_at(step,total,warmup,peak):
    if step<warmup:return peak*(step+1)/warmup
    return peak*.5*(1+math.cos(math.pi*(step-warmup)/max(1,total-warmup)))

def training_data(data,vocab):
    rows=read_jsonl(data/'train/inputs.jsonl');targets=read_jsonl(data/'train/targets.jsonl')
    by={(r['id'],r['instruction_lang']):r['reference'] for r in targets}
    if len(by)!=len(targets) or len({(r['id'],r['instruction_lang']) for r in rows})!=len(rows) or set(by)!={(r['id'],r['instruction_lang']) for r in rows}:raise ValueError('training identity mismatch')
    result=[]
    for row in rows:
        text=by[(row['id'],row['instruction_lang'])]
        if not isinstance(text,str) or not text.strip():raise ValueError('empty supervised target')
        result.append((vocab.encode(prompt(row),192),vocab.encode(text,128,bos=True)))
    if not result:raise ValueError('empty training set')
    return rows,result

class Sampler:
    def __init__(self,n,seed):
        self.n=n;self.rng=torch.Generator().manual_seed(seed);self.order=[];self.cursor=0;self.epoch=0
    def take(self,count):
        selected=[]
        while len(selected)<count:
            if self.cursor==len(self.order):
                self.order=torch.randperm(self.n,generator=self.rng).tolist();self.cursor=0;self.epoch+=1
            take=min(count-len(selected),len(self.order)-self.cursor)
            selected+=self.order[self.cursor:self.cursor+take];self.cursor+=take
        return selected
    def state(self):return {'order':self.order,'cursor':self.cursor,'epoch':self.epoch,'rng':self.rng.get_state()}
    def restore(self,s):
        if sorted(s['order'])!=list(range(self.n)) or type(s['cursor']) is not int or not 0<=s['cursor']<=self.n or type(s['epoch']) is not int or s['epoch']<1:raise ValueError('invalid sampler state')
        self.order=s['order'];self.cursor=s['cursor'];self.epoch=s['epoch'];self.rng.set_state(s['rng'])

@torch.no_grad()
def evaluate(model,vocab,inputs,truth,batch_size=8):
    if type(batch_size) is not int or batch_size<1 or not inputs:raise ValueError('invalid validation batch size or empty inputs')
    by={(t['id'],t['instruction_lang']):t for t in truth};keys=[(r['id'],r['instruction_lang']) for r in inputs]
    if len(set(keys))!=len(keys) or len(by)!=len(truth) or set(keys)!=set(by):raise ValueError('validation identity mismatch')
    truth=[by[k] for k in keys]
    previous=model.training;model.eval()
    try:
        totals=[];count=0;responses=[]
        for start in range(0,len(inputs),batch_size):
            batch=inputs[start:start+batch_size];target_rows=truth[start:start+batch_size]
            source=inputs_tensor(batch,vocab);target=pad([vocab.encode(t['reference'],128,bos=True) for t in target_rows])
            total,n=token_loss(model(source,target[:,:-1]),target[:,1:]);totals.append(float(total));count+=n
            responses.extend(translate(model,vocab,batch,127))
        graded=score_dataset(inputs,truth,responses)
        return {'loss':math.fsum(totals)/count,'tokens':count,'batch_size':batch_size,'batches':len(totals),'summary':summarize(graded),'responses':responses,
                'budget_exhausted':sum(r['generation_status']=='budget_exhausted' for r in responses)}
    finally:model.train(previous)

def validate_checkpoint(c,config,model):
    if c.get('format')!='reservation-checkpoint-1' or c.get('config')!=config:raise ValueError('checkpoint configuration/source/data/runtime mismatch')
    step=c['step']
    if type(step) is not int or not 0<=step<=config['total_steps'] or len(c['history'])!=step:raise ValueError('checkpoint step/history mismatch')
    if [r['step'] for r in c['history']]!=list(range(1,step+1)):raise ValueError('invalid history sequence')
    if state_digest(c['model'])!=c['model_digest'] or state_digest(c['best_state'])!=c['best_digest']:raise ValueError('checkpoint tensor digest mismatch')
    if not 0<=c['best_step']<=step or not c['validations'] or c['best_step'] not in [v['step'] for v in c['validations']]:raise ValueError('invalid validation selection')
    for state in [c['model'],c['best_state']]:
        reference=model.state_dict()
        if set(state)!=set(reference):raise ValueError('parameter keys changed')
        for name,tensor in state.items():
            if tensor.shape!=reference[name].shape or tensor.dtype!=reference[name].dtype or not bool(torch.isfinite(tensor).all()):raise ValueError('invalid model tensor')
    groups=c['optimizer']['param_groups']
    if len(groups)!=1 or len(groups[0]['params'])!=len(list(model.parameters())):raise ValueError('optimizer parameter mismatch')
    if step:
        states=c['optimizer']['state']
        if len(states)!=len(list(model.parameters())):raise ValueError('missing Adam moments')
        for index,parameter in zip(groups[0]['params'],model.parameters()):
            item=states[index]
            if float(item['step'])!=step:raise ValueError('Adam step mismatch')
            for name in ['exp_avg','exp_avg_sq']:
                if item[name].shape!=parameter.shape or not bool(torch.isfinite(item[name]).all()):raise ValueError('invalid Adam moment')
        if groups[0]['lr']!=lr_at(step-1,config['total_steps'],config['warmup'],config['learning_rate']):raise ValueError('scheduler state mismatch')
    if c['scheduler_step']!=step:raise ValueError('scheduler cursor mismatch')
    if not isinstance(c['torch_rng'],torch.Tensor) or c['torch_rng'].dtype!=torch.uint8 or c['torch_rng'].shape!=torch.get_rng_state().shape:raise ValueError('invalid Torch RNG state')

def run_training(args):
    started=time.perf_counter();data=Path(args.data).resolve();vocab_path=Path(args.vocabulary).resolve();out=Path(args.out).resolve()
    if args.mode not in {'teacher','sft','doff','don'} or args.steps<1 or args.batch_size<1 or args.microbatch<1 or args.threads<1 or args.warmup<1 or args.eval_batch_size<1 or not 0<args.until<=args.steps:raise ValueError('invalid run budget')
    if not 1<=args.rollout_tokens<=127:raise ValueError('invalid rollout budget')
    torch.set_num_threads(args.threads);torch.use_deterministic_algorithms(True);torch.manual_seed(args.seed);random.seed(args.seed)
    vocab_file=json.loads(vocab_path.read_text('utf8'));vocab=Vocabulary(vocab_file['tokens'])
    for path,digest in vocab_file['training_files'].items():
        if file_hash(data/path)!=digest:raise ValueError('vocabulary is not from this training split')
    train_rows,train=training_data(data,vocab)
    validation_inputs=read_jsonl(data/'validation/inputs.jsonl');validation_truth=read_jsonl(data/'validation/truth.jsonl')
    by={(t['id'],t['instruction_lang']):t for t in validation_truth}
    if len(by)!=len(validation_truth) or set(by)!={(r['id'],r['instruction_lang']) for r in validation_inputs}:raise ValueError('validation identity mismatch')
    validation_truth=[by[(r['id'],r['instruction_lang'])] for r in validation_inputs]
    model=Translator(architecture('teacher' if args.mode=='teacher' else 'student',len(vocab.tokens)))
    initial_digest=state_digest(model.state_dict());teacher=None;teacher_info=None
    if args.mode in {'doff','don'}:
        if not args.teacher:raise ValueError('distillation requires a frozen neural teacher')
        with torch.random.fork_rng(devices=[]):teacher,teacher_vocab,teacher_info=load_bundle(args.teacher)
        if teacher_vocab.tokens!=vocab.tokens or teacher.config['kind']!='teacher':raise ValueError('teacher vocabulary/architecture mismatch')
        if teacher_info['validation_joint_rate']<.9 and not args.diagnostic_teacher:raise ValueError('teacher fails preregistered 90% validation gate; diagnostic override required')
        if args.diagnostic_teacher and args.steps>12:raise ValueError('weak teacher override only permits up to12 diagnostic updates')
        teacher.requires_grad_(False);teacher.eval()
    elif args.teacher or args.diagnostic_teacher:raise ValueError('teacher options only for distillation')
    config={'mode':args.mode,'architecture':model.config,'seed':args.seed,'total_steps':args.steps,'batch_size':args.batch_size,'microbatch':args.microbatch,
            'threads':args.threads,'torch_version':str(torch.__version__),'device':'cpu','dtype':'float32','deterministic':True,
            'learning_rate':3e-4,'warmup':min(args.warmup,args.steps),'clip_norm':1.,'weight_decay':.01,'validation_every':args.eval_every,'validation_batch_size':args.eval_batch_size,
            'rollout_tokens':args.rollout_tokens,'validation_tokens':127,'diagnostic_teacher':args.diagnostic_teacher,'teacher_gate':.9,
            'teacher_sha256':file_hash(args.teacher) if teacher else None,'initial_digest':initial_digest,
            'files':{p:file_hash(data/p) for p in ['train/inputs.jsonl','train/targets.jsonl','validation/inputs.jsonl','validation/truth.jsonl']},
            'vocabulary_sha256':file_hash(vocab_path),'sources':{p:file_hash(HERE/p) for p in SOURCE_FILES}}
    if args.eval_every<1:raise ValueError('positive validation interval required')
    optimizer=torch.optim.AdamW(model.parameters(),lr=config['learning_rate'],weight_decay=config['weight_decay'],foreach=False)
    sampler=Sampler(len(train),args.seed+101);rollout_rng=torch.Generator().manual_seed(args.seed+202)
    history=[];validations=[];step=0;best_state=None;best_key=None;best_step=0
    if args.resume:
        c=torch.load(out/'checkpoint.pt',map_location='cpu',weights_only=True);validate_checkpoint(c,config,model)
        if c['step']>args.until:raise ValueError('cannot resume backwards')
        model.load_state_dict(c['model']);optimizer.load_state_dict(c['optimizer']);sampler.restore(c['sampler'])
        torch.set_rng_state(c['torch_rng']);rollout_rng.set_state(c['rollout_rng']);random.setstate(c['python_rng'])
        history=c['history'];validations=c['validations'];step=c['step'];best_state=c['best_state'];best_step=c['best_step'];best_key=c['best_key']
        model.calls.update(c['model_calls'])
        if teacher:teacher.calls.update(c['teacher_calls'])
        for filename,rows in [('history.json',history),('validation.json',validations)]:
            disk=json.loads((out/filename).read_text('utf8'))
            if disk!=normalized(rows[:len(disk)]):raise ValueError('divergent or ahead-of-checkpoint journal')
            json_atomic(out/filename,rows)  # replay committed checkpoint suffix, if a write was interrupted
    else:
        out.mkdir(parents=True,exist_ok=False);json_atomic(out/'config.json',config)
    def validation():
        nonlocal best_state,best_key,best_step
        result=evaluate(model,vocab,validation_inputs,validation_truth,args.eval_batch_size);result['step']=step;validations.append(result)
        key=[result['summary']['joint_rate'],-result['loss']]
        if best_key is None or key>best_key:
            best_key=key;best_step=step;best_state=copy.deepcopy(model.state_dict())
    if not validations:validation()
    start_step=step
    def checkpoint():
        state={'format':'reservation-checkpoint-1','config':config,'step':step,'model':model.state_dict(),'model_digest':state_digest(model.state_dict()),
               'optimizer':optimizer.state_dict(),'scheduler_step':step,'sampler':sampler.state(),'torch_rng':torch.get_rng_state(),
               'rollout_rng':rollout_rng.get_state(),'python_rng':random.getstate(),'history':history,'validations':validations,
               'best_state':best_state,'best_digest':state_digest(best_state),'best_step':best_step,'best_key':best_key,
               'model_calls':dict(model.calls),'teacher_calls':dict(teacher.calls) if teacher else {}}
        torch_atomic(out/'checkpoint.pt',state);json_atomic(out/'history.json',history);json_atomic(out/'validation.json',validations)
    while step<args.until:
        indices=sampler.take(args.batch_size);source=pad([train[i][0] for i in indices]);model.train()
        if teacher:
            policy=teacher if args.mode=='doff' else model
            target,ended=policy.generate(source,args.rollout_tokens,sample=args.mode=='don',generator=rollout_rng)
        else:
            target=pad([train[i][1] for i in indices]);ended=None
        denominator=int(target[:,1:].ne(0).sum())
        if denominator==0:raise ValueError('zero global effective targets')
        lr=lr_at(step,args.steps,config['warmup'],config['learning_rate'])
        for group in optimizer.param_groups:group['lr']=lr
        optimizer.zero_grad(set_to_none=True);total_value=0.;microbatches=0
        for start in range(0,len(indices),args.microbatch):
            x=source[start:start+args.microbatch];y=target[start:start+args.microbatch]
            logits=model(x,y[:,:-1]);teacher_logits=None
            if teacher:
                with torch.no_grad():teacher_logits=teacher(x,y[:,:-1])
            total,count=token_loss(logits,y[:,1:],teacher_logits);(total/denominator).backward()
            total_value+=float(total.detach());microbatches+=1
        norm=torch.nn.utils.clip_grad_norm_(model.parameters(),config['clip_norm'],error_if_nonfinite=True)
        optimizer.step();step+=1
        history.append({'step':step,'indices':indices,'loss':total_value/denominator,'valid_tokens':denominator,'lr':lr,'grad_norm':float(norm),
                        'microbatches':microbatches,'backward_calls':microbatches,'prefix_policy':'teacher_greedy' if args.mode=='doff' else 'student_sample' if args.mode=='don' else 'reference',
                        'rollout_ids':target.tolist() if teacher else None,'rollout_eos_rows':int(ended.sum()) if ended is not None else None})
        if step%args.eval_every==0 or step==args.steps:validation()
        checkpoint()
    if step==0:checkpoint()
    if teacher and state_digest(teacher.state_dict())!=teacher_info['state_digest']:raise AssertionError('frozen teacher changed')
    selected=next(v for v in validations if v['step']==best_step)
    bundle={'format':'reservation-neural-1','architecture':model.config,'vocabulary':vocab.tokens,'state':best_state,'state_digest':state_digest(best_state),
            'selected_step':best_step,'completed_steps':step,'validation_joint_rate':selected['summary']['joint_rate'],
            'validation_loss':selected['loss'],'training_signature':config,'teacher_prerequisite_met':selected['summary']['joint_rate']>=.9 if args.mode=='teacher' else None}
    torch_atomic(out/'model.pt',bundle)
    report={'mode':args.mode,'completed_steps':step,'updates_this_process':step-start_step,'backward_calls_this_process':sum(h['backward_calls'] for h in history[start_step:]),
            'parameters':sum(p.numel() for p in model.parameters()),'initial_digest':initial_digest,'final_digest':state_digest(model.state_dict()),
            'selected_step':best_step,'selected_digest':bundle['state_digest'],'selected_validation_joint':bundle['validation_joint_rate'],
            'selected_validation_loss':bundle['validation_loss'],'teacher_frozen':True if teacher else None,'teacher_gate_met':teacher_info['validation_joint_rate']>=.9 if teacher else None,
            'model_calls_cumulative':dict(model.calls),'teacher_calls_cumulative':dict(teacher.calls) if teacher else {},'seconds_this_process':time.perf_counter()-started,
            'checkpoint_sha256':file_hash(out/'checkpoint.pt'),'model_sha256':file_hash(out/'model.pt'),'scope':'bounded CPU run; diagnostic updates are not full training'}
    report_path=out/f'process-{start_step:04d}-{step:04d}.json'
    if report_path.exists():raise ValueError('process report already exists')
    json_atomic(report_path,report);print(json.dumps(report));return report
