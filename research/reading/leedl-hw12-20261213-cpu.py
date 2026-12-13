"""Measure the gradients and training/evaluation boundaries of the fixed and classroom code."""
import ast
from collections import Counter
from copy import deepcopy
import math
import platform
from types import SimpleNamespace
from typing import AnyStr, Dict, List

import numpy as np
import torch
from torch import nn,optim
from torch.distributions import Categorical
import torch.nn.functional as F
from torch.optim.lr_scheduler import LinearLR, StepLR

from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UP = ROOT/".references/datawhalechina/leedl-tutorial/Homework/HW12_RL"
WORK = ROOT/".references/leedl-rl-20261213"
MAN = ROOT/"research/manifests"
FIXED = UP/"HW12-RL.ipynb"
CLASS = WORK/"class12.ipynb"


def sha(raw):
    return sha256(raw).hexdigest()


def source():
    local,public = FIXED.read_bytes(),CLASS.read_bytes()
    assert sha(local)=="bc97e618a39278edaf0703f45ab7b7a05b5b9296dbe0a099d0d2f9b1dc1ef3c8"
    assert sha(public)=="005477a2081b045b9948e020cc6377e3d23f7df8697c088c522a4b9f198cc5f8"
    return json.loads(local)["cells"],json.loads(public)["cells"]


