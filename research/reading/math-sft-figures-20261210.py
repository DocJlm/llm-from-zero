"""Bind the inspected SFT/EI figures to their manifest and replay one pinned loss helper on CPU."""
import argparse
import ast
from hashlib import sha1, sha256
import json
from pathlib import Path
from typing import Dict,Tuple
from urllib.parse import quote
from urllib.request import urlopen

import torch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
REPO="datawhalechina/diy-llm"
COMMIT="3afe8d3883167c1417d796f50c24e1f039f34a01"
PREFIX="coursework/assignment5-alignment/"

NOTES={
    "algorithm1_sft":"依次取已有问答对、计算给定问题下回答的交叉熵、更新策略。图中没有从学生采样并按答案验收的循环。",
    "algorithm2_EI":"文件名写 algorithm2，图内排印为 Algorithm 1。图画自我对弈、构造模仿目标、训练并重建专家；数学作业代码另外规定按答案奖励筛选。",
    "computational_cost_comparison":"JustRL 表4的截图片段；+1000 和 +191 表示接续已有权重的新增步数。勾选动态采样的行采用估计过滤率，末列标注近似预算。",
    "sft_volume":"左轴同时读 Pass@1 和 Pass@5，右轴读 General；图中相关系数为 −0.92、−0.80。核回 Xu 等原文图3左上面板。",
    "sft_eval_acc":"图例五条 raw 运行。128、256、512 三条线的结束横坐标依次更远，长曲线的末端并未全数超过较短曲线。",
    "sft_eval_format":"同样五组图例，格式通过率在前部迅速升高，此后多条线接近上界；与准确率曲线并列读才能分开格式和答案。",
    "sft_train_loss":"full 的粉色曲线延伸最远，前段快速下降、后段仍有尖峰；纵轴是训练 loss，源函数先对回答位置求和，再按样本求平均。",
    "sft_256_raw_vs_filter":"绿与红对比同为 256 的 filtered 和 raw，两条线大多重合，末端绿色略高。图中未给重复种子的误差条。",
    "sft_ei_Db_eval_acc":"G4、Ep4 三组，Db1024 的红色末端略高于 Db2048 绿色，绿色沿横轴延伸最远，不能把末端都当成同一步。",
    "sft_ei_Db_train_entropy":"Db1024 红线起始峰较高，三条曲线随后下移并出现局部回升，不同 Db 的训练记录数量不同。",
    "sft_ei_Db_train_loss":"Db512、1024、2048 的末端位置不同；绿色长曲线后部仍有成段抬升。高度与回答长度也有关。",
    "sft_ei_epoch_eval_acc":"图例固定 Db512/G4 比 Ep4、8、16。Ep8 中段回落，Ep16 延伸至更后，末端超过 0.70。",
    "sft_ei_epoch_train_entropy":"多轮训练的低熵区间较长，Ep16 也出现多次短暂抬升；横轴的 Step 不直接给出增加了多少条不同问题。",
    "sft_ei_epoch_train_loss":"Ep4 蓝线在较短横轴内振荡，Ep16 的长曲线中也有多个峰。重复使用同批保留回答会改变横轴跨度。",
    "sft_ei_rollout_eval_acc":"图例中 G1、G8、G16 均为 Db512；红线 G4 却是 Db1024。不能从四条线直接得出只改 G 的对照。",
    "sft_ei_rollout_train_entropy":"紫色 G1 曲线较短，G16 在约 1.25k 附近仍有一段回升；红色参照的 Db 同时改变。",
    "sft_ei_rollout_train_loss":"Db1024/G4 红线初期尖峰在其他曲线之上，Db512/G16 粉线伸到最右。纵轴是保留回答的训练损失，而非留出正确率。",
}
PAPERS={
  "structure":("https://aclanthology.org/2025.findings-emnlp.616.pdf","PDF 第 6 页，图3左上角与 RQ1"),
  "justrl":("https://arxiv.org/pdf/2512.16649v1","v1 PDF 第 6 页，表4和表注、过滤率段"),
}


def obtain(path,url,fetch,limit):
    if path.exists():
        return path.read_bytes()
    if not fetch:
        raise FileNotFoundError(path)
    with urlopen(url,timeout=60) as response:
        raw=response.read(limit+1)
    if len(raw)>limit:
        raise ValueError("source exceeds expected size")
    return raw


