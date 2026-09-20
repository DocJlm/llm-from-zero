# Lab39：训练稳定性与继续预训练

实际训练两个很小的字符语言模型接口，记录每一步的损失、梯度、学习率和参数移动；再从各自的共同检查点比较“只看新领域”与“一半旧数据重放”。没有下载权重/数据集、外部API或GPU运行。

## 文件和旧接口

`data.json`为24篇原创学习笔记/算式说明，`plan.json`在首次训练前固定所有材料条件、seed、预算和调度；不使用Lab34污染候选。`stability.py`是本Lab完整训练/保存入口，`check_examples.py`做22组行为与数值检查，`verify_saved.py`独立重计原文评分并验证保存状态。

两条旧模型接口只读加载，运行前核SHA，不复制修改：

- `labs/28-transformer-block/decoder.py`：`446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1`，Lab30也使用的CPU float64 TinyDecoder。
- `labs/32-training-upgrade/training_upgrade.py`：`58e22a4a699bdf60017322d576499c679c8c408d8b7a82b003744e334d52d43e`，CPU float32 PortableDecoder；本次不运行其CUDA分支。

统一适配为 `model(ids, positions)`，输入/位置都是CPU long `[batch,time]`，输出为`[batch,time,147]` logits。每个锚点的真实位置从0递增；不实现长位置延伸。前者内部自动建立位置，后者接受显式位置。每条实现内部有自己的初始化与共同checkpoint，不承诺跨dtype位级相同。

## 环境与命令