def report(**data):
    data.update(driver=sha(Path(__file__).read_bytes()),fixed=sha(FIXED.read_bytes()),course=sha(CLASS.read_bytes()))
    raw = (json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode()
    path = MAN/(Path(__file__).stem+".json")
    if path.exists():
        assert path.read_bytes()==raw
    else:
        with path.open("xb") as f:
            f.write(raw)
    print(path.name,sha(raw))


class Progress(list):
    def set_description(self,*args):
        pass

    def set_postfix(self,*args):
        pass


def scope(cells,sections):
    env = dict(torch=torch,nn=nn,F=F,optim=optim,np=np,Categorical=Categorical,print=lambda *args:None,
               StepLR=StepLR,LinearLR=LinearLR,List=List,Dict=Dict,AnyStr=AnyStr,tqdm=Progress)
    for i,expected in sections:
        nodes = ast.parse("".join(cells[i]["source"])).body
        node, = [s for s in nodes if isinstance(s,(ast.FunctionDef,ast.ClassDef))]
        assert node.name==expected
        exec(compile(ast.Module(body=[node],type_ignores=[]),f"cell{i}","exec"),env)
    return env


class Stub:
    def __init__(self,length):
        self.length = length
        self.action_space = SimpleNamespace(sample=lambda:1)
        self.done = False
        self.history = []

    def reset(self):
        self.done = False
        self.history.append([])
        return [0.]*8

    def step(self,a):
        if self.done:
            raise ValueError("after done")
        row = self.history[-1]
        row.append(a)
        self.done = len(row)==self.length
        return [len(row)*.01]*8,float(self.done),self.done,{}


class CounterAgent:
    def __init__(self):
        self.samples = 0
        self.updates = []
        self.saves = []

    def train(self):
        pass

    def policy(self,x):
        self.samples+=1
        return 0

    def batch_update(self,batch):
        self.updates.append(deepcopy(batch))

    def save_model(self,path):
        self.saves.append([len(self.updates),path])


def boundary(zh):
    rows = []
    for length in range(1,10):
        for limit in range(1,9):
            agent,world = CounterAgent(),Stub(length)
            zh["train_on_policy"](agent,world,num_batch=1,random_batch=0,episode_per_batch=1,episode_max_step=limit)
            steps = len(world.history[0])
            last = agent.updates[0][0]["dones"][-1]
            assert steps==min(length,limit+1) and last==(steps==length)
            world = Stub(length)
            try:
                rewards,actions = zh["test_agent"](agent,world,max_steps=limit,plot_flag=False)
            except ValueError as e:
                assert str(e)=="after done" and length<=limit
                outcome = "stepped_after_done"
            else:
                assert length>limit and [len(a) for a in actions]==[limit+1]*5
                outcome = "done_one_late" if rewards[0]==1 else "incomplete"
            rows.append(dict(length=length,cap=limit,train_steps=steps,train_last_done=last,test=outcome))
    agent = CounterAgent()
    zh["train_on_policy"](agent,Stub(1),num_batch=7,random_batch=2,episode_per_batch=3,episode_max_step=4)
    sent = [row["actions"][0] for group in agent.updates for row in group]
    assert sent==[1]*6+[0]*21 and agent.samples==27
    assert [step for step,path in agent.saves]==[8,8]
    return dict(probes=rows,training_past_cap=sum(t["train_steps"]>t["cap"] for t in rows),
                evaluation=Counter(t["test"] for t in rows),policy_calls=agent.samples,
                actual_action_at_update=sent,save_after_update=agent.saves)


def transition(rewards,actions):
    return dict(states=[[0.]]*len(rewards),rewards=rewards,actions=actions)


def zero(m):
    for v in m.parameters():
        nn.init.zeros_(v)


def gradient(zh):
    agent = zh["ActorCritic"](1,2,gamma=.5,actor_lr=.01,critic_lr=.01)
    zero(agent.actor)
    zero(agent.critic)
    with torch.no_grad():
        agent.critic.head.bias.fill_(3)
    bias = agent.actor.q_net[-1]["linear"].bias
    sample = transition([0.,2.],[0,0])
    agent.update(sample)
    g = bias.grad.tolist()
    b = agent.critic.head.bias
    # Returns 1 and 2, estimates both 3. Sign of the score gradient reverses.
    assert g==[1.5,-1.5] and b.grad.item()==6 and b.item()<3 and bias[0].item()<0
    direct = zh["REINFORCE"](1,2,gamma=.5,lr=.01)
    zero(direct.policy_net)
    direct.update(sample)
    pure = direct.policy_net.q_net[-1]["linear"].bias.grad.tolist()
    assert pure==[-1.5,1.5]
    constant = []
    for norm in (False,True):
        model = zh["REINFORCE"](1,2,gamma=.5,normalize_reward=norm)
        zero(model.policy_net)
        model.update(transition([1.,1.],[0,0]))
        constant.append(model.policy_net.q_net[-1]["linear"].bias.grad.tolist())
    assert constant==[[-1.25,1.25],[0.,0.]]
    return dict(rewards=[0,2],gamma=.5,returns=[1,2],values=[3,3],actor_gradient=g,
                baseline_free_gradient=pure,critic_gradient=b.grad.item(),critic_after=b.item(),
                constant_reward_gradients=constant)


def sequential(zh):
    answers = []
    for actions in ([0,1],[1,0]):
        agent = zh["REINFORCE"](1,2,lr=.1,gamma=.5,stepLR_step_size=1,stepLR_gamma=.5)
        zero(agent.policy_net)
        def prob():
            return agent.policy_net(torch.zeros(1,1)).detach()[0].tolist()
        trace = [prob()]
        hook = agent.opt.register_step_post_hook(lambda *args:trace.append(prob()))
        agent.batch_update([transition([1.],[a]) for a in actions])
        hook.remove()
        assert len(trace)==3 and trace[1]!=trace[0] and trace[-1]!=trace[0]
        assert agent.opt.param_groups[0]["lr"]==.05
        answers.append(dict(actions=actions,policy_by_step=trace,lr_after=.05))
    assert answers[0]["policy_by_step"][-1]==answers[1]["policy_by_step"][-1][::-1]
    return answers


def classroom(en,p):
    agent = en["PolicyGradientAgent"](en["PolicyGradientNetwork"]())
    model = agent.network
    x = torch.arange(8,dtype=torch.float)/8
    before = model(x).detach()
    with torch.no_grad():
        model.fc2.weight.fill_(13.)
        model.fc2.bias.fill_(19.)
    assert torch.equal(before,model(x))
    trace = []
    agent.optimizer.register_step_post_hook(lambda *args:trace.append(True))
    original = agent.learn
    def observe(logs,rewards):
        assert len(logs)==len(rewards)==10
        assert torch.allclose(rewards,torch.tensor([-1.,1.]*5,dtype=torch.float64))
        return original(logs,rewards)
    agent.learn = observe
    en.update(agent=agent,env=Stub(2))
    nodes = ast.parse("".join(p[32]["source"]))
    times, = [st for st in nodes.body if isinstance(st,ast.Assign) and
              isinstance(st.targets[0],ast.Name) and st.targets[0].id=="NUM_BATCH"]
    assert times.value.value==500
    times.value.value = 1
    exec(compile(nodes,"course32","exec"),en)
    assert len(trace)==1 and len(en["env"].history)==5
    sizes = {k:v.numel() for k,v in model.named_parameters()}
    none = [k for k,v in model.named_parameters() if v.grad is None]
    assert none==["fc2.weight","fc2.bias"] and sum(sizes.values())==484
    norm = sum(v.grad.abs().sum().item() for v in model.parameters() if v.grad is not None)
    assert math.isfinite(norm) and norm>0
    return dict(declared=sum(sizes.values()),no_gradient=none,unused=sum(sizes[k] for k in none),
                first_batch=dict(episodes=5,steps=10,optimizer_steps=len(trace),immediate=[0,1]*5,
                                 normalized_rounded=[-1,1]*5),abs_gradient_sum=norm)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    assert not torch.cuda.is_available()
    torch.set_num_threads(1)
    torch.manual_seed(543)
    c,p = source()
    zh = scope(c,[(11,"PolicyGradientNet"),(13,"REINFORCE"),(15,"train_on_policy"),
                  (25,"test_agent"),(34,"ValueNet"),(35,"ActorCritic")])
    en = scope(p,[(26,"PolicyGradientNetwork"),(28,"PolicyGradientAgent")])
    report(python=platform.python_version(),torch=torch.__version__,numpy=np.__version__,
           boundaries=boundary(zh),classroom=classroom(en,p),gradients=gradient(zh),sequential=sequential(zh),
           scope="Small synthetic controls only. English cell 32 stops at one batch, without network calls or files.")
