---
{
  "id": "lab-music-hierarchy",
  "title": "Lab142：一拍八层，怎样接成一段声音",
  "description": "把时间帧、码本深度、连续隐藏态与分窗拼接分别算清，再用原创材料检查。",
  "kind": "lab",
  "part": "开放模型与研究实验",
  "order": 156,
  "sourceChecked": "2026-10-23",
  "prerequisites": [
    {
      "id": "model-minimax-music3",
      "title": "MiniMax Music3：层次音乐生成",
      "link": "/zh-cn/models/minimax-music3"
    }
  ],
  "related": [
    "model-minimax-music3",
    "paper-minimax-music3"
  ],
  "sources": [
    {
      "title": "Music3固定模型卡与配置",
      "url": "https://huggingface.co/MiniMaxAI/MiniMax-Music3/tree/fbdf52fbaaca799592917417eb05f1899f1255ec",
      "version": "HF卡235行、配置与许可已读；能力说明/程序预算/输出格式分开"
    },
    {
      "title": "Music3发布稿",
      "url": "https://www.minimax.io/blog/minimax-music-3-0-next-generation-open-weights-production-ready-versatile-music-model",
      "version": "技术段落与所列案例行段选读；Qwen3.5与模型卡Qwen3差异保留；音频未作听评"
    },
    {
      "title": "固定Diffusers实现",
      "url": "https://github.com/huggingface/diffusers/tree/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/src/diffusers/modular_pipelines/minimax_music3",
      "version": "七个Music3模块全读；574隔离检查明确替身，不称完整模型运行"
    },
    {
      "title": "固定端口文档",
      "url": "https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/docs/source/en/api/pipelines/minimax_music3.md",
      "version": "原生44.1kHz与服务32kHz重采样、实际部署方式和步数合同"
    },
    {
      "title": "Music3代码仓库固定说明",
      "url": "https://github.com/MiniMax-AI/MiniMax-Music3/tree/945655064d59b98004dd70002e7eb5c8c6e11373",
      "version": "GitREADME与HF逐段映射去重及差异阅读；两卡参考拓扑不等同所有后端"
    }
  ],
  "code": "labs/142-music-hierarchy/README.md",
  "hardware": "标准库CPU；可选NumPy/PyTorch/Pillow；完整CPU至8GPU设计",
  "goals": [
    "区分时间和码本深度的因果性",
    "检查训练集码本拟合与数据划分",
    "核对跨窗裁切、梯度和恢复"
  ]
}
---

<script setup>
import { withBase } from 'vitepress'
</script>

# Lab142：一拍八层，怎样接成一段声音

先读[Music3专题](/zh-cn/models/minimax-music3)，再用原创数据把每一步展开。

## 1. 先把同一个短动机换一种演奏方式

四个音符可以先由柔和的合成音色演奏，再换一组谐波；同样的动机还可以调整速度，把AB结构改成ABA，或交换左右声道。这里先用程序生成这些条件明确的例子，再观察量化与生成模型分别改变了什么。

本实验有三层：标准库做残差量化和Music3窗口算术；NumPy仅用训练集拟合码本；PyTorch训练原创小型全局/局部模型与连续特征Flow。真实Music3需要自己的模型与运行环境，本包没有它的权重。

下载[Lab142完整练习包](/labs/142-music-hierarchy/music-hierarchy-v1.zip)，用[SHA256清单](/labs/142-music-hierarchy/SHA256SUMS.txt)核对；也可查看[独立说明](/labs/142-music-hierarchy/README-v1.txt)及[来源与许可](/labs/142-music-hierarchy/SOURCES-v1.txt)。以下命令在解压后的目录执行。

## 2. 世界整体分组，两份描述不会变成两个独立样本

192个世界来自4动机×3速度×2结构×4音色×2声道安排。A、B各8拍，ABA为24拍。事件先用有理数记时间，再映射采样点；特征25Hz，每世界160–400帧。八维特征分别描述音高、包络、三个谐波系数、声像、合成打击声与段落标记，是教学控制量，不是Music3潜在表示。

