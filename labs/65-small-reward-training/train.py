"""One fixed CPU warmup/RL run, or a continuation of its saved pending rollout."""
if not __debug__:
    raise RuntimeError("Lab65 requires normal Python; do not use -O/-OO/PYTHONOPTIMIZE.")

import argparse
import copy
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import platform
import random
import sys
import time
import traceback
import torch
from torch.nn import functional as F
import task as p

HERE,ROOT=p.HERE,p.ROOT
DECODER_PATH=ROOT/"labs/28-transformer-block/decoder.py"
DECODER_SHA="446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1"
SCHEMA="lab65-training-v1"

def load_decoder():
    p.require(p.sha(DECODER_PATH)==DECODER_SHA,"Trusted Lab28 decoder bytes")
    name="lab65_fixed_decoder";spec=importlib.util.spec_from_file_location(name,DECODER_PATH)
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module
    old=sys.dont_write_bytecode;sys.dont_write_bytecode=True
    try:spec.loader.exec_module(module)
    finally:sys.dont_write_bytecode=old
    return module

decoder=load_decoder()

def identity():
    fixed={"rl-training-course-design.md":"edfd46d7bab8f935013919a11eb722d240436113f6cfa2f6283ef7d93a82b87c",
           "rl-training-course-reuse-and-resume.md":"10ca90c0d2d5e0ccc8262fc0ff4b56c90872754fb695b2ef9425082e471ba127",
           "rl-training-course-fixture-draft.json":p.CFG_SHA,"rl-training-course-data-draft.json":p.DATA_SHA}
    for name,sha in fixed.items():p.require(p.sha(ROOT/"research/reading"/name)==sha,"Approved design: "+name)
    return {"sources":[p.file_identity(HERE/n) for n in ["task.py","train.py","config.json","data.json"]],
            "decoder":p.file_identity(DECODER_PATH),"approval":p.file_identity(ROOT/"research/reading/rl-training-course-root-approval.md"),
            "approved_design":{n:h for n,h in fixed.items()}}

def environment():
    return {"python":platform.python_version(),"torch":str(torch.__version__),"device":"cpu","dtype":"float64",
            "threads":torch.get_num_threads(),"deterministic":torch.are_deterministic_algorithms_enabled()}

def model_hash(weights):
    # Adapted from Lab54's sorted tensor identity; container bytes have a separate hash.
    digest=hashlib.sha256()
    for name in sorted(weights):
        t=weights[name].detach().contiguous().cpu()
        digest.update(json.dumps([name,str(t.dtype),list(t.shape)],separators=(",",":")).encode())
        digest.update(bytes(t.view(torch.uint8).flatten().tolist()))
    return digest.hexdigest()

def same(a,b):
    if isinstance(a,torch.Tensor):return isinstance(b,torch.Tensor) and a.dtype==b.dtype and a.shape==b.shape and torch.equal(a,b)
    if isinstance(a,dict):return isinstance(b,dict) and a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
    if isinstance(a,(list,tuple)):return type(a)is type(b) and len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return type(a)is type(b) and a==b

def save_json(path,value):
    with Path(path).open("x",encoding="utf-8",newline="\n") as f:json.dump(p.jsonable(value),f,ensure_ascii=False,indent=2,allow_nan=False);f.write("\n")

def save_pt(path,state):
    with Path(path).open("xb") as f:torch.save(state,f)

def load_pt(path):return torch.load(Path(path),map_location="cpu",weights_only=True)

class BatchStream:
    """Adapted from Lab30 lines176–211: independent generator, order and cursor."""
    def __init__(self,size,batch_size,seed):
        self.size,self.batch_size=size,batch_size
        self.generator=torch.Generator(device="cpu").manual_seed(seed)
        self.order=torch.randperm(size,generator=self.generator).tolist();self.cursor,self.epoch=0,0
    def next_indices(self):
        if self.cursor==self.size:
            self.order=torch.randperm(self.size,generator=self.generator).tolist();self.cursor=0;self.epoch+=1
        end=min(self.cursor+self.batch_size,self.size);result=self.order[self.cursor:end];self.cursor=end
        return result
    def state_dict(self):
        return {"size":self.size,"batch_size":self.batch_size,"order":self.order.copy(),"cursor":self.cursor,"epoch":self.epoch,"rng":self.generator.get_state().clone()}
    def load_state_dict(self,state):
        p.require(set(state)=={"size","batch_size","order","cursor","epoch","rng"},"Stream keys")
        p.require(state["size"]==self.size and state["batch_size"]==self.batch_size,"Stream dimensions")
        p.require(sorted(state["order"])==list(range(self.size)),"Stream permutation")
        p.require(type(state["cursor"])is int and 0<=state["cursor"]<=self.size and type(state["epoch"])is int and state["epoch"]>=0,"Stream cursor")
        self.order=state["order"].copy();self.cursor=state["cursor"];self.epoch=state["epoch"];self.generator.set_state(state["rng"])

