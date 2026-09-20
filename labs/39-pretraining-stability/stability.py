"""Actual bounded CPU language-model training with audited updates and branches.

Two existing model interfaces remain unchanged. No downloads, API or GPU.
Default: no writes. An optional output must be a new directory.
"""
from __future__ import annotations
import argparse
from contextlib import contextmanager
import copy
import csv
from dataclasses import asdict
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import platform
import random
import sys

import torch
from torch import nn
from torch.nn import functional as F

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SOURCES={
    'lab28':('labs/28-transformer-block/decoder.py','446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1'),
    'lab32':('labs/32-training-upgrade/training_upgrade.py','58e22a4a699bdf60017322d576499c679c8c408d8b7a82b003744e334d52d43e'),
}
PAD,UNK,BOS,EOS=range(4)
IGNORE=-100
SCHEMA='lab39-update-v1'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def object_hash(obj):return hashlib.sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def load_source(name):
    relative,digest=SOURCES[name];path=ROOT/relative
    if not path.is_file() or sha(path)!=digest:raise ValueError(f'固定依赖来源不匹配：{relative}')
    module_name='lab39_fixed_'+name
    if module_name in sys.modules:return sys.modules[module_name]
    spec=importlib.util.spec_from_file_location(module_name,path)
    module=importlib.util.module_from_spec(spec);sys.modules[module_name]=module
    previous=sys.dont_write_bytecode;sys.dont_write_bytecode=True
    try:spec.loader.exec_module(module)
    finally:sys.dont_write_bytecode=previous
    return module


old=load_source('lab28');portable=load_source('lab32')
tree=portable.cpu_tree
equal=portable.equal
tensor_hash=portable.tensor_hash


def materials():
    data=json.loads((HERE/'data.json').read_text(encoding='utf8'))
    plan=json.loads((HERE/'plan.json').read_text(encoding='utf8'))
    docs=data['documents'];ids=[d['id'] for d in docs]
    if len(set(ids))!=len(ids):raise ValueError('文档ID重复')
    if any(d['domain'] not in ['old','new'] or d['split'] not in ['train','development'] or not isinstance(d['text'],str) or not d['text'] for d in docs):
        raise ValueError('领域、划分或正文错误')
    for domain in ['old','new']:
        for split in ['train','development']:
            if not any(d['domain']==domain and d['split']==split for d in docs):raise ValueError('每域需要train和development文档')
    vocab=['<pad>','<unk>','<bos>','<eos>']+sorted({c for d in docs if d['split']=='train' for c in d['text']})
    lookup={c:i for i,c in enumerate(vocab)};rows={};unknown=[]
    for d in docs:
        sequence=[BOS]+[lookup.get(c,UNK) for c in d['text']]+[EOS]
        unknown.extend(dict(document=d['id'],offset=i,character=c) for i,c in enumerate(d['text']) if c not in lookup)
        group=rows.setdefault(d['domain']+'_'+d['split'],[])
        for j in range(1,len(sequence)):
            start=max(0,j-plan['context']);history=sequence[start:j]
            group.append(dict(document=d['id'],target_position=j,inputs=history,positions=list(range(len(history))),target=sequence[j]))
    identity=dict(data_sha256=sha(HERE/'data.json'),plan_sha256=sha(HERE/'plan.json'),
                  script_sha256=sha(__file__),vocabulary_sha256=object_hash(vocab),dependencies={k:v[1] for k,v in SOURCES.items()})
    return docs,plan,vocab,rows,unknown,identity


def collate(rows):
    if not rows or any(not r['inputs'] or len(r['inputs'])!=len(r['positions']) for r in rows):raise ValueError('需要非空、对齐的目标锚点')
    width=max(len(r['inputs']) for r in rows)
    ids=torch.full((len(rows),width),PAD,dtype=torch.long)
    positions=torch.zeros_like(ids);labels=torch.full_like(ids,IGNORE)
    for i,row in enumerate(rows):
        n=len(row['inputs']);ids[i,:n]=torch.tensor(row['inputs']);positions[i,:n]=torch.tensor(row['positions'])
        labels[i,n-1]=row['target']
    return ids,positions,labels