世界按固定哈希整体分为128训练、32开发、32测试。每世界有简短和结构化两份描述，共384请求；两种描述对应**相同数值条件**。当前小模型读的是这些数值条件，不是自然语言分词结果，因此不能拿它比较提示格式理解能力。训练每世界只进入一次样本池，评价按世界配对，不把两个格式当独立观测。

```bash
python -B build-data.py --output my-data
python -B check-data.py --data my-data --output my-data-check
python -B run-reference.py --output my-reference
python -B resource-budget.py --output my-budget
```

每次使用新的输出目录。数据校验拒绝15类错误，包括布尔索引、跨划分、错误事件采样点、篡改内容后重算SHA，以及重复JSON键。

## 3. 先选一个中心，再编码剩下的差值

对向量x，第一层选中心q₀，剩下r₁=x−q₀；下一层再为r₁选中心。八层之后应该满足：

$$
x=\sum_{j=0}^{7}q_j+r_8.
$$

`rvq-example.json`使用手写码本，其中包含零向量，故多加一层时可以选择不变，残差不会被迫增大。拟合码本没有这条逐样本保证，应该查看真实各层误差，不把两种情况混为一谈。

安装NumPy后，运行实际训练集拟合：

```bash
python -m pip install numpy==2.3.5
python -B fit-codebooks.py --data my-data --output my-codebooks
python -B check-codebooks.py --data my-data --codebooks my-codebooks --output my-codebook-check
```

首层16中心，后七层各8中心，每层10轮Lloyd更新；只使用128个训练世界的32620个特征向量。初始中心取固定训练行，空簇按误差最大、行号稳定的规则补齐，实际迭代误差与替换记录都保存在`codebooks.json`。检查将开发/测试数组单独污染后直接调用拟合函数，确认码本不变；这些污染数组本身不会通过数据校验器。

192世界的重建加残差与原向量最大差约2.22×10⁻¹⁶。它证明数值分解和保存的编号一致，不证明量化误差为零，更不证明声音好听。

可查看[实际拟合码本与80轮记录](/labs/142-music-hierarchy/codebooks-v1--codebooks.json)、[逐世界量化误差](/labs/142-music-hierarchy/codebooks-v1--quantization.json)和[独立校验结果](/labs/142-music-hierarchy/codebook-check-v1--results.json)。

### 平均误差降了，哪一帧反而变差 {#residual-rise}

拿测试世界 W0050，从 0 数到第 132 帧。已经用了六层码本，每一维残差先平方，再对八维取平均，得到约 0.00005500。第七层有八个候选中心。假如这一层也可以什么都不做，先把 0.00005500 写在纸上，再看有没有比它更小的数。

为了看清差别，下表把误差都乘了 100 万。原来那条线现在是 **55.00**。

| 编号 | 误差 | 编号 | 误差 |
|---:|---:|---:|---:|
| 0 | 197.88 | 4 | 75.37 |
| 1 | 63.77 | 5 | 100.58 |
| 2 | 81.59 | 6 | 64.51 |
| 3 | **61.55** | 7 | 265.75 |

选中编号 3 完全符合最近中心规则，可 **61.55 仍比 55.00 大**。这个码本里没有零向量，也没有跳过按钮。给一个残差找出八个候选中最近的中心，并不保证这个中心比原点还近。

把测试集 8,823 帧都算一遍，从第六层到第七层，逐帧平均误差由 59.32 降到 37.72，仍按上表的倍数显示。可其中有 **2,044 帧**的误差变大了。只看 `quantization.json` 的逐世界均值会漏掉这一现象。下面这段放在实验目录，沿用前面生成的 `my-data` 与 `my-codebooks`，可以重新数一遍。

~~~python
from pathlib import Path
import json
import numpy as np

