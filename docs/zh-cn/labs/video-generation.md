---
id: lab-video-generation
title: 从轨迹算例到视频生成实验
description: 先在CPU上检验联合轨迹，再按固定数据划分设计小模型训练、真实视频模型比较和多GPU恢复。
kind: lab
part: 多模态生成实验
order: 126
prerequisites:
  - id: course-video-generation
    title: 怎样让生成的画面连续发生
    link: /zh-cn/course/16-multimodal/video-generation
  - id: course-python-install-environments
    title: 安装 Python、运行文件与隔离依赖
    link: /zh-cn/course/02-computer-python/python-install-environments
related:
  - course-flow-matching
  - course-video-time-evidence
  - resource-memory-ledger
hardware: A仅需Python标准库；B可用CPU；C与多GPU部分提供完整实验设计
code: labs/112-video-generation/README.md
sourceChecked: 2026-10-18
sources:
  - title: PyTorch历史版本安装说明
    url: https://pytorch.org/get-started/previous-versions/
    version: 采用2.9.1的Windows/Linux CPU安装源，不表示最新版本
  - title: NumPy 1.26.4发布包
    url: https://pypi.org/project/numpy/1.26.4/
    version: 本页环境示例采用Python 3.12
  - title: Pillow 12.0.0发布包
    url: https://pypi.org/project/pillow/12.0.0/
    version: 绘制与预处理首图，不下载生成模型
---

# 从轨迹算例到视频生成实验

一段视频里的每张图都画对了，运动就会正确吗？先不用生成网络，只让一个方块在四个位置之间移动。这足以构造一个反例：每一帧的分布一样，整段运动却完全不同。弄清这个反例后，再把“网络是否学会跨帧关系”变成一次有对照、有固定分母的实验。

本实验分四层。A可直接从标准库算例开始；B提供原创小模型、完整训练和评价设计；C提供三条真实模型路线的请求与运行协议；D把这些任务分配到CPU、单GPU和多GPU，并规定如何计时、失败与恢复。

| 层次 | 要回答的问题 | 产物 |
| --- | --- | --- |
| A：轨迹与机制 | 哪些差别来自联合关系、时间轴或公式约定 | 七组可核对的JSON结果 |
| B：原创小模型 | 增加时间联系，是否更容易完成指定运动 | 固定划分、训练检查点、采样数组、逐项指标 |
| C：真实模型方案 | 固定版本与输入后，三条路线各完成什么 | 96条请求、首图、运行与媒体读回记录 |
| D：资源与恢复 | 如何增加设备而不改变比较问题 | 工作分配、全局分母、状态与计时边界 |