正式运行：Python3.12.10、Torch2.8.0+cpu、CPU单线程，分别float64和float32。NumPy没有参与本Lab计算；共享环境没有修改。依赖锁为Linux/Windows的官方CPU wheel，macOS没有这个`+cpu` wheel，不应照抄此锁；需核对[PyTorch2.8安装说明](https://pytorch.org/get-started/previous-versions/#v280)并单列复验环境。

需要独立环境时，在仓库根目录执行：

```text
python -m venv .venv-lab39
```

Windows PowerShell：

```text
.venv-lab39\Scripts\python.exe -m pip install -r labs/39-pretraining-stability/requirements.txt
```

Linux：

```text
.venv-lab39/bin/python -m pip install -r labs/39-pretraining-stability/requirements.txt
```

以下`python`表示选定环境的Python。已有匹配环境可直接使用，不需要重复安装。

```text
python -X utf8 labs/39-pretraining-stability/check_examples.py
python -X utf8 labs/39-pretraining-stability/verify_saved.py
python -X utf8 labs/39-pretraining-stability/stability.py
```

最后一条完整运行固定计划，默认不写文件。需要保存另一次运行时指定新目录：

```text
python -X utf8 labs/39-pretraining-stability/stability.py --output my-lab39-run
python -X utf8 labs/39-pretraining-stability/verify_saved.py --run my-lab39-run
```

输入和固定旧源码相对脚本定位；从其他工作目录运行可给脚本绝对路径。`--output`相对当前目录。目录已存在就拒绝覆盖，不删除旧结果、不续写同名CSV。程序在创建目录后若失败，可能留下部分文件，应保留排错记录并换新目录重新运行。

附带正式输出：`outputs/cpu-two-backends-20260920/`。`verify_saved.py`默认核对它；`--quick`仅跳过耗时的23→60恢复与最后一步AdamW复算，其余原文计数/评分/CSV仍检查。完整交付验证使用未加`--quick`的命令。

## 原始数据、词表与目标

每域8篇train、4篇development，24个文档ID不交叉，无test集。词表固定两域train的字符并集，有143种正文字符加PAD/UNK/BOS/EOS，共147个ID；新域字符在初始阶段前已进入词表，但其正文不用于base更新。开发集不参与词表构建。

| 组 | 文档 | 有效目标 | UNK目标 |
| --- | ---: | ---: | ---: |
| old_train | 8 | 242 | 0 |
| new_train | 8 | 200 | 0 |
| old_development | 4 | 100 | 1 |
| new_development | 4 | 100 | 0 |

旧开发的未知字为old-d02中的“使”（正文0起偏移23）。每篇加BOS/EOS，每个正文字符与EOS都单独作为目标，BOS本身不当目标。每个样本给目标之前最多32字符token，并把当前位置从0重编号；不是KV外推，也不是Lab30一次对整段全部位置同时监督的协议。

batch中只有每行真实前文最后一个位置有标签，其余为-100。32个锚点恰好32个有效目标，与补齐槽位数无关。评分另外保留排除UNK目标后的known NLL；此时输入仍可能含UNK，不声称完全无未知影响。

## 预先固定的运行

模型：窗口32、宽度16、heads2、FFN64、layers1，未绑定embedding/输出头，共8528参数，无dropout/BN。AdamW：betas(.9,.95)、eps1e-8、weight_decay.01、foreach=False；clip norm1。每步32目标，microbatch7，因此拆成7+7+7+7+4；各块loss_sum都除以32再反传，最后统一裁剪/更新。

全部seed预先固定：模型20260920，old/new采样流3901/3902。领域内按独立随机排列遍历锚点，末尾跨epoch补足32；这是目标锚点采样，不是逐篇均匀采样。每步生成两域各32候选，按方案选择；未选中不算训练量。

| 阶段 | 步数 | 每步目标 | warmup | 保持至 | 峰值 | 末端比例 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| stability/reference | 40 | 32旧 | 5 | 20 | .003 | .1 |
| stability/stress | 40 | 32旧 | 5 | 20 | .3 | .1 |
| base | 80 | 32旧 | 10 | 40 | .003 | .1 |
| continuation/new_only | 60 | 32新 | 5 | 30 | .003 | .1 |
| continuation/replay | 60 | 16新+16旧 | 5 | 30 | .003 | .1 |

学习率在相应更新开始前由1起步数计算；成功更新后才推进step。每后端280个正式更新，两后端CSV共560行；正式程序还额外执行四次37步续训核对，这些是同一轨迹的复算，不是新增训练成果或报告预算。没有最佳点选择，固定末步作比较。新阶段沿用base模型和Adam状态，但明确重启其LR阶段与领域采样流。

这是两种继续训练方案整体比较：new_only的新目标1920，replay新960+旧960。总量相同但新域曝光减半，不能把效果差异全部归因于某个独立“防遗忘机制”。

## 真实输出与范围

float64旧/新开发平均NLL：

| 状态 | 旧 | 新 |
| --- | ---: | ---: |
| base80 | 3.9691165113 | 4.9752814273 |
| new_only60 | 4.5114945118 | 2.1270395095 |
| replay60 | 3.6570670700 | 2.4996230051 |

float32对应末步：base约3.9691159058/4.9752816772；new_only约4.5114945984/2.1270371246；replay约3.6570663452/2.4996207428。两后端分别从自己的共同起点分叉，不对精度作能力排名。

高LR .3压力运行全部保持有限数，没有自然NaN。40步旧域开发NLL：float64 reference4.4194567760/stress4.0805223488；float32 reference4.4194564819/stress4.2365235901。较大学习率没有如预设故事必然失败，也没有因此成为普遍推荐。其参数更新更大、生成仍错乱；不改seed/配置制造戏剧性。

例如float64 new_only从“算式记录：”生成“算式记录：5，5=5。先取5，再减5，结果是5。”。全部固定前缀、greedy生成结果保留；这些坏输出不美化、不计为算术正确率。每域仅4开发文档、同样语言模板、一个seed，不支持泛化能力结论。

`training.csv`为每步loss/LR/范数摘要；`report.json`保留每个候选与选中目标的原文定位、micro_counts、评价原始和/目标数/UNK/known均值、生成token和来源SHA。全部生成最多24个新token，不承诺完整回答。

## 检查点与失败处理

每后端保存reference/stress末尾、base、两个分支第23步和第60步，共14个`.pt`。每个包含model、optimizer、阶段/配置/词表/源身份、step、领域流的排列/游标/epoch/RNG、全局Torch/Python RNG、训练模式、history与evaluation。恢复只在已清除梯度的完整更新边界进行。模型构造与状态加载以后才恢复RNG。

正式每个分支都真正写第23步到磁盘、`weights_only=True`读回，再完成37步，完整状态与连续60步相等。仅加载可信的自有文件；weights_only限制内容，不使任意外来文件可信。跨dtype/设备、异步workers/prefetch、分布式恢复不在此保证内。

`update(inject=...)`是测试专用故障入口：`loss_nan`在反传前；`gradient_inf`在step前；`post_parameter_inf`在step后。前置检查通过不等于更新一定有限，所以程序也检查更新后的参数与Adam状态。本tiny程序每步复制完整快照，拒绝时恢复模型/optimizer/LR进度/数据流/RNG/history并清梯度。测试验证三类注入恢复，移除故障重试与干净一步相等。它不是自然发生的训练尖峰，也不保证任意硬件故障都能回滚。

8528参数复制成本小；真实大模型应设计检查点和数据提交位置，不能照搬每步完整快照。参数+梯度+两个同精度Adam moment的纯张量字节下界为`8528 × 每元素字节 × 4`：float32约133.25KiB、float64约266.5KiB，另有激活、状态副本、缓冲、框架和保存日志等开销。这不是进程实测峰值或GPU预算。

## 检查如何独立

22组原检查涵盖划分、train并集词表、BOS/EOS/窗口、有效目标、调度端点、流跨epoch和恢复、3-4-5梯度裁剪，以及每后端三类故障完整回滚/重试、整批与不等microbatch梯度、范数记录、评价无副作用、磁盘恢复与拒覆盖、不兼容状态拒绝、ignored logits梯度。

独立验证器从data.json原文重新构建字符表和评分锚点，使用不同评价batch与直接logsumexp计算十次运行的末步分数；重算所有LR/预算与560行CSV，复验四次磁盘23+37完整状态。最后一步还独立求整批梯度、手写AdamW公式并与保存权重比较。它复用了原模型定义和PyTorch autograd，未声称另框架实现全部反传。

float64手写AdamW最大误差小于3e-15；float32约7.86e-7与1.17e-6，因为整批logsumexp与原microbatch CE的舍入路径不同，经Adam逐坐标缩放后差异放大；此复算使用2e-6绝对容差。同环境相同代码路径的续训仍要求所有状态严格相等。初版复算器3e-7阈值过严，此诊断与调整记录在维护资料；未修改训练配置、源码或正式结果来使它通过。

## 资料

语料与训练适配程序原创，旧模型也是本书已有原创实现。理论与接口核查参考[Smol Training Playbook](https://huggingface.co/spaces/HuggingFaceTB/smol-training-playbook)固定179c71bb4a1c10c8be98768dea04fbc2cfc8e9f9的稳定性与中间训练段、[PyTorch2.8裁剪](https://docs.pytorch.org/docs/2.8/generated/torch.nn.utils.clip_grad_norm_.html)与[AdamW](https://docs.pytorch.org/docs/2.8/generated/torch.optim.AdamW.html)。未将其中大模型GPU经验当成本Lab实测；没有长上下文训练、SFT、LoRA或RL实验。