books = json.loads(Path("my-codebooks/codebooks.json").read_text("utf-8"))["books"]
raised = total = 0
with open("my-data/worlds.jsonl", encoding="utf-8") as stream:
    for line in stream:
        world = json.loads(line)
        if world["split"] != "test":
            continue
        r = np.array(world["features"])
        for book in books[:7]:
            centers = np.array(book)
            before = (r ** 2).mean(axis=1)
            errors = ((r[:, None, :] - centers) ** 2).mean(axis=2)
            r = r - centers[errors.argmin(axis=1)]
        after = (r ** 2).mean(axis=1)
        raised += int((after - before > 1e-14).sum())
        total += len(r)
print(raised, total)  # 2044 8823
~~~

循环结束时，`before` 留的是进入第七层前的误差，`r` 留的是用完第七层的残差。这里给浮点数留了极小的比较余量。只把误差增大超过这个余量的帧计入。

## 4. 时间向前走，深度也要遵守先后 {#causal-prefix}

原创AR模型145864参数：全局2层、局部1层、宽64、4头、FFN128。全局只看到之前完整帧；每帧的局部分支先看全局状态，再看c₀、c₁……，依次预测下一码本。当前c₇不能倒流进预测本帧c₀至c₇的状态。

教师强制时，把不同帧的局部短序列合并为一个批次计算；采样时则一帧一帧、一码本一码本生成。因此教师强制的一次局部forward，不能直接拿来推算采样调用数。这里采样重新计算全局前缀，没有生产KV缓存；它使用已知长度，不实现Music3的预备帧/EOS或CFG。那些生产规则由标准库参考与研究记录单独讲解。

Flow为76785参数，接收一份全局和七份局部隐藏态，学习融合后预测八维特征速度；它可以联合看一段时间的特征。`mean`固定平均权重，参数少8个；`codes`改用冻结AR的码本嵌入。不同分支可见的信息不同，不能把所有差异只归给“连续或离散”这一名称。

```bash
python -m pip install -r requirements-cpu.txt
python -B check-model.py --data my-data --codebooks my-codebooks --output my-model-check
```

诊断覆盖两级因果性、padding、不同长度微批的全局分母、两项有限差分，以及带dropout的优化器/RNG恢复；18类坏检查点被拒绝。两模型各最长连续3更新，含恢复重放合计12更新。一次最终诊断19次AR整段调用、12次Flow调用；AR内部的global/local计数不要再加一遍。

初次隐藏状态检查使用逐位相等，因带梯度与无梯度执行路径约6.66×10⁻¹⁶的舍入差异失败；最终明确使用1e-10绝对容差，原失败保存在研究记录。检查点恢复要求旧优化器快照不被共享张量改写。

<MusicHierarchyLab />

[模型诊断结果](/labs/142-music-hierarchy/model-check-v2--results.json)、[浮点差异复现](/labs/142-music-hierarchy/causality-diagnostic-v1.json)和[CLI恢复对照](/labs/142-music-hierarchy/cli-resume-check-v1.json)分别保留各自范围。