def loss_sum(logits,labels):
    if logits.ndim!=3 or labels.shape!=logits.shape[:-1] or labels.dtype!=torch.long:raise ValueError('需要[B,T,V] logits与[B,T] long标签')
    n=int((labels!=IGNORE).sum())
    if n==0:raise ValueError('没有有效目标')
    return F.cross_entropy(logits.flatten(0,1),labels.flatten(),ignore_index=IGNORE,reduction='sum'),n


class Model(nn.Module):
    def __init__(self,backend,vocabulary_size,plan):
        super().__init__();self.backend=backend
        common={k:plan[k] for k in ['width','heads','hidden','layers']}
        if backend=='lab28-float64':
            cfg=old.Config(vocab_size=vocabulary_size,context=plan['context'],**common)
            self.core=old.TinyDecoder(cfg)
        elif backend=='lab32-float32':
            cfg=portable.Config(history_limit=plan['context'],position_capacity=plan['context'],**common)
            self.core=portable.PortableDecoder(vocabulary_size,cfg)
        else:raise ValueError('后端仅支持lab28-float64与lab32-float32')
        self.source_config={k:v for k,v in asdict(cfg).items() if k in ['context','position_capacity','width','heads','hidden','layers','eps','tie_weights']}
        self.source_config['vocab_size']=vocabulary_size

    def forward(self,ids,positions):
        if ids.shape!=positions.shape:raise ValueError('输入和位置必须同shape')
        # Both adapters use per-anchor reset positions. PAD outputs are ignored.
        real=ids!=PAD
        wanted=torch.arange(ids.shape[1])[None,:].expand_as(ids)
        if torch.any(positions[real]!=wanted[real]):raise ValueError('本次实验只允许锚点内位置从0递增')
        return self.core(ids) if self.backend=='lab28-float64' else self.core(ids,positions)


class TargetStream:
    def __init__(self,size,seed):
        if type(size) is not int or size<1:raise ValueError('样本集合不能为空')
        self.size=size;self.rng=torch.Generator().manual_seed(seed)
        self.order=torch.randperm(size,generator=self.rng).tolist();self.cursor=0;self.epoch=0

    def take(self,n):
        if type(n) is not int or n<0:raise ValueError('目标数必须为非负整数')
        result=[]
        while len(result)<n:
            if self.cursor==self.size:
                self.order=torch.randperm(self.size,generator=self.rng).tolist();self.cursor=0;self.epoch+=1
            end=min(self.size,self.cursor+n-len(result));result.extend(self.order[self.cursor:end]);self.cursor=end
        return result

    def state(self):return tree(dict(size=self.size,order=self.order,cursor=self.cursor,epoch=self.epoch,rng=self.rng.get_state()))

    def restore(self,state):
        if state['size']!=self.size or sorted(state['order'])!=list(range(self.size)):raise ValueError('采样器材料大小/排列不匹配')
        if any(type(x) is not int for x in state['order']) or type(state['cursor']) is not int or not 0<=state['cursor']<=self.size:raise ValueError('采样游标错误')
        if type(state['epoch']) is not int or state['epoch']<0:raise ValueError('采样epoch错误')
        self.order=state['order'].copy();self.cursor=state['cursor'];self.epoch=state['epoch'];self.rng.set_state(state['rng'])


def schedule(step,total,warmup,stable_until,peak,end_ratio=.1):
    if any(type(x) is not int for x in [step,total,warmup,stable_until]) or not 1<=step<=total or not 1<=warmup<=stable_until<total:raise ValueError('调度步数不满足1<=warmup<=stable_until<total')
    if not math.isfinite(peak) or peak<=0 or not math.isfinite(end_ratio) or not 0<=end_ratio<=1:raise ValueError('学习率必须正有限、末端比例在[0,1]')
    if step<=warmup:return peak*step/warmup
    if step<=stable_until:return peak
    fraction=(step-stable_until)/(total-stable_until)
    return peak*(1-(1-end_ratio)*fraction)