def fixed_sources(names,fetch=False):
    m=json.loads((HERE.parent/"manifests/datawhalechina--diy-llm.json").read_bytes())
    assert (m["repository"],m["commit"])==(REPO,COMMIT)
    items={r["path"]:r for r in m["files"]}
    sources={}
    helpers={}
    for name in names:
        key=PREFIX+name
        p=ROOT/".references"/REPO/key
        raw=obtain(p,f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/"+quote(key),fetch,items[key]["bytes"])
        assert len(raw)==items[key]["bytes"] and sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==items[key]["blob_sha"]
        if not p.exists():
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(raw)
        info=dict(blob=items[key]["blob_sha"],sha256=sha256(raw).hexdigest(),bytes=len(raw))
        if name.endswith(".png"):
            assert raw[:8]==b"\x89PNG\r\n\x1a\n" and raw[12:16]==b"IHDR"
            info.update(width=int.from_bytes(raw[16:20],"big"),height=int.from_bytes(raw[20:24],"big"))
        elif name.endswith(".py"):
            helpers[name]=ast.parse(raw.decode("utf8"))
        sources[name]=info
    return sources,helpers


def check(fetch=False):
    names=[*("images/"+k+".png" for k in NOTES),"README.ipynb","cs336_alignment/sft_helper.py",
           "cs336_alignment/sft_math_reasoning.py","cs336_alignment/sft_math_reasoning_ei.py"]
    sources,helpers=fixed_sources(names,fetch)
    expected_pdfs={"structure":"31c1bf6d32ef4a2b98d53ed9bb318e8dc7100dd6b1d62147fc29d359c8c58083",
                   "justrl":"39c0a56e728bc1f1a2220ef50a241924ffc6d011394e2bd29b369a8059cec6af"}
    paper_info={}
    for k,(url,scope) in PAPERS.items():
        p=ROOT/".references/part05-alignment-figures"/(k+".pdf")
        raw=obtain(p,url,fetch,30_000_000)
        assert raw.startswith(b"%PDF-") and sha256(raw).hexdigest()==expected_pdfs[k]
        if not p.exists():
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(raw)
        paper_info[k]=dict(url=url,read_scope=scope,sha256=sha256(raw).hexdigest())
    helper=helpers["cs336_alignment/sft_helper.py"]
    node,=[n for n in helper.body if isinstance(n,ast.FunctionDef) and n.name=="sft_microbatch_train_step"]
    scope=dict(torch=torch,Tuple=Tuple,Dict=Dict)
    exec(compile(ast.Module(body=[node],type_ignores=[]),"<pinned-sft-helper>","exec"),scope)
    x=torch.tensor([[-1.,-4.,-5.],[-2.,-3.,-4.]],dtype=torch.float64,requires_grad=True)
    mask=torch.tensor([[True,False,False],[True,True,True]])
    result,meta=scope[node.name](x,mask,8)
    assert result.item()==.625 and meta["microbatch_loss"].item()==5.
    assert torch.equal(x.grad,-mask.to(torch.float64)/16)
    ei=helpers["cs336_alignment/sft_math_reasoning_ei.py"]
    names={"GRAD_ACCUM","BATCH_SIZE","EXPERT_BATCH_SIZES","N_EI_STEPS","ROLLOUTS_PER_QUESTION","SFT_EPOCHS_PER_STEP"}
    config={n.targets[0].id:ast.literal_eval(n.value) for n in ei.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in names}
    assert config["BATCH_SIZE"]==4 and config["GRAD_ACCUM"]==8 and config["N_EI_STEPS"]==5
    examples=[]
    for kept in (0,12,13):
        micro=((kept+3)//4)*4
        steps,tail=divmod(micro,8)
        examples.append(dict(kept=kept,epochs=4,microbatches=micro,updates=steps,unstepped_microbatches=tail))
    return dict(commit=COMMIT,sources=sources,primary_sources=paper_info,visual_notes=NOTES,config=config,
                loss=dict(mask=mask.tolist(),example_nll=[1,9],example_mean=5.,position_mean=2.5,
                          backward_loss=result.item(),gradients=x.grad.tolist(),torch=str(torch.__version__)),
                candidate_counts={"Db512_G4":512*4,"Db1024_G4":1024*4,"Db512_G8":512*8},constructed_cases=examples)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--fetch",action="store_true")
    print(json.dumps(check(parser.parse_args().fetch),ensure_ascii=False,indent=2))