给纸上的格子标两套编号。横向按时间排，纵向按同一时刻的编码层排。再对照[怎样填写一张声码表](/zh-cn/course/16-multimodal/speech-generation-dialogue#_4-把声音写成一张待填写的编号表)，问“上一格”指上一时刻，还是同一时刻已经写出的另一层。两者决定了不同的可见范围。

## 5. 一个交界处有四种不同操作 {#overlap-crops}

`window-examples.json`计算Music3固定端口的200帧窗口、100帧步长。跨段传递取[L−344,L−172)，不是最后172个位置；去噪期间混合旧状态，结束后恢复旧潜在；波形又按左86、右258裁切。

300帧分两窗，301帧分三窗。7500帧的74窗按固定取整与裁切，得到13247488个44.1kHz采样，约300.397秒。这是几何计算，不是模型生成时长实测。参考程序实际检查502帧数方案、32个手写RVQ算例、7组常速Flow、9组预备帧/EOS计数、2个歌词合同，以及10个拒绝用例。

Music3的30步Flow在默认两分支CFG下每窗需要60次主干预测；本包微型Flow不使用CFG，指定4步就调用4次。端口不同，不能把一个数字套给另一个。

<MusicWindowLab />

[窗口逐项结果](/labs/142-music-hierarchy/reference-v1--window-examples.json)和[参考程序](/labs/142-music-hierarchy/reference.py.txt)可离线核对。

## 6. 先核对程序信号，再安排听评

```bash
python -m pip install -r requirements-media.txt
python -B render-material.py --data my-data --world 0 --output my-material
python -B check-material.py --material my-material --output my-material-check
```

![原创程序信号的左右声道包络](/labs/142-music-hierarchy/material-v1--waveform.png)

<audio controls preload="none" :src="withBase('/labs/142-music-hierarchy/material-v1--motif.wav')" aria-label="Lab142原创程序信号，非神经模型生成" style="width:100%;max-width:100%"></audio>

可直接下载[原创WAV](/labs/142-music-hierarchy/material-v1--motif.wav)与[完整解码数值检查](/labs/142-music-hierarchy/material-check-v1--results.json)。

示例W0000为90BPM、AB结构，生成85333个8kHz双声道PCM16采样，约10.666625秒。图上前后段左右能量交换来自显式声道安排。检查完整解码WAV、数值音高和声道能量；这些检查不替代实际听辨。

`synthesis.py`是确定性谐波/包络渲染器，不是学习式声码器。它可以用`render-material.py --sample my-sample/sample.json`把模型特征转换为程序声音；超出物理范围的控制值会裁切，并记录裁切次数。评分始终使用未裁切特征，不能用裁切隐藏失败。

## 7. 完整训练入口与实际小结果分开 {#full-design}

要比较本实验的小模型与公开配置，先用[模型卡带读中的矩阵计数](../papers/minimax-music3#matrix-count)核清输入表、输出头和每层的投影。同样叫“参数数目”，也要注明统计的是一个部件还是整个系统。

完整方案见[独立八节设计](/labs/142-music-hierarchy/training-design-v1.txt)。下面是可选的完整CPU路线，可分别换seed142/143/144：

```bash
python -B train.py --data my-data --codebooks my-codebooks --stage AR --steps 2000 --seed 142 --output my-AR
python -B train.py --data my-data --codebooks my-codebooks --stage Flow --ar-checkpoint my-AR/checkpoint.pt --steps 1000 --seed 142 --output my-Flow
python -B sample.py --data my-data --codebooks my-codebooks --ar-checkpoint my-AR/checkpoint.pt --flow-checkpoint my-Flow/checkpoint.pt --world 0 --frames 267 --steps 20 --output my-sample
python -B score-samples.py --data my-data --samples my-sample/sample.json --output my-score
```

训练入口每100步和本次结束时计算开发集的教师强制目标，保存其世界数和裁切范围。它不是生成音乐评分；完整评价还需全样本采样、失败分母、拍点/结构指标和听评。`--stop-after`在更新结束后暂停，使用相同计划参数和`--resume`写入新目录恢复。

连续运行与一步后恢复的AR/Flow两步轨迹、权重、优化器和RNG已逐项一致。包内烟雾记录只训练AR和Flow各2更新，并用8帧、4Flow步跑一次采样。W0000属于训练集，八帧未裁切特征MSE约0.891，音高控制误差约88.32半音，不能称学会了音乐。某个短前缀的段落阈值准确率为1，也不代表整首结构正确。该采样仅使用数值条件和新采样码，不把目标编号或目标特征送入生成循环。

### 1. 把问题拆成可核对的三条路线

A检查文本合同、残差量化、层次生成循环、隐藏状态融合、时间对齐和分窗裁切；B训练原创微型层次模型与连续合成器；C在条件具备时运行固定Music3检查点。A的成功不代表B学会音乐，也不代表C的真实听感。

预登记来源提交、数据划分、歌词/描述、种子、码本、停止预算、CFG、窗口和失败处理。核心问题是：全局沿时间建模、局部沿深度建模是否改变长短依赖的学习；连续隐藏状态是否提供了离散编号以外的信息；窗口交接怎样改变边界误差。每次对照只改变一个因素。

### 2. 原创数据和不泄漏的划分

本包Lab142，以4个原创四音动机×3个速度（90/120/150 BPM）×2种结构（AB/ABA）×4种合成音色×2种声道安排，得到192个世界。A和B各有8拍，ABA共24拍；事件时间先保留有理数，再按目标采样率取整，不能逐拍独立四舍五入后累计漂移。

动机只使用程序定义的短音符排列，不引用现成旋律、录音、人声或上游示例歌词。以正弦谐波、包络和合成打击声生成8kHz立体声教学目标；另存25Hz八维控制特征：归一化音高、包络、三个谐波系数、声像、合成打击声和段落标记。它们来自程序条件，不冒充从录音实测的分析结果。保存“原创程序信号”标签，不当作神经模型生成。真实Music3输入另写原创歌词与描述，不以他人歌手身份作为控制变量。

按world_id固定哈希分128/32/32训练/开发/测试，所有条件版本、裁切窗口和派生特征跟随世界，不跨集合。报告各划分的速度/结构/音色分布，不见到结果后重抽。三组共享描述格式，不能称未见模板泛化；如要测新结构，另预登记持出结构，不能混用同一成绩。

### 3. A：标准库与CPU检查

先构造8维向量和8层手写码本，逐层选最近中心并减去残差，验证“原向量=各层重建之和+最后残差”。第一层与后七层的词表大小分开，拒绝越界ID、布尔整数、重复world、非有限值和重算SHA后的非法内容。手写码本只用于算术；B中的数据拟合码本必须只看训练集合。

输入检查保存原文、规范化文字和实际token计数，覆盖标签同一行丢字、大小写、空白、5000边界、未知角色及重复ID。上游字符计数替身只能验证控制流，不能提供真实BPE计数；真实分词器检查需要本地固定词表与实际编码结果。

复查预备迭代、提前EOS、两CFG行、七个深度前缀和1/√8反馈。以1/199/200/201/300/301/7500/9000帧核窗口、floor长度、172传递与86/258裁切；位置填入唯一编号，检查错位、重复和丢失。调度器核t从0到1、N次更新和常速解析终点，分别统计有条件/无条件调用。

现有574项研究检查使用已读函数及显式替身；没有实例化真实Qwen、局部网络、Flow主干或声码器。便携实验应提供独立实现与参考结果，不把上游源码打包为原创。

### 4. B：码本、模型和完整训练

训练侧从8维连续特征开始拟合RVQ：首层16中心，后七层各8中心，训练集固定初始样本与10轮Lloyd更新；空簇使用预登记的最大误差训练样本替换，保留码本SHA和训练分母。开发/测试只编码不更新。先报告量化重建误差，再报告生成模型，避免把码本瓶颈归给语言模型。

全局模型已实现2层、隐藏64、4头、FFN128；局部模型1层、隐藏64、4头、FFN128，8层码本各有嵌入和输出头。每帧先预测c0，再在深度轴预测c1…c7；全局前缀只看到之前完整帧，局部不能看未来码本。全局和七个局部64维隐藏态按学习权重融合，投影到32维条件。实际AR共145864参数，隐藏态Flow共76785参数。B使用数值条件、固定长度且没有CFG或生产KV缓存；教师强制把局部前缀并行计算，采样则重新计算全局前缀和七次局部步骤。不能用B的调用次数替代A中的Music3计数。

先用教师强制训练层次模型，按有效帧计算首码本交叉熵、按有效残差码数计算其余七层损失，两项等权相加。预设seed142/143/144、2000更新、有效batch8、AdamW lr3e-4、betas(.9,.95)、weight_decay.01、clip1、固定学习率。每100步记录训练与固定开发集指标，最终使用预登记的2000步产物，不从测试选最佳模型。

第二阶段冻结层次模型，用教师强制产生的隐藏状态训练2层宽64的小型Flow网络，目标为8维连续特征；t在[0,1)均匀取样，x_t=(1−t)ε+t·x，速度目标x−ε，按有效目标标量平均平方误差。预设三seed各1000更新，同batch/优化器。对照为连续隐藏融合、仅离散码嵌入、均匀融合，保留参数数和数据进度；mean少8个权重。codes分支可以访问当前全部八码，隐藏状态的最后局部状态尚未读取c7，且包含全局历史；必须说明这个信息范围差异，不能将结果只归因于表示是否连续。明确教师强制条件与真实采样条件的分布差异。

声音输出先用确定性的谐波/包络合成器把预测特征转成8kHz波形，另列为“程序声码器”；可选学习式波形解码器另开配置，不能把程序合成称为复现Music3 Flow-VAE。正式完整训练前仅做不超过3步的梯度/恢复诊断，不把它写成完整训练或质量验证。

### 5. 单GPU与真实Music3路线

固定HF fbdf52fbaaca799592917417eb05f1899f1255ec、Diffusers d035dcd7cc7c88e0a154609b62887d50bba9fdc2。逐组件核最终解析revision；索引中的revision=null不能当完整锁。旧qwen_7B配置与新language_model目录分开，不照页面自动生成的图像DiffusionPipeline示例运行音乐管线。

先登记3条原创短请求、seed0/1/2、同样时长上限和候选次数，保存实际拼接文字、token计数、每帧码与隐藏状态来源、真实EOS位置、chunk_starts、输出采样率/样本数/声道/PCM类型。比较短自然描述与人工结构化描述时，保持同样信息量；不额外给某组正确节奏再把差异全归给提示格式。

使用默认30 Flow步及1.7 CFG作为一组，随后只改变步数为10/20或CFG为1，分别报告调用次数。原生44.1kHz与真正重采样的32kHz保存为两个派生物；文件头、全部解码、试听和指标各自记录。失败、提前EOS、空结果、OOM与越界输入都计入登记分母，不自动重试挑最好听的版本。

资源先从公式核：全局配置/索引参数8584475648，局部配置公式646025216，条件编码器25167881；Flow权重索引总字节9727623680只作源元数据，按F32解释为2431905920参数的估计，未读取权重不能升级为逐张量dtype验收。权重、两行CFG的KV、连续隐藏状态、窗口激活、CPU offload各自列项，不能把2100bit/s码本信息量当运行内存。

单GPU可先运行B。执行C前按实际后端选择常驻、CPU offload或分层搬运，并记录CPU内存和数据传输。作者的8/22/24GB示例只作为选择起点，不当作本实验测得峰值。计时同步GPU，加载/编译单列，固定请求集重复5轮，报告失败、p50/p95及端到端时间，不仅报告DiT某一步。

### 6. 2/4/8 GPU扩展

B采用DDP，保持全局batch8、参数初始化、数据顺序、噪声和t一致。首码本、七层残差与Flow的有效分母分别all-reduce；默认平均梯度的DDP使用world_size×本卡分子/全局分母，不再多除一次world_size。校验尾批、空有效目标rank、梯度累积与恢复后的数据游标。

C首先使用请求并行：同一世界的不同seed分派到卡，记录吞吐而不宣称降低单条延迟。其次才是不同组件的流水安排：全局/局部与Flow/声码器分设备时，保存隐藏状态传输、队列、驻留和失败回收。原仓库“两卡”描述不能直接当成当前Diffusers已经实现的自动分布式功能。

若所选后端提供张量/序列并行，先查实际支持的层、整除约束与通信拓扑，再逐级2/4/8卡运行；不支持时记录该分支不可执行，不自行声称有线性加速。比较配置若改变精度、offload或候选预算，要单独成组。

### 7. 恢复、评价和反例

每个run保存生成器/码本/代码SHA、划分、条件、优化器、RNG、数据游标、梯度累积状态与学习率。本包实现优化步结束时的训练恢复；sample.py尚不提供采样中途恢复。扩展采样恢复需保存已生成码、当前帧/深度和RNG；采用生产KV/CFG的后端还要保存缓存与两条CFG状态。生产分窗Flow恢复保存当前窗、网格位置、噪声、旧潜在/条件传递和已完成片段。核对重放结果，也核对载入优化器后旧快照未被共享张量改写。

A检查编号和采样长度；B报告首码本准确率、各残差层交叉熵、特征误差、音高/拍点/声道事件及跨窗边界差；C报告歌词可辨认与完整度、节奏、段落配器、结构持续性、自然度及可听伪影。ASR或频谱误差只能提供其中部分证据，不能代替音乐听感或实际试听。

听评固定盲序、量表、评分人数与分歧处理，按world进行配对bootstrap，不把同一世界的多个配对版本当独立样本。使用全部预登记输出和失败分母。反例包括同一行标签丢词、交换两个码本偏移、把局部深度当时间、漏预备帧、错误速度符号、直接拼窗口及只改WAV文件头。

### 8. 交付范围与检查顺序

便携包提供原创数据/信号生成器、严格校验器、独立RVQ与窗口算术、微型训练/采样入口、资源估算、完整配置和真实小结果；排除上游快照、第三方歌曲、模型权重、环境和凭据。标准库部分与可选NumPy/PyTorch/音频库分开；解压到中文和空格路径真实运行，拒绝覆盖已有输出。

设计、A算术、微型梯度恢复、完整训练、真实检查点、GPU并行、完整文件解码和实际听辨各有独立状态。只有实际产生的数据才进入结果图与性能表。完整训练和GPU路线应在资源与记录条件具备后执行，并分别保存结果；不能用短诊断代替完整训练。

本包已落实192世界/384请求、训练集RVQ、552项独立参考、两级小模型/Flow和训练采样入口。有限模型诊断各阶段最长3更新；烟雾训练AR/Flow各2更新，样本仅训练集8帧，不能称完整训练或音乐质量。新WAV只做程序解码与数值核查，不同材料的试听记录不能相互替代。

## 8. 六个自查问题

<details><summary>有384条请求，为什么训练与评价仍以192个世界分组？</summary>

两份描述是同一世界的配对版本，且小模型读取相同数值条件。把它们拆到不同集合会泄漏同一目标；把它们当独立样本会虚增样本量。
</details>

<details><summary>重建加残差等于原向量，是否意味着量化无损？</summary>

不是。真正只保存编号时通常没有保存残差。恒等关系检查了分解过程；量化失真要单独计算最后残差或重建误差。
</details>

<details><summary>局部预测c₇时，能提前看到c₇自己的嵌入吗？</summary>

不能。预测c₇的最后输入是c₆；如果提前放入c₇，就会把答案泄漏给预测器。c₇完成后才参与后续时刻的整帧反馈。
</details>

<details><summary>为什么两种长度的微批不能直接平均各自loss？</summary>

有效帧数不同，局部均值对应不同分母。应累计首码本分子除全局帧数，残差分子除全局有效残差码数，Flow则按有效特征标量归一化。
</details>

<details><summary>复制末尾172位置，再直接拼WAV，会错在哪里？</summary>

固定参考取的是末尾前一段[L−344,L−172)。复制、逐步混合、结束恢复与86/258裁切各有职责；少掉任何一步都可能造成重复或边界错位。
</details>

<details><summary>程序能够写出WAV，是否已经完成音乐生成质量验证？</summary>

没有。原素材是规则合成信号，模型样本也只是短特征序列。有效文件、数值误差、结构遵循与真实听感需要各自的证据。
</details>
