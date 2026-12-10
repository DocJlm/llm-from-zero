"""Audit the remainder of the fixed alignment figures and replay the scalar math from named helpers."""
import argparse
import ast
from importlib import import_module
import json
import math
import tomllib
from typing import Any,Callable,Dict,List,Literal,Tuple
import warnings

import torch

base=import_module("math-sft-figures-20261210")
NOTES={
    "algorithm3_GRPO":"图内标为 Algorithm 1，外层更新参考策略，步骤内冻结旧策略、同题采 G 个输出，内层可多次更新。图底另有奖励模型回放步骤；作业数学评分用单独的规则函数。",
    "grpo_baseline_eval_acc":"后段 no_baseline 粉线约在 0.5 附近，带基线的绿线约在 0.35–0.4；两条线早期的已画点也不相同。",
    "grpo_baseline_train_entropy":"无基线粉线早期两次高峰，后段持续高于带基线绿线。不能由训练熵单独推断答案质量。",
    "grpo_baseline_train_loss":"带基线绿线多次进入负值，无基线粉线多在零以上。两条线使用的权重分别为优势与原奖励，纵轴不能当作同一交叉熵。",
    "grpo_clip_eval_acc":"clip 蓝线约在 Step 100 附近先高后急降，后段返回约 0.8；no_clip 红线较平缓。只摘最终点会漏掉中段。",
    "grpo_clip_train_clip_fraction":"裁剪蓝线多次回到零并有窄峰，no_clip 红色末点为零。源码在 no_clip 分支直接返回全假标志。",
    "grpo_clip_train_entropy":"两线起初都较高，蓝线中段有短暂近零低谷，后段多数位置在红线上方。",
    "grpo_clip_train_grad_norm":"红线约在 150 附近的高峰超过纵轴 1500 万刻度，把蓝线压在基线附近。记录的是裁剪函数返回的范数。",
    "grpo_length_norm_eval_acc":"masked_normalize 青线与 masked_mean 橙线早段均上升，后段前者继续升，后者近水平。",
    "grpo_length_norm_train_entropy":"青线早期下降较快，末段两线靠近且有交叉；不能把前半段关系外推到每一步。",
    "grpo_length_norm_train_grad_norm":"橙线后段约在 3 附近、青线低于 0.5。源函数的常数 1024 与逐回答有效长度会改变梯度量级。",
    "grpo_length_norm_train_loss":"橙线负向波动幅度大，青线更靠近零；两者分母本来就不同。",
    "grpo_lr_eval_acc":"六档学习率中 1e-4 橙线降到零，2e-5 紫线最高收尾，5e-5 粉线先升后降。不能从单张曲线宣布通用最佳学习率。",
    "grpo_off_policy_eval_acc":"棕色 8x 线横向跨度最大，2x 橙线末点高于 4x 与 8x；不同终点对应不同内层步数。",
    "grpo_off_policy_train_clip_fraction":"棕色 8x 在更长区间多次出现高于 0.2 的峰值，短线较早结束。横轴相同数不保证经历同次数的采样。",
    "grpo_off_policy_train_entropy":"8x 棕线前段升至约 1.5 又回落，2x、4x 的曲线更早终止。",
    "grpo_prompt_eval_acc":"question_only 红线略升，r1_zero 蓝线回落。源码两组同时切换提示模板和评分函数。",
    "grpo_prompt_train_acc_reward":"文件名有 acc，图题为 grpo/avg_reward；红线常在约 0.8 附近，蓝线后段下降。不能直接视作二者同一判分规则下的测试准确率。",
    "grpo_prompt_train_format_reward":"图题是 grpo/avg_format，红线保持较高，蓝线从低位升高后回落。两种判分函数对何谓格式成功有不同条件。",
    "grpo_prompt_train_entropy":"蓝线从明显较高处下落，中段两线交织，末端蓝线较低。",
    "grpo_prompt_train_loss":"多数点均靠近零，r1_zero 蓝线在约 96 步出现远高于邻点的尖峰，图上没有逐题原因。",
    "grpo_std_norm_eval_acc":"False 紫线约在 Step 104 终止，True 绿线越过 200；不能将两个末点当作相同步数的对照。",
    "grpo_std_norm_train_entropy":"False 曲线中部出现一个高于 1.2 的窄峰，True 曲线在约 105 之后一段重新抬升。",
    "grpo_std_norm_train_grad_norm":"True 绿线在约 95 处达约 3，False 紫线在更早位置出现明显峰值；两线的末点跨度不同。",
    "grpo_std_norm_train_loss":"True 绿线多数值为负且波动较大，False 紫线在较短范围内更靠近零；此处是策略代理目标。",
}