class Sink:
    def __init__(self,path,mode):
        self.path=Path(path).resolve();p.require(self.path.is_relative_to(ROOT),"Output inside project")
        self.path.mkdir(parents=True,exist_ok=False);(self.path/"sources").mkdir()
        for name in ["task.py","train.py"]:
            with (self.path/"sources"/name).open("xb") as f:f.write((HERE/name).read_bytes())
        self.mode=mode;self.started=time.perf_counter();self.events=0;self.current="initialization"
        self.counts={"backward_started":0,"backward_completed":0,"optimizer_started":0,"optimizer_completed":0,
                     "sft_updates":0,"rl_updates":0,"rollout_batches":0,"rollout_responses":0,"rollout_tokens":0,"greedy_responses":0,"greedy_tokens":0,"scheduled_evaluations":0}
        save_json(self.path/"identity.json",identity())
        save_json(self.path/"execution-start.json",{"mode":mode,"utc":datetime.now(timezone.utc).isoformat(),"command":sys.argv})
    def event(self,kind,value):
        with (self.path/"events.jsonl").open("a",encoding="utf-8",newline="\n") as f:
            f.write(json.dumps(p.jsonable({"event":self.events+1,"kind":kind,"value":value}),ensure_ascii=False,allow_nan=False)+"\n")
        self.events+=1
    def execution(self):
        return {"mode":self.mode,"current":self.current,"counts":self.counts.copy(),"events":self.events,"elapsed_seconds":time.perf_counter()-self.started,"environment":environment()}

def optimizer(model,cfg):
    return torch.optim.AdamW(model.parameters(),lr=cfg["learning_rate"],betas=tuple(cfg["betas"]),eps=cfg["epsilon"],weight_decay=cfg["weight_decay"],foreach=False)

def greedy(model,rows,vocabulary,sink):
    result=[];flag=model.training;model.eval()
    try:
        with torch.no_grad():
            for row in rows:
                prefix=row["prompt_ids"].copy();tokens=[]
                for _ in range(3):
                    token=int(model(torch.tensor([prefix],dtype=torch.long))[0,-1].argmax())
                    tokens.append(token);prefix.append(token)
                    if token==p.EOS:break
                stop="eos" if tokens[-1]==p.EOS else "length_limit"
                item={"id":row["id"],"knowledge_group":row["knowledge_group"],"task":row["task"],"prompt":row["prompt"],
                      "gold":row["answer"],"tokens":tokens,"symbols":[vocabulary[t] for t in tokens],"stop_reason":stop,
                      "grade":p.grade(row,tokens,stop,vocabulary)}
                result.append(item);sink.counts["greedy_responses"]+=1;sink.counts["greedy_tokens"]+=len(tokens)
    finally:model.train(flag)
    return result