六组 B 小模型训练已在 CPU 上完成。全部 15,360 段验证与留出输出都能读回，按预先设定的检测规则，没有一个预测帧可以报告方块位置。可以先看[真实预测和失败原因](/zh-cn/course/16-multimodal/video-generation#video-observed)，再重算。这是人工方块实验，C 的 96 条作者模型请求和多 GPU 执行仍未运行。[实验源码与证据目录](https://github.com/DocJlm/llm-from-zero/tree/main/labs/112-video-generation)

### 先下载一组能逐帧核对的结果 {#video-reader}

[下载方块运动实验包](/labs/video-motion/video-motion.zip)，解压后进入同时含有 `labs`、`docs` 和 `research` 的目录。先使用 Python 3.12 标准库运行下面两条命令，不需要训练模型。

```powershell
python -B -S -X utf8 labs/112-video-generation/b_read_splits.py
python -B -S -X utf8 labs/112-video-generation/b_read_motion.py
```

第一条按原规则重建两个版本的 4,680 帧。查 `train__test`，初版首帧交集是 0，全部画面交集却有 173 种。新版两项均为 0。第二条检查固定首帧组的 144 段真实输出和六段目标，显示一次预测的八份定位记录。先看每帧的 `area` 和 `box`，再看 `valid`。没有有效位置时，`horizontal_mae` 是 `null`。这时请看覆盖率，不能把空值抄成零误差。

如果想从保存的权重重新生成，按包内 `START.txt` 安装固定 CPU 依赖，再运行 `b_replay_motion.py`。包内只放六个已选检查点和一组联合条件输出。训练、其他场景和消融的完整记录在仓库中。两条路线都保留原始首帧，评分只看其余八帧。

## 1 先运行一个不需要模型的反例

在刚才解压的目录或完整仓库根目录打开终端。尚未安装 Python 时，先完成上方的环境先修课。

```powershell
python -X utf8 labs/112-video-generation/a_mechanisms.py --output labs/112-video-generation/results/my-a-run
```

不需要安装NumPy或PyTorch，也不会下载模型。`-X utf8`让Python用UTF-8处理文字；`--output`指定你的新结果目录。程序拒绝覆盖旧目录。再次运行时改用另一个名字，例如`my-a-run-2`，保留两次结果才能比较变化。

打开新目录的`report.json`，先看A01。它枚举两条完整轨迹与16条逐帧独立组合：前者运动全部合格，后者只有2条合格，比例为`1/8`。这不是随机训练出来的准确率，而是可以逐项数完的结果。

接着看A02和A05。A02把同一段视频放到两个噪声状态，帮助你区分“视频的第几帧”和“去噪的第几步”；A05计算注意力得分槽数。槽数乘以每个数的字节数，是某个张量的理论载荷，不包含模型、其他中间量与运行库开销。

七组输入、预期和独立推导分别在`a-inputs-v1.json`、`a-expected-v1.json`和`A_SPEC_V1.md`。先预测一项结果，再读实现，比只看到一排通过状态更能检验理解。课程中的[六个交互与六道题](/zh-cn/course/16-multimodal/video-generation)提供相同问题的逐步解释。

## 2 为B准备独立的Python环境

B需要NumPy与PyTorch；绘制数据拼图和C的首图还需要Pillow。下面以Windows、已安装的Python 3.12为例，使用一个尚不存在的`.venv-video`目录。不要把NumPy 1.26.4的安装命令直接套到任意新版Python上。

```powershell
py -3.12 -m venv .venv-video
.venv-video\Scripts\python.exe -m pip install numpy==1.26.4 pillow==12.0.0
.venv-video\Scripts\python.exe -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
.venv-video\Scripts\python.exe -c "import numpy, torch, PIL; print(numpy.__version__, torch.__version__, PIL.__version__)"
```

每条命令都直接指定环境里的Python，因此不依赖PowerShell是否允许激活脚本。CPU版PyTorch的安装源来自[官方历史版本说明](https://pytorch.org/get-started/previous-versions/)；版本号固定是为了记录比较条件。这里不需要`torchvision`或`torchaudio`，也不需要下载视频模型参数。Linux或macOS读者应按环境先修课及PyTorch对应平台说明选择解释器和安装命令。

安装后把打印的版本保存在自己的实验记录里。如果`py -3.12`找不到解释器，应先安装相应版本，而不是悄悄换一个解释器继续。安装环境与模型检查点是不同东西；两个环境能导入同一个库，不代表恢复训练会逐位一致。

## 3 先检查数据，再比较模型

B的每段数据有9张64×64的RGB图：给定首帧、方向和速度，预测后8帧。图中方块带一个黑色缺口，用于观察形状、朝向与运动。数据由规则绘制，不需要真实视频。

```powershell
.venv-video\Scripts\python.exe -X utf8 labs/112-video-generation/b_build_data_v2.py --output labs/112-video-generation/results/my-b-data
```

当前采用`B_DATA_CONTRACT_V2.md`的场景家族划分：160段训练、40段验证、40段常规测试、20段速度外推测试。改变方块起点却保留同一颜色与纵向位置，可能仍然在不同集合中出现相同中间帧。因此划分时把整个颜色与纵向位置家族放在一起，再审计全部帧，而不只比较首帧。

已有审计重构了两版数据的每一帧。旧版首帧不重叠，全部帧却重叠；v2在预定的五组集合比较中精确重复为0。测试集与速度外推集有意共用场景，只改变速度范围。零重复说明消除了这类直接重复，不能证明模型已经具备真实世界泛化能力。

生成新数据目录是为了观察和核对材料。下面的B程序仍读取配置里固定的`results/b-data-family-v2/clips.jsonl`并检查SHA，不会自动改用`my-b-data`。需要改变数据时，应另建协议并记录新身份，不能只替换文件。

比较的两种网络共享相同的空间部分。逐帧版有45488个参数，时间耦合版有45872个参数，多出的384个参数来自四层小时间卷积。时间卷积从零开始，使两者最初表示同一个函数；随后用相同训练预算观察新增联系的作用。不要把网络大小、初始化和训练步数一起改变后，只把差异归因于“使用了时间信息”。

## 4 把训练、选点和测试分开

完整配置在`b-experiment-v1.json`，推导与规则在`B_EXPERIMENT_DESIGN_V1.md`。计划使用两种架构、训练种子11/29/47，每个作业2000次更新；有效batch为8，微批为2。下面只展示其中一个作业，执行前应给它选择新的结果目录。

```powershell
.venv-video\Scripts\python.exe -X utf8 labs/112-video-generation/b_flow_experiment_v1.py train --architecture coupled --seed 11 --updates 2000 --micro-batch 2 --output labs/112-video-generation/results/my-b-coupled11
```

训练目标是从噪声走向未来8帧的直线路径速度；已知首帧不参加预测损失。每200步保存一个候选检查点。对这些预定候选逐一在验证集采样，再按成功率、有效定位误差、较早步数的顺序选点。若没有有效定位，误差按最差候选处理，不能把`null`变成0。

以下命令只演示第200步的一个候选，不能因为示例用了它就直接把它当作最终选择：

```powershell
.venv-video\Scripts\python.exe -X utf8 labs/112-video-generation/b_flow_experiment_v1.py sample --checkpoint labs/112-video-generation/results/my-b-coupled11/step-000200.pt --split validation --output labs/112-video-generation/results/my-b-val200
.venv-video\Scripts\python.exe -X utf8 labs/112-video-generation/b_flow_experiment_v1.py evaluate --samples labs/112-video-generation/results/my-b-val200 --output labs/112-video-generation/results/my-b-val200-metrics
```

冻结选点后，才分别使用`--split test`与`--split test_speed_ood`。四个固定采样种子101/103/107/109全部保留。若只展示最好看的种子，回答的就是另一件事。`--mode frame-only`、`motion-only`和`shuffled`用于条件消融，也不能用这些测试结果重新挑选主模型。

评价时同时记录定位成功率、有效定位误差、运动方向、首帧保真、掩码面积与包围盒以及目标颜色覆盖。背景占了大多数像素，单一平均像素误差可能奖励“什么都没画”的输出。面积与颜色覆盖是明确规则下的有限指标，也不等于完整的人类形状和画质评价。

不训练也能先检查评价器：

```powershell
.venv-video\Scripts\python.exe -X utf8 labs/112-video-generation/b_flow_experiment_v1.py controls --split validation --output labs/112-video-generation/results/my-b-controls
```

已有40个验证条件乘三类对照，共120项。真实目标成功率为1，复制首帧和反向轨迹为0；未来水平位置MAE分别为0、6.75、13.5。这些是已知规则构造的对照，不是学习模型的成绩。

## 5 恢复训练时保留哪些东西

只保存网络参数，不能重现下一次更新。还要保存优化器状态、步数、随机数发生器和数据身份，并保持代码、配置、设备和环境一致。下面从第200步恢复，续跑到总计400步；`--updates 400`不是再增加400步。

```powershell
.venv-video\Scripts\python.exe -X utf8 labs/112-video-generation/b_flow_experiment_v1.py train --architecture coupled --seed 11 --updates 400 --micro-batch 2 --resume labs/112-video-generation/results/my-b-coupled11/step-000200.pt --output labs/112-video-generation/results/my-b-resume400
```

上面的单次命令校验代码、配置、数据和 torch/device 身份，恢复时仍需手动保持 `--micro-batch 2`。本次六组正式训练另用 `b_cpu_train.py` 给每个检查点附上包含微批大小的运行记录，并在加载时核对。两个架构都用种子 11 在新进程中从第 200 步续跑至第 400 步，逐步记录与最终训练状态分别一致。改变硬件、软件环境或批次分法仍需另验。

`results/b-design-first-v1/after-step1.pt`只是一步检查样本；同目录两个`deliberately-`文件是刻意制作的拒绝测试材料，不能作为训练好的模型使用。查看既有证据不需要重新运行全部历史检查。

## 6 C的96条请求怎样成为一次公平比较

C设计采用SVD图生视频、CogVideoX原5B文生视频和原5B图生视频，各32条请求。原5B路线固定官方SAT `v1.0`提交`4aebdb4`，不能把后期1.5主分支的构造器与旧配置混搭。版本、预处理、潜变量缩放、CFG与采样状态在`C_RELEASE_CONTRACT_V2.md`及`C_EXPERIMENT_DESIGN_V1.md`中逐项约定。

下载[多模态实验的计划与定位包](/labs/multimodal-plan-inputs/multimodal-plan-inputs.zip)并解压，在能看到 `START.txt` 和 `labs` 的目录打开终端。本步只需 Pillow 12.0.0。使用前面准备的环境时，请将命令开头换成该环境解释器的实际路径。运行后可检查首图、预处理图像和请求清单。

```powershell
.venv-video\Scripts\python.exe -X utf8 labs/112-video-generation/c_job_plan_v1.py --output labs/112-video-generation/results/my-c-plan
```

它不会加载权重，也不会生成视频。打开`requests.jsonl`应看到96个唯一请求；运行状态仍是`not_started`。`runtime-template.json`把模型文件身份、加载、生成、媒体读回、失败和测量字段留给实际执行。没有测量的值保留`null`，不填估算速度冒充实测。

三条路线各自的输入限制与采样条件不同，先在各路线内比较固定输入和种子，再解释跨路线差异。CogVideoX的两种CFG策略也要分别报告。SVD的`fps_id=6`是模型条件，不能直接当作输出容器帧率；所采用原入口没有显式传保存fps。设计要求实际接入7fps输出适配并读回媒体，同时保留原水印与过滤器。

CogVideoX的49帧按8fps输出，覆盖时长为49/8秒，首末时间戳间隔为48/8秒。设计中两个自定义32帧评价窗口为0—31与17—48，有15帧重叠；局部窗口之外，还要检查整段身份、事件与失败。它们不是原版完整VBench或VBench-Long成绩。

执行真实模型路线还需按合同准备许可允许使用的参数文件、依赖和模型入口，接入完整采样状态恢复及媒体读回。请求清单生成成功只表示输入计划成立，不表示这些环节已完成。

## 7 从CPU到多GPU，保持比较问题不变

`D_RESOURCE_AND_RECOVERY_V1.md`给出完整资源设计。CPU可以做A、数据审计、B的小规模检查与评价器对照；单GPU可按所选模型和实际可用资源安排完整作业。资源是否足够应由运行中的峰值和失败记录回答，不能仅凭latent文件很小推断显存需求。

多GPU推理最直接的分工是每张卡放一份模型，按固定请求id处理不同请求。这提高总吞吐，但不会让单个装不进显存的模型自动装进去。完成后核对96个id无重复无遗漏，每条请求最多两次尝试，包含首次；失败也进入汇总。

数据并行训练则要保持有效batch与损失分母。B的有效batch为8，两卡各4段、四卡各2段、八卡各1段是不同分配方式；各rank有效数量不等时，不能直接平均局部均值。某个rank没有有效样本时仍需按一致顺序参加通信，全局有效数量为0时一致跳过并记录。现有B程序是单进程入口，D的多卡方案需另行实现和执行。

恢复时记录所有rank状态、分片映射与随机流，避免每卡复制同一随机状态后重复生成噪声。计时分别记录加载、首次可观看输出、稳定生成、解码与保存；有重叠窗口时，吞吐只计算新增帧。得到这些记录之后，才适合比较不同设备安排是否解决了原来的问题。


继续阅读：[混元视频模型](/zh-cn/models/hunyuan-video)、[HunyuanVideo带读](/zh-cn/papers/hunyuan-video)、[Video 1.5带读](/zh-cn/papers/hunyuan-video15)与[纸船转弯实验](/zh-cn/labs/turning-boat)。先备概念见[视频生成](/zh-cn/course/16-multimodal/video-generation)、[视频时间证据](/zh-cn/course/16-multimodal/video-time-evidence)与[Flow Matching](/zh-cn/course/16-multimodal/flow-matching)。

## 8 交回一份能复查的记录

从A开始的读者可以交回输入、输出与一段解释：为什么边缘分布相同仍不能保证正确运动。完成B时，再加入训练条件、验证选点规则、全部测试种子、失败分母和恢复记录。采用C/D方案时，还要提交参数与源码身份、媒体读回结果、每次尝试及完整计时边界。

每项结论都应能指出相应记录：解析反例用枚举，机制正确性用有限检查，模型表现用规定样本上的实际结果，资源结论用明确定义的测量。需要回到推导时，沿[视频生成课程](/zh-cn/course/16-multimodal/video-generation)中的联合关系、条件续接与评价部分逐一核对。

## 画出了外接框就算定位成功吗 {#frame-counts}

回到[开头下载的方块运动实验包](#video-reader)。在解压目录的 `labs/112-video-generation` 中，紧挨着 `b_read_motion.py` 新建 `frame_reasons.py`，把下面的代码复制进去。让程序对同一帧把没过的条件写在一起，避免加总时重复数帧。

~~~python
from collections import Counter
from b_read_motion import check

counts = Counter()
for name, clip in check().items():
    for frame in clip["frames"]:
        box = frame["box"]
        if box is None:
            reason = "empty"
        else:
            x0, y0, x1, y1 = box
            missed = []
            if not 30 <= frame["area"] <= 90:
                missed.append("area")
            if not 6 <= x1 - x0 <= 10:
                missed.append("width")
            if not 6 <= y1 - y0 <= 10:
                missed.append("height")
            reason = "+".join(missed) or "valid"
        counts[name.split("-")[0], reason] += 1
for key in sorted(counts):
    print(*key, counts[key])
~~~

回到能看见 `labs` 的目录执行。程序只读固定的首帧组，核对像素、外接框和标记，再统计其余八帧。没有重新生成视频。

~~~powershell
python -B -S -X utf8 labs/112-video-generation/frame_reasons.py
~~~

<details class="check-question"><summary>独立路线有 72 段，每段九帧，为什么只统计到 576 帧？</summary>

首帧是给定条件。每段只有八帧是预测，72 乘以 8 得 576。两条路线合计 1152 帧。若把给定画面也算进去，就会让生成结果混进 144 帧原件。

</details>

<details class="check-question"><summary>把面积的要求完全拿掉，会救回几帧？</summary>

零帧。独立路线有 16 帧面积和高度没过，1 帧面积和宽度没过，559 帧三项都没过。耦合路线有 8 帧面积和高度没过，568 帧三项都没过。没有单独一行 `area`。每帧即使免查面积，至少还有一边的长度不合格。

</details>

<details class="check-question"><summary>没有 empty，也没有 valid，横向平均误差能写零吗？</summary>

每帧都找到过符合颜色范围的像素，因此都画得出框。没有一帧同时满足三个要求。有效帧占比能写 0/1152，以有效帧数为分母的误差却无从计算。若想另按全部框计算，应另起一列，把新规则和错误定位的例子一并留下。

</details>