def norm(values):
    values=[x.detach().double() for x in values if x is not None]
    return math.sqrt(math.fsum(float((x*x).sum()) for x in values))


def finite_tree(value):
    if isinstance(value,torch.Tensor):return bool(torch.isfinite(value).all())
    if isinstance(value,dict):return all(finite_tree(v) for v in value.values())
    if isinstance(value,(list,tuple)):return all(finite_tree(v) for v in value)
    if isinstance(value,float):return math.isfinite(value)
    return True


@contextmanager
def evaluating(model):
    flags=[(module,module.training) for module in model.modules()];rng=torch.get_rng_state().clone();py=random.getstate()
    model.eval()
    try:
        with torch.no_grad():yield
    finally:
        for module,flag in flags:module.training=flag
        torch.set_rng_state(rng);random.setstate(py)


def evaluate(model,rows):
    sums=[];known_sums=[];count=known=0
    with evaluating(model):
        for start in range(0,len(rows),64):
            ids,pos,labels=collate(rows[start:start+64]);z=model(ids,pos)
            valid=labels!=IGNORE;selected=z[valid];targets=labels[valid]
            losses=F.cross_entropy(selected,targets,reduction='none')
            sums.append(float(losses.sum()));count+=len(targets)
            keep=targets!=UNK;known_sums.append(float(losses[keep].sum()));known+=int(keep.sum())
    if count==0:raise ValueError('评价数据不能为空')
    total=math.fsum(sums);known_total=math.fsum(known_sums)
    return dict(targets=count,nll_sum=total,mean_nll=total/count,unknown_targets=count-known,
                unknown_fraction=(count-known)/count,known_targets=known,known_nll_sum=known_total,
                known_mean_nll=known_total/known if known else None)


def generate(model,vocab,prefix,limit=24):
    lookup={c:i for i,c in enumerate(vocab)}
    if any(c not in lookup for c in prefix):raise ValueError('生成前缀存在未知字符')
    ids=[BOS]+[lookup[c] for c in prefix];new=[];cropped=0
    with evaluating(model):
        for _ in range(limit):
            if len(ids)>32:cropped+=1
            x=torch.tensor([ids[-32:]],dtype=torch.long);pos=torch.arange(x.shape[1])[None,:]
            z=model(x,pos)[0,-1].clone();z[PAD]=z[BOS]=-torch.inf
            token=int(z.argmax());ids.append(token);new.append(token)
            if token==EOS:break
    return dict(prefix=prefix,text=prefix+''.join('〈未知〉' if i==UNK else vocab[i] for i in new if i!=EOS),
                new_ids=new,cropped_steps=cropped,greedy=True,scope='fixed prefix demonstration, not arithmetic accuracy')


class RejectedUpdate(RuntimeError):pass