class Trainer:
    def __init__(self,sink):
        self.sink=sink;self.cfg,self.rows=p.load_inputs();self.identity=identity()
        random.seed(self.cfg["seeds"]["initialization"]);decoder.configure_cpu(self.cfg["seeds"]["initialization"])
        p.require(platform.python_version().startswith("3.12.") and str(torch.__version__)=="2.8.0+cpu","Fixed CPU Python3.12/PyTorch2.8.0+cpu")
        self.model_config={k:self.cfg["model"][k] for k in ["vocab_size","context","width","heads","hidden","layers","eps","tie_weights"]}
        self.actor=decoder.TinyDecoder(decoder.Config(**self.model_config));p.require(sum(x.numel() for x in self.actor.parameters())==27392,"Parameter count")
        self.train_rows=[r for r in self.rows if r["split"]=="train"]
        self.val_rows=[r for r in self.rows if r["split"]=="validation"]
        self.rl_rows=[r for r in self.train_rows if r["task"]=="equation"]
        self.sft_stream=BatchStream(54,6,self.cfg["seeds"]["sft_shuffle"])
        self.rl_stream=BatchStream(48,4,self.cfg["seeds"]["rl_shuffle"])
        self.sample_rng=torch.Generator(device="cpu").manual_seed(self.cfg["seeds"]["rollout_generator"])
        self.reference=None;self.reference_hash=None;self.warmup_model=None;self.optimizer=None
        self.sft_history=[];self.history=[];self.rollouts=[];self.evaluations=[];self.best=None
        self.completed_outer=0;self.inner_completed=0;self.completed_rl_updates=0;self.pending=None;self.first_update_checks=None

    def backward_step(self,loss,opt):
        p.require(bool(torch.isfinite(loss)),"Finite training loss")
        self.sink.counts["backward_started"]+=1;loss.backward();self.sink.counts["backward_completed"]+=1
        norm=torch.nn.utils.clip_grad_norm_(self.actor.parameters(),1.,error_if_nonfinite=True)
        self.sink.counts["optimizer_started"]+=1;opt.step();self.sink.counts["optimizer_completed"]+=1
        return float(norm)

    def warmup(self):
        opt=optimizer(self.actor,self.cfg["sft"]);self.actor.train()
        for step in range(1,91):
            self.sink.current=f"sft:{step}";indices=self.sft_stream.next_indices();rows=[self.train_rows[i] for i in indices]
            x,y=p.sft_batch(rows);opt.zero_grad(set_to_none=True);loss=decoder.language_loss(self.actor(x),y)
            norm=self.backward_step(loss,opt);opt.zero_grad(set_to_none=True);self.sink.counts["sft_updates"]+=1
            row={"step":step,"sample_indices":indices,"sample_ids":[r["id"] for r in rows],"loss":float(loss.detach()),"gradient_norm":norm,
                 "targets":int((y!=p.IGNORE).sum()),"input_positions":sum(r["input_length"] for r in rows)}
            self.sft_history.append(row);self.sink.event("sft-update",row)
        self.warmup_model=copy.deepcopy(self.actor.state_dict());self.reference=copy.deepcopy(self.actor).eval().requires_grad_(False)
        self.reference_hash=model_hash(self.reference.state_dict());self.optimizer=optimizer(self.actor,self.cfg["rl"])
        save_pt(self.sink.path/"warmup.pt",{"schema":"lab65-inference-v1","identity":self.identity,"model_config":self.model_config,"model":self.warmup_model,"tensor_hash":self.reference_hash,"stage":"fixed-sft90"})
        self.record_evaluation()

    def record_evaluation(self):
        records=greedy(self.actor,self.val_rows,self.cfg["vocabulary"],self.sink)
        copies=greedy(self.actor,[r for r in self.train_rows if r["task"]=="copy"],self.cfg["vocabulary"],self.sink)
        row={"outer":self.completed_outer,"rl_update":self.completed_rl_updates,"train_nll":p.nll(self.actor,self.train_rows),
             "validation_nll":p.nll(self.actor,self.val_rows),"validation_equation":p.summarize([r for r in records if r["task"]=="equation"]),
             "validation_copy":p.summarize([r for r in records if r["task"]=="copy"]),"retained_train_copy":p.summarize(copies)}
        self.evaluations.append(row);rank=(-row["validation_equation"]["C"],row["validation_nll"]["summary"]["equation"]["mean_nll"],self.completed_outer)
        if self.best is None or rank<tuple(self.best["rank"]):
            self.best={"outer":self.completed_outer,"rl_update":self.completed_rl_updates,"rank":rank,"model":copy.deepcopy(self.actor.state_dict()),"tensor_hash":model_hash(self.actor.state_dict())}
        self.sink.counts["scheduled_evaluations"]+=1;self.sink.event("scheduled-evaluation",row)

    def sample_batch(self):
        p.require(self.pending is None and self.completed_outer<12,"New rollout only between batches")
        self.sink.current=f"rollout:{self.completed_outer+1}";indices=self.rl_stream.next_indices();prompts=[self.rl_rows[i] for i in indices]
        rows=[row for row in prompts for _ in range(4)];prefixes=[r["prompt_ids"].copy() for r in rows]
        tokens=[[] for _ in rows];logps=[[] for _ in rows];active=list(range(16));before=self.sample_rng.get_state().clone()
        actor_hash=model_hash(self.actor.state_dict());flag=self.actor.training;self.actor.eval()
        self.sink.counts["rollout_batches"]+=1
        partial={"outer":self.completed_outer+1,"indices":indices,"tokens":tokens,"old_logprobs":logps,"active":active}
        self.sink.event("rollout-start",partial)
        try:
            with torch.no_grad():
                for position in range(3):
                    if not active:break
                    width=max(len(prefixes[i]) for i in active)
                    x=torch.full((len(active),width),p.PAD,dtype=torch.long)
                    for j,i in enumerate(active):x[j,:len(prefixes[i])]=torch.tensor(prefixes[i])
                    logits=self.actor(x)[torch.arange(len(active)),torch.tensor([len(prefixes[i])-1 for i in active])]
                    lp=F.log_softmax(logits,dim=-1);chosen=torch.multinomial(lp.exp(),1,generator=self.sample_rng).squeeze(1)
                    next_active=[]
                    for j,i in enumerate(active):
                        token=int(chosen[j]);tokens[i].append(token);logps[i].append(float(lp[j,token]));prefixes[i].append(token)
                        self.sink.counts["rollout_tokens"]+=1
                        if token!=p.EOS:next_active.append(i)
                    active=next_active;self.sink.event("rollout-token-round",{"outer":self.completed_outer+1,"position":position,"tokens":tokens,"still_active":active})
        finally:self.actor.train(flag)
        stops=["eos" if t[-1]==p.EOS else "length_limit" for t in tokens]
        grades=[p.grade(r,t,s,self.cfg["vocabulary"]) for r,t,s in zip(rows,tokens,stops)]
        rewards=torch.tensor([g["reward"] for g in grades],dtype=torch.float64)
        means=rewards.reshape(4,4).mean(1);adv=rewards-means.repeat_interleave(4)
        old=torch.zeros((16,3),dtype=torch.float64)
        for i,values in enumerate(logps):old[i,:len(values)]=torch.tensor(values,dtype=torch.float64)
        packed=p.pack_responses(rows,tokens)
        self.pending={"outer":self.completed_outer+1,"indices":indices,"prompt_ids":[r["id"] for r in prompts],
          "sample_ids":[r["id"] for r in rows],"knowledge_groups":[r["knowledge_group"] for r in rows],
          "tokens":tokens,"lengths":[len(t) for t in tokens],"mask":packed["mask"],"stop_reasons":stops,"old_logprobs":old,
          "grades":grades,"rewards":rewards,"means":means,"advantages":adv,"actor_hash":actor_hash,"reference_hash":self.reference_hash,
          "rng_before":before,"rng_after":self.sample_rng.get_state().clone()}
        self.rollouts.append(copy.deepcopy(self.pending));self.sink.counts["rollout_responses"]+=16;self.inner_completed=0
        validate_rollout(self.pending,self.rl_rows,self.cfg,self.reference_hash)
        self.sink.event("rollout-complete",self.pending)

    def update(self):
        p.require(self.pending is not None and self.inner_completed in (0,1),"A fixed pending batch is required")
        batch=self.pending;self.sink.current=f"rl:{self.completed_rl_updates+1}"
        rows=[self.rl_rows[i] for i in batch["indices"] for _ in range(4)];packed=p.pack_responses(rows,batch["tokens"])
        self.actor.train();self.optimizer.zero_grad(set_to_none=True);logits=self.actor(packed["inputs"])
        first=self.completed_rl_updates==0
        if first:logits.retain_grad()
        current,chosen=p.response_distributions(logits,packed)
        with torch.no_grad():ref,_=p.response_distributions(self.reference(packed["inputs"]),packed)
        mask=packed["mask"];old=batch["old_logprobs"];adv=batch["advantages"].unsqueeze(1)
        p.require(not old.requires_grad and not adv.requires_grad and not ref.requires_grad,"Fixed old/A/reference")
        error=float((chosen.detach()[mask]-old[mask]).abs().max()) if self.inner_completed==0 else None
        if error is not None:p.require(error<=1e-12,"Collected old logprob vs teacher forcing")
        ratio=(chosen-old).exp();raw=ratio*adv;bounded=ratio.clamp(.8,1.2)*adv
        surrogate=torch.minimum(raw,bounded);kl=(current.exp()*(current-ref)).sum(-1)
        policy_loss=-(surrogate*mask).sum()/48;kl_loss=.02*(kl*mask).sum()/48;loss=policy_loss+kl_loss
        scalar_check=None
        if first:
            manual_policy=-math.fsum(min(float(ratio[i,t].detach()*adv[i,0]),float(ratio[i,t].detach().clamp(.8,1.2)*adv[i,0])) for i,t in mask.nonzero().tolist())/48
            manual_kl=.02*math.fsum(math.exp(float(current[i,t,v].detach()))*(float(current[i,t,v].detach())-float(ref[i,t,v])) for i,t in mask.nonzero().tolist() for v in range(22))/48
            p.require(math.isclose(manual_policy,float(policy_loss.detach()),rel_tol=1e-12,abs_tol=1e-12) and math.isclose(manual_kl,float(kl_loss.detach()),rel_tol=1e-12,abs_tol=1e-12),"Independent scalar aggregation")
            scalar_check={"policy":manual_policy,"weighted_kl":manual_kl,"denominator":48}
        before=model_hash(self.actor.state_dict());norm=self.backward_step(loss,self.optimizer)
        grad_finite=all(x.grad is not None and bool(torch.isfinite(x.grad).all()) for x in self.actor.parameters())
        p.require(grad_finite and all(x.grad is None for x in self.reference.parameters()),"Actor finite gradients; reference frozen")
        if first:
            outside=logits.grad[~packed["full_mask"]]
            p.require(not outside.numel() or int(torch.count_nonzero(outside))==0,"No direct logit gradient outside response")
            self.first_update_checks={"scalar_aggregation":scalar_check,"direct_nonresponse_logit_gradient_max":float(outside.abs().max()) if outside.numel() else 0.,
                "old_requires_grad":old.requires_grad,"advantage_requires_grad":adv.requires_grad,"reference_requires_grad":ref.requires_grad,
                "finite_gradients":grad_finite,"parameter_gradient_norms":{name:float(x.grad.norm()) for name,x in self.actor.named_parameters()}}
        self.optimizer.zero_grad(set_to_none=True);after=model_hash(self.actor.state_dict())
        self.completed_rl_updates+=1;self.inner_completed+=1;self.sink.counts["rl_updates"]+=1
        item={"update":self.completed_rl_updates,"outer":batch["outer"],"inner":self.inner_completed,"prompt_ids":batch["prompt_ids"],
              "rollout_digest":p.digest(batch),"model_before":before,"model_after":after,"parameter_changed":before!=after,
              "loss":float(loss.detach()),"policy_loss":float(policy_loss.detach()),"weighted_reference_kl":float(kl_loss.detach()),
              "reference_kl_token_mean":float(kl.detach()[mask].mean()),"gradient_norm_before_clip":norm,"valid_actions":int(mask.sum()),
              "fixed_denominator":48,"correct_responses":int(batch["rewards"].sum()),"mixed_reward_groups":int(((batch["means"]>0)&(batch["means"]<1)).sum()),
              "old_logprob_max_error":error,"ratio_min":float(ratio.detach()[mask].min()),"ratio_max":float(ratio.detach()[mask].max()),
              "outside_interval_fraction":float(((ratio.detach()[mask]<.8)|(ratio.detach()[mask]>1.2)).double().mean()),
              "strictly_clipped_fraction":float(((bounded.detach()<raw.detach())&mask).sum())/int(mask.sum())}
        self.history.append(item);self.sink.event("rl-update",item)
        p.require(model_hash(self.reference.state_dict())==self.reference_hash,"Reference unchanged")
        if self.inner_completed==2:
            self.completed_outer+=1;self.inner_completed=0;self.pending=None
            if self.completed_outer in (4,8,12):self.record_evaluation()

    def checkpoint(self):
        p.require(len(self.sft_history)==90 and self.reference is not None,"Warmup complete")
        p.require(all(x.grad is None for x in self.actor.parameters()),"Clear gradients before save")
        return copy.deepcopy({"schema":SCHEMA,"config":self.cfg,"identity":self.identity,"model_config":self.model_config,"environment":environment(),
          "model":self.actor.state_dict(),"optimizer":self.optimizer.state_dict(),"reference":self.reference.state_dict(),"reference_hash":self.reference_hash,
          "warmup_model":self.warmup_model,"sft_stream":self.sft_stream.state_dict(),"rl_stream":self.rl_stream.state_dict(),
          "sample_rng":self.sample_rng.get_state(),"torch_rng":torch.get_rng_state(),"python_rng":random.getstate(),"model_training":self.actor.training,
          "sft_history":self.sft_history,"history":self.history,"rollouts":self.rollouts,"evaluations":self.evaluations,"best":self.best,
          "completed_outer":self.completed_outer,"inner_completed":self.inner_completed,"completed_rl_updates":self.completed_rl_updates,
          "pending":self.pending,"first_update_checks":self.first_update_checks,"test_evaluated":False})

    @classmethod
    def restore(cls,state,sink):
        validate_state(state);state=copy.deepcopy(state);trainer=cls(sink)
        p.require(state["environment"]==environment(),"Same restore environment")
        p.require(set(state["model"])==set(trainer.actor.state_dict()),"Model keys")
        for key,t in state["model"].items():p.require(t.shape==trainer.actor.state_dict()[key].shape,"Model shape")
        trainer.actor.load_state_dict(state["model"]);trainer.reference=copy.deepcopy(trainer.actor).eval().requires_grad_(False)
        trainer.reference.load_state_dict(state["reference"]);trainer.reference_hash=state["reference_hash"]
        trainer.optimizer=optimizer(trainer.actor,trainer.cfg["rl"])
        p.require(state["optimizer"]["param_groups"]==trainer.optimizer.state_dict()["param_groups"],"Optimizer config/groups")
        trainer.optimizer.load_state_dict(state["optimizer"])
        for key in ["warmup_model","sft_history","history","rollouts","evaluations","best","completed_outer","inner_completed","completed_rl_updates","pending","first_update_checks"]:setattr(trainer,key,state[key])
        trainer.sft_stream.load_state_dict(state["sft_stream"]);trainer.rl_stream.load_state_dict(state["rl_stream"]);trainer.sample_rng.set_state(state["sample_rng"])
        trainer.actor.train(state["model_training"])
        torch.set_rng_state(state["torch_rng"]);random.setstate(state["python_rng"])
        return trainer

    def finish(self):
        while self.completed_outer<12:
            if self.pending is None:self.sample_batch()
            self.update()
            if self.completed_rl_updates in (9,10):save_pt(self.sink.path/f"step-{self.completed_rl_updates}.pt",self.checkpoint())
        self.sink.current="completed"
        state=self.checkpoint();save_pt(self.sink.path/"last.pt",state)
        save_pt(self.sink.path/"best-for-generation.pt",{"schema":"lab65-inference-v1","identity":self.identity,"model_config":self.model_config,
                "model":self.best["model"],"tensor_hash":self.best["tensor_hash"],"selected_outer":self.best["outer"]})
        save_json(self.sink.path/"report.json",{"schema":"lab65-run-report-v1","status":"training-complete-test-pending","identity":self.identity,
          "sft_history":self.sft_history,"history":self.history,"rollouts":self.rollouts,"evaluations":self.evaluations,
          "selection":{"outer":self.best["outer"],"update":self.best["rl_update"],"rank":self.best["rank"],"tensor_hash":self.best["tensor_hash"]},
          "reference_hash":self.reference_hash,"first_update_checks":self.first_update_checks,"execution":self.sink.execution()})