def check(fetch=False):
    folder=base.ROOT/".references"/base.REPO/base.PREFIX
    keys=["cs336_alignment/"+v for v in ("gpro_helper.py","grpo_experiments.py","drgrpo_grader.py")]
    sources,helpers=base.fixed_sources([*("images/"+k+".png" for k in NOTES),*keys,"uv.lock","pyproject.toml"],fetch)
    lock=tomllib.loads((folder/"uv.lock").read_text(encoding="utf8"))
    project=tomllib.loads((folder/"pyproject.toml").read_text(encoding="utf8"))["project"]
    packages={r["name"]:r["version"] for r in lock["package"] if r["name"] in ("torch","transformers","vllm","flash-attn","numpy","math-verify")}
    parse=helpers[keys[0]]
    names={"compute_group_normalized_rewards","compute_grpo_clip_loss","masked_mean","masked_normalize",
           "compute_naive_policy_gradient_loss","compute_policy_gradient_loss","grpo_microbatch_train_step"}
    nodes=[n for n in parse.body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert {n.name for n in nodes}==names
    scope=dict(torch=torch,Any=Any,Callable=Callable,Dict=Dict,List=List,Literal=Literal,Tuple=Tuple)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),"<pinned-grpo-math>","exec"),scope)
    def advantage(values,g):
        return scope["compute_group_normalized_rewards"](lambda resp,gt:{"reward":float(resp)},values,["same"]*len(values),g,1e-6,True)
    adv,_,meta=advantage(["0","0","0","1"],4)
    assert torch.allclose(adv,torch.tensor([-.25,-.25,-.25,.75])/(.5+1e-6))
    assert math.isclose(meta["group_reward_std_mean"],math.sqrt(3)/4,rel_tol=1e-6)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        singleton,_,_=advantage(["1"],1)
    assert not torch.isfinite(singleton).all()
    a=torch.tensor([[1.],[-1.]],dtype=torch.float64)
    ratios=torch.tensor([[.6,1.,1.4],[.6,1.,1.4]],dtype=torch.float64)
    old=torch.full_like(ratios,math.log(.4))
    logp=old+ratios.log()
    flags={}
    for mode in ("grpo_clip","grpo_no_clip"):
        _,details=scope["compute_grpo_clip_loss"](a,logp,old,.2,mode)
        flags[mode]=details["is_clipped"].tolist()
    assert flags["grpo_clip"]==[[False,False,True],[True,False,False]]
    assert not any(v for row in flags["grpo_no_clip"] for v in row)
    mask=torch.tensor([[1,0,0],[1,1,1]],dtype=torch.bool)
    active=torch.tensor(flags["grpo_clip"]) & mask
    fractions=dict(rectangle=sum(map(sum,flags["grpo_clip"]))/6,
                   all_response_positions=active.sum().item()/mask.sum().item(),
                   two_microbatch_means=(active.sum(1)/mask.sum(1)).double().mean().item())
    losses={}
    for mode in ("masked_mean","masked_normalize"):
        x=torch.tensor([[-1.,-4.,-5.],[-2.,-3.,-4.]],dtype=torch.float64,requires_grad=True)
        loss,info=scope["grpo_microbatch_train_step"](policy_log_probs=x,response_mask=mask,
            gradient_accumulation_steps=1,loss_type="no_baseline",raw_rewards=torch.ones_like(a),length_norm=mode)
        losses[mode]=dict(loss=loss.item(),gradient=x.grad.tolist())
    assert losses["masked_mean"]["loss"]==2. and losses["masked_normalize"]["loss"]==5/1024
    # Retrieve the literal sweep rows actually present in the driver.
    options=[]
    for n in ast.walk(helpers[keys[1]]):
        if isinstance(n,ast.Dict) and {k.value for k in n.keys if isinstance(k,ast.Constant)}=={"epochs_per_rollout_batch","train_batch_size","grad_accum_steps","name"}:
            options.append(ast.literal_eval(n))
    assert len(options)==4
    for row in options:
        row["updates_per_256_responses"]=row["epochs_per_rollout_batch"]*(256//row["train_batch_size"])
    assert [r["updates_per_256_responses"] for r in options]==[1,4,8,16]
    return dict(commit=base.COMMIT,sources=sources,visual_notes=NOTES,
                lock=dict(packages=len(lock["package"]),requires_python=lock["requires-python"],project_python=project["requires-python"],versions=packages),
                torch_replay=str(torch.__version__),advantages=adv.tolist(),logged_group_std=meta["group_reward_std_mean"],
                singleton_finite=bool(torch.isfinite(singleton).all()),singleton_warnings=len(caught),
                clipping=flags,fractions=fractions,normalization=losses,reuse=options)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--fetch",action="store_true")
    print(json.dumps(check(parser.parse_args().fetch),ensure_ascii=False,indent=2,allow_nan=False))