class Trainer:
    def __init__(self,backend,stage='base',mixture='old',peak=None):
        self.docs,self.plan,self.vocab,self.rows,self.unknown,self.identity=materials()
        if stage not in ['stability','base','continuation'] or mixture not in ['old','new_only','replay']:raise ValueError('未知阶段或混合方案')
        self.backend,self.stage,self.mixture=backend,stage,mixture
        self.peak=self.plan['peak_lr'] if peak is None else peak
        schedule(1,**self.schedule_arguments())
        torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
        torch.manual_seed(self.plan['seed']);random.seed(self.plan['seed'])
        self.model=Model(backend,len(self.vocab),self.plan)
        self.optimizer=torch.optim.AdamW(self.model.parameters(),lr=self.peak,
            betas=(self.plan['beta1'],self.plan['beta2']),eps=self.plan['eps'],weight_decay=self.plan['weight_decay'],foreach=False)
        self.streams={domain:TargetStream(len(self.rows[domain+'_train']),self.plan[domain+'_stream_seed']) for domain in ['old','new']}
        self.step=0;self.history=[];self.evaluations=[];self.parent=None

    def schedule_arguments(self):
        c=self.plan[self.stage]
        return dict(total=c['steps'],warmup=c['warmup'],stable_until=c['stable_until'],peak=self.peak,end_ratio=self.plan['decay_end_ratio'])

    def evaluate(self):
        row=dict(step=self.step,**{key:evaluate(self.model,value) for key,value in self.rows.items()})
        self.evaluations.append(row);return row

    def checkpoint(self):
        if any(p.grad is not None for p in self.model.parameters()):raise ValueError('仅在清除梯度的完整更新边界保存')
        return tree(dict(schema=SCHEMA,backend=self.backend,stage=self.stage,mixture=self.mixture,peak=self.peak,
            plan=self.plan,identity=self.identity,vocabulary=self.vocab,step=self.step,parent=self.parent,
            model=self.model.state_dict(),optimizer=self.optimizer.state_dict(),streams={k:v.state() for k,v in self.streams.items()},
            torch_rng=torch.get_rng_state(),python_rng=random.getstate(),training=self.model.training,
            history=self.history,evaluations=self.evaluations,
            runtime=dict(python=platform.python_version(),torch=str(torch.__version__),device='cpu',dtype=str(next(self.model.parameters()).dtype))))

    def _load(self,state):
        self.model.load_state_dict(state['model']);self.optimizer.load_state_dict(state['optimizer'])
        for k,v in self.streams.items():v.restore(state['streams'][k])
        self.step=state['step'];self.history=copy.deepcopy(state['history']);self.evaluations=copy.deepcopy(state['evaluations']);self.parent=copy.deepcopy(state['parent'])
        self.model.train(state['training']);self.optimizer.zero_grad(set_to_none=True)
        torch.set_rng_state(state['torch_rng']);random.setstate(state['python_rng'])

    @classmethod
    def restore(cls,state):
        state=tree(state)
        if state.get('schema')!=SCHEMA:raise ValueError('不是完整Lab39检查点')
        obj=cls(state['backend'],state['stage'],state['mixture'],state['peak'])
        if obj.identity!=state['identity'] or obj.plan!=state['plan'] or obj.vocab!=state['vocabulary']:raise ValueError('来源/配置/词表不匹配')
        if obj.checkpoint()['runtime']!=state['runtime']:raise ValueError('精确恢复要求相同CPU数值环境')
        if type(state['step']) is not int or not 0<=state['step']<=obj.plan[obj.stage]['steps']:raise ValueError('检查点步数越界')
        if [r['step'] for r in state['history']]!=list(range(1,state['step']+1)):raise ValueError('history步数不连续')
        obj._load(state);return obj

    @classmethod
    def branch(cls,base_state,mixture):
        if base_state['stage']!='base' or base_state['step']!=base_state['plan']['base']['steps']:raise ValueError('必须从完整固定base阶段分叉')
        obj=cls(base_state['backend'],'continuation',mixture)
        if obj.identity!=base_state['identity']:raise ValueError('分叉来源不匹配')
        obj.model.load_state_dict(base_state['model']);obj.optimizer.load_state_dict(base_state['optimizer'])
        obj.parent=dict(stage='base',step=base_state['step'],model_tensor_sha256=tensor_hash(base_state['model']),optimizer_carried=True)
        # Both branches start NEW, identical domain streams and a NEW LR stage.
        torch.set_rng_state(base_state['torch_rng']);random.setstate(base_state['python_rng'])
        return obj

    def update(self,inject=None,microbatch=None):
        if self.step>=self.plan[self.stage]['steps']:raise ValueError('固定更新预算已耗尽')
        if inject not in [None,'loss_nan','gradient_inf','post_parameter_inf']:raise ValueError('未知故障注入')
        micro=self.plan['microbatch'] if microbatch is None else microbatch
        if type(micro) is not int or micro<1:raise ValueError('microbatch必须为正整数')
        before=self.checkpoint()  # Tiny-model transactional check, not a large-model prescription.
        parameters=list(self.model.parameters());old_params=[p.detach().clone() for p in parameters]
        try:
            candidates={k:v.take(self.plan['update_targets']) for k,v in self.streams.items()}
            if self.mixture=='old':selected=[('old',i) for i in candidates['old']]
            elif self.mixture=='new_only':selected=[('new',i) for i in candidates['new']]
            else:selected=[('new',i) for i in candidates['new'][:16]]+[('old',i) for i in candidates['old'][:16]]
            rows=[self.rows[d+'_train'][i] for d,i in selected];denom=len(rows)
            lr=schedule(self.step+1,**self.schedule_arguments())
            for group in self.optimizer.param_groups:group['lr']=lr
            self.model.train();self.optimizer.zero_grad(set_to_none=True)
            totals=[];counts=[]
            for offset in range(0,denom,micro):
                ids,pos,labels=collate(rows[offset:offset+micro]);total,n=loss_sum(self.model(ids,pos),labels)
                if inject=='loss_nan' and offset==0:total=total*float('nan')
                if not bool(torch.isfinite(total)):raise RejectedUpdate('non-finite loss before backward/optimizer.step')
                (total/denom).backward();totals.append(float(total.detach()));counts.append(n)
            if sum(counts)!=denom:raise RejectedUpdate('effective target denominator mismatch')
            if inject=='gradient_inf':parameters[0].grad.reshape(-1)[0]=torch.inf
            if not all(p.grad is None or bool(torch.isfinite(p.grad).all()) for p in parameters):raise RejectedUpdate('non-finite gradient before optimizer.step')
            before_norm=norm([p.grad for p in parameters])
            torch.nn.utils.clip_grad_norm_(parameters,self.plan['clip_norm'],error_if_nonfinite=True,foreach=False)
            after_norm=norm([p.grad for p in parameters])
            self.optimizer.step()
            if inject=='post_parameter_inf':
                with torch.no_grad():parameters[0].reshape(-1)[0]=torch.inf
            if not finite_tree(self.model.state_dict()) or not finite_tree(self.optimizer.state_dict()):
                raise RejectedUpdate('non-finite model/Adam state after optimizer.step; rolled back tiny-model snapshot')
            delta=norm([p.detach()-old_p for p,old_p in zip(parameters,old_params)]);base_norm=norm(old_params)
            self.optimizer.zero_grad(set_to_none=True);self.step+=1
            record=dict(step=self.step,valid_targets=denom,domain_targets={d:sum(x==d for x,_ in selected) for d in ['old','new']},
                candidate_indices=candidates,selected=[dict(domain=d,index=i,document=r['document'],target_position=r['target_position']) for (d,i),r in zip(selected,rows)],
                micro_counts=counts,nll_sum_before_update=math.fsum(totals),mean_nll_before_update=math.fsum(totals)/denom,
                learning_rate=lr,gradient_norm_before_clip=before_norm,gradient_norm_after_clip=after_norm,
                parameter_norm_before=base_norm,update_norm=delta,relative_update_norm=delta/base_norm if base_norm else None)
            self.history.append(record)
            if self.step%self.plan['eval_every']==0 or self.step==self.plan[self.stage]['steps']:self.evaluate()
            return record
        except Exception:
            self._load(before)
            raise

    def train_until(self,step):
        if type(step) is not int or not self.step<=step<=self.plan[self.stage]['steps']:raise ValueError('目标步数越界')
        if not self.evaluations:self.evaluate()
        while self.step<step:self.update()

    def report(self):
        return dict(backend=self.backend,stage=self.stage,mixture=self.mixture,peak_lr=self.peak,parent=self.parent,
            parameters=sum(p.numel() for p in self.model.parameters()),model_config=self.model.source_config,
            initial_evaluation=self.evaluations[0],last_evaluation=self.evaluations[-1],history=self.history,evaluations=self.evaluations,
            trained_target_presentations=sum(x['valid_targets'] for x in self.history),
            final_model_tensor_sha256=tensor_hash(self.model.state_dict()),
            generation=[generate(self.model,self.vocab,p,self.plan['generation_tokens']) for p in self.plan['generation_prefixes']])