def validate_rollout(batch,rl_rows,cfg,reference_hash):
    required={"outer","indices","prompt_ids","sample_ids","knowledge_groups","tokens","lengths","mask","stop_reasons","old_logprobs","grades","rewards","means","advantages","actor_hash","reference_hash","rng_before","rng_after"}
    p.require(set(batch)==required,"Complete pending rollout keys")
    ids=batch["indices"];p.require(len(ids)==4 and len(set(ids))==4 and all(type(i)is int and 0<=i<48 for i in ids),"Four prompt indices")
    rows=[rl_rows[i] for i in ids for _ in range(4)]
    p.require(batch["prompt_ids"]==[rl_rows[i]["id"] for i in ids] and batch["sample_ids"]==[r["id"] for r in rows],"Prompt/sample IDs")
    p.require(batch["knowledge_groups"]==[r["knowledge_group"] for r in rows] and batch["reference_hash"]==reference_hash,"Group/reference binding")
    p.require(len(batch["tokens"])==len(batch["stop_reasons"])==16,"Sixteen responses")
    require_lengths=[len(t) for t in batch["tokens"]];p.require(batch["lengths"]==require_lengths,"Real lengths")
    packed=p.pack_responses(rows,batch["tokens"])
    p.require(same(batch["mask"],packed["mask"]),"Continuous prefix mask incl sampled PAD")
    grades=[p.grade(r,t,s,cfg["vocabulary"]) for r,t,s in zip(rows,batch["tokens"],batch["stop_reasons"])]
    p.require(grades==batch["grades"],"Saved grading statuses")
    rewards=torch.tensor([g["reward"] for g in grades],dtype=torch.float64);means=rewards.reshape(4,4).mean(1)
    p.require(same(batch["rewards"],rewards) and same(batch["means"],means) and same(batch["advantages"],rewards-means.repeat_interleave(4)),"Saved reward/mean/A agree")
    old=batch["old_logprobs"]
    p.require(isinstance(old,torch.Tensor) and old.dtype==torch.float64 and old.shape==(16,3) and not old.requires_grad and bool(torch.isfinite(old).all()),"Old logprobs")
    p.require(bool((old[packed["mask"]]<=0).all()) and bool((old[~packed["mask"]]==0).all()),"Old logprob range/padding")
    for key in ["rng_before","rng_after"]:torch.Generator(device="cpu").set_state(batch[key])
    p.require(isinstance(batch["actor_hash"],str) and len(batch["actor_hash"])==64,"Sampling actor identity")

def validate_state(state):
    required={"schema","config","identity","model_config","environment","model","optimizer","reference","reference_hash","warmup_model","sft_stream","rl_stream","sample_rng","torch_rng","python_rng","model_training","sft_history","history","rollouts","evaluations","best","completed_outer","inner_completed","completed_rl_updates","pending","first_update_checks","test_evaluated"}
    p.require(isinstance(state,dict) and set(state)==required and state["schema"]==SCHEMA,"Complete training checkpoint")
    cfg,rows=p.load_inputs();p.require(state["config"]==cfg and state["identity"]==identity(),"Configuration/source/data identity")
    expected_model={k:cfg["model"][k] for k in ["vocab_size","context","width","heads","hidden","layers","eps","tie_weights"]}
    p.require(state["model_config"]==expected_model,"Model configuration")
    env=state["environment"]
    p.require(set(env)=={"python","torch","device","dtype","threads","deterministic"} and env["python"].startswith("3.12.") and env["torch"]=="2.8.0+cpu" and env["device"]=="cpu" and env["dtype"]=="float64" and env["threads"]==1 and env["deterministic"] is True,"Saved CPU environment")
    p.require(state["test_evaluated"] is False and type(state["model_training"])is bool,"Stage flags")
    outer,inner,step=state["completed_outer"],state["inner_completed"],state["completed_rl_updates"]
    p.require(all(type(x)is int for x in [outer,inner,step]) and 0<=outer<=12 and inner in (0,1) and step==2*outer+inner,"Outer/inner/update count")
    p.require((state["pending"] is not None)==(inner==1),"Saved update boundary/pending")
    p.require(len(state["history"])==step and len(state["sft_history"])==90,"History lengths")
    train=[r for r in rows if r["split"]=="train"];rl=[r for r in train if r["task"]=="equation"]
    sft=BatchStream(54,6,cfg["seeds"]["sft_shuffle"])
    for number,row in enumerate(state["sft_history"],1):
        indices=sft.next_indices();p.require(row["step"]==number and row["sample_indices"]==indices and row["sample_ids"]==[train[i]["id"] for i in indices],"SFT schedule")
    p.require(same(state["sft_stream"],sft.state_dict()),"SFT final stream")
    stream=BatchStream(48,4,cfg["seeds"]["rl_shuffle"]);taken=outer+int(state["pending"]is not None)
    p.require(len(state["rollouts"])==taken,"Rollout history count")
    for b,batch in enumerate(state["rollouts"],1):
        indices=stream.next_indices();p.require(batch["outer"]==b and batch["indices"]==indices,"Rollout schedule")
        validate_rollout(batch,rl,cfg,state["reference_hash"])
        if b>1:p.require(same(state["rollouts"][b-2]["rng_after"],batch["rng_before"]),"Sampling RNG chain")
    p.require(same(state["rl_stream"],stream.state_dict()),"Consumed prompt stream/cursor")
    if taken:p.require(same(state["sample_rng"],state["rollouts"][-1]["rng_after"]),"Sample RNG after pending")
    if state["pending"]is not None:p.require(same(state["pending"],state["rollouts"][-1]),"Pending matches historical batch")
    for number,row in enumerate(state["history"],1):
        batch=state["rollouts"][(number-1)//2]
        p.require(row["update"]==number and row["outer"]==(number-1)//2+1 and row["inner"]==(number-1)%2+1,"Update chronology")
        p.require(row["prompt_ids"]==batch["prompt_ids"] and row["rollout_digest"]==p.digest(batch),"Update binds fixed rollout")
        if row["inner"]==1:p.require(row["model_before"]==batch["actor_hash"],"Sampling actor/update identity")
        if number>1:p.require(row["model_before"]==state["history"][number-2]["model_after"],"Model update chain")
    for weights in [state["model"],state["reference"],state["warmup_model"],state["best"]["model"]]:
        p.require(set(weights)==set(state["model"]),"Weight key set")
        p.require(all(isinstance(t,torch.Tensor) and t.device.type=="cpu" and t.dtype==torch.float64 and bool(torch.isfinite(t).all()) for t in weights.values()),"Finite CPU float64 weights")
    p.require(model_hash(state["reference"])==state["reference_hash"]==model_hash(state["warmup_model"]),"Fixed reference identity")
    if step:p.require(model_hash(state["model"])==state["history"][-1]["model_after"],"Latest model binding")
    scheduled=[i for i in [0,4,8,12] if i<=outer]
    p.require([r["outer"] for r in state["evaluations"]]==scheduled,"Evaluation schedule")
    chosen=min(state["evaluations"],key=lambda r:(-r["validation_equation"]["C"],r["validation_nll"]["summary"]["equation"]["mean_nll"],r["outer"]))
    p.require(state["best"]["outer"]==chosen["outer"] and model_hash(state["best"]["model"])==state["best"]["tensor_hash"],"Validation selection")
    expected_rank=(-chosen["validation_equation"]["C"],chosen["validation_nll"]["summary"]["equation"]["mean_nll"],chosen["outer"])
    expected_hash=state["reference_hash"] if chosen["outer"]==0 else state["history"][2*chosen["outer"]-1]["model_after"]
    p.require(tuple(state["best"]["rank"])==expected_rank and state["best"]["rl_update"]==2*chosen["outer"] and state["best"]["tensor_hash"]==expected_hash,"Selected checkpoint chronology")
    opt=state["optimizer"];ids=opt["param_groups"][0]["params"]
    p.require(set(opt["state"])==(set(ids) if step else set()),"Complete Adam moments")
    shapes=[t.shape for t in state["model"].values()]
    for i,ident in enumerate(ids):
        item=opt["state"][ident];p.require(set(item)=={"step","exp_avg","exp_avg_sq"} and float(item["step"])==step,"Adam step")
        for key in ["exp_avg","exp_avg_sq"]:p.require(item[key].dtype==torch.float64 and item[key].shape==shapes[i] and bool(torch.isfinite(item[key]).all()),"Adam finite shaped moment")
    for key in ["sample_rng","torch_rng"]:torch.Generator(device="cpu").set_state(state[key])
    random.Random().setstate(state["python_rng"])

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path,required=True);parser.add_argument("--resume",type=Path)
    args=parser.parse_args();sink=None;trainer=None
    try:
        sink=Sink(args.output,"resume" if args.resume else "main")
        if args.resume:trainer=Trainer.restore(load_pt(args.resume),sink)
        else:trainer=Trainer(sink);trainer.warmup()
        trainer.finish()
        save_json(sink.path/"execution.json",sink.execution())
        print(json.dumps({"status":"training-complete-test-pending","counts":sink.counts,"selected_outer":trainer.best["outer"],"output":str(sink.path)},ensure_ascii=False))
    except Exception:
        if sink is not None:
            evidence={"status":"failed","exception":traceback.format_exc(),"execution":sink.execution(),
                      "completed_rl_updates":None if trainer is None else trainer.completed_rl_updates,
                      "completed_sft_updates":None if trainer is None else len(trainer.sft_history),
                      "pending_available":None if trainer is None else p.jsonable(trainer.pending)}
            try:save_json(sink.path/"failure.json",evidence)
            except Exception:print("Could not write failure evidence: "+traceback.format_exc(),file=sys.stderr)
        raise

if __name__=="__main__":main()