def write_json(path,value):
    with Path(path).open('x',encoding='utf8',newline='\n') as f:json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')


def save_checkpoint(path,state):
    with Path(path).open('xb') as f:torch.save(state,f)


def load_checkpoint(path):return torch.load(Path(path),map_location='cpu',weights_only=True)


def run(output=None):
    if output is not None:
        output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    docs,plan,vocab,rows,unknown,identity=materials();records=[];saved=[]
    for backend in plan['backends']:
        for name,peak in [('reference',plan['peak_lr']),('stress',plan['stress_peak_lr'])]:
            trainer=Trainer(backend,'stability','old',peak);trainer.train_until(plan['stability']['steps'])
            record=trainer.report();record['run']=name;records.append(record)
            if output:
                filename=backend+'-stability-'+name+'.pt';save_checkpoint(output/filename,trainer.checkpoint());saved.append(filename)
        base=Trainer(backend);base.train_until(plan['base']['steps']);base_state=base.checkpoint()
        record=base.report();record['run']='base';records.append(record)
        if output:
            filename=backend+'-base.pt';save_checkpoint(output/filename,base_state);saved.append(filename)
        for mixture in ['new_only','replay']:
            trainer=Trainer.branch(base_state,mixture)
            trainer.train_until(plan['resume_after']);midpoint=trainer.checkpoint()
            if output:
                filename=backend+'-'+mixture+'-step23.pt';save_checkpoint(output/filename,midpoint);saved.append(filename)
                midpoint=load_checkpoint(output/filename)
            trainer.train_until(plan['continuation']['steps']);final=trainer.checkpoint()
            resumed=Trainer.restore(midpoint);resumed.train_until(plan['continuation']['steps'])
            if not equal(final,resumed.checkpoint()):raise AssertionError('continuous and resumed complete states differ')
            record=trainer.report();record['run']=mixture;record['resume_exact']=True;records.append(record)
            if output:
                filename=backend+'-'+mixture+'-last.pt';save_checkpoint(output/filename,final);saved.append(filename)
    report=dict(schema=SCHEMA,plan=plan,identity=identity,vocabulary=vocab,documents=docs,unknown_characters=unknown,
        data={key:dict(targets=len(value),unknown_targets=sum(x['target']==UNK for x in value),documents=sorted(set(x['document'] for x in value))) for key,value in rows.items()},
        environment=dict(python=platform.python_version(),torch=str(torch.__version__),device='cpu',threads=1),runs=records,
        checkpoint_files=saved,scope='actual tiny authored-domain training; fixed endpoints, no test/general-ability/GPU/long-context claim')
    if output:
        write_json(output/'report.json',report);write_json(output/'plan.json',plan);write_json(output/'vocabulary.json',vocab)
        fields=['backend','run','stage','step','valid_targets','mean_nll_before_update','learning_rate','gradient_norm_before_clip','gradient_norm_after_clip','parameter_norm_before','update_norm','relative_update_norm']
        with (output/'training.csv').open('x',encoding='utf8',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
            for r in records:
                for event in r['history']:writer.writerow({key:({**r,**event})[key] for key in fields})
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path);args=parser.parse_args()
    if args.output and args.output.exists():parser.error('输出目录已存在，拒绝覆盖，请指定新目录')
    r=run(args.output)
    print(json.dumps(dict(vocabulary=len(r['vocabulary']),data=r['data'],results=[dict(backend=x['backend'],run=x['run'],parameters=x['parameters'],
        old=x['last_evaluation']['old_development']['mean_nll'],new=x['last_evaluation']['new_development']['mean_nll'],
        last_training_loss=x['history'][-1]['mean_nll_before_update']) for x in r['runs']]),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
