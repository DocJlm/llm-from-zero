# Lab49：MoE 派发与多 token 监督

对应 907/908 两章。这里运行的是固定输入上的真实前向、损失、导数和错误对照；没有训练语言模型、加载权重、访问网络API或测量GPU性能。公式算出的参数/张量字节数不是进程峰值内存。

## 环境和运行

正式运行环境：Python 3.12.10、PyTorch 2.8.0+cpu，CPU float64、1线程。项目既有 NumPy 2.5.3 不被本实验导入，也不修改共享依赖。

在项目环境中，从根目录运行：

```bash
python -X utf8 labs/49-moe-mtp/check_examples.py
python -X utf8 labs/49-moe-mtp/run.py
python -X utf8 labs/49-moe-mtp/verify_saved.py
```

- 检查程序包含34组有明确条件与错误对照的检查；v2新增alpha=.03和0的分组辅助项配置检查。
- `run.py` 默认向标准输出打印完整JSON，不写文件。所有输入按脚本所在目录定位，可从其他cwd使用脚本绝对路径运行。
- `verify_saved.py` 默认读取已保存的 `runs/cpu-fixed-v2/report.json`。它只导入标准库和本目录的原创 `scalar_oracle.py`，不依赖Torch，以逐文档/逐专家标量计算核对前向，并对保存的每个参数坐标独立做中心差分；整组与分组辅助值均按配置alpha核对。

保存自己的新结果：

```bash
python -X utf8 labs/49-moe-mtp/run.py --output labs/49-moe-mtp/runs/my-run
python -X utf8 labs/49-moe-mtp/verify_saved.py labs/49-moe-mtp/runs/my-run/report.json
```

输出路径相对当前工作目录。已有目录拒覆盖，包括空目录；程序不自动换seed、不替换旧结果。验证器检查源码/config/requirements的SHA，修改这些文件后应另存新命名run，不能让旧数值冒充新程序结果。所有源码都可公开阅读，没有复制上游实现。

### v2与保留的v1

v2修复了分组辅助损失没有传入配置alpha的问题。原配置alpha=.01与函数默认值相同，所以v1的数值仍正确；改成其他alpha时，旧程序的整组值会变化，分组值却仍使用.01。现在两处都显式使用同一个alpha，标准库验证器也独立核对两项。

旧报告`runs/cpu-fixed-v1/report.json`保留原字节。其10个源码/config/README/requirements文件逐字节归档在`research/reading/moe-mtp-repair-before/labs/49-moe-mtp/`，身份清单在归档根目录的`manifest.json`。从项目根目录复核旧版本时，运行归档的验证器，它会导入归档的原标量oracle并核查原来源：

```bash
python -X utf8 research/reading/moe-mtp-repair-before/labs/49-moe-mtp/verify_saved.py labs/49-moe-mtp/runs/cpu-fixed-v1/report.json
```

不要用改后的源码身份验证v1并忽略SHA错误；当前默认验证v2，归档命令验证v1。

如需在独立的 Windows/Linux x86_64、Python3.12 环境安装此固定CPU组合：

```bash
python -m venv .venv-lab49
```

PowerShell 激活 `.venv-lab49/Scripts/Activate.ps1`；Linux shell 使用 `source .venv-lab49/bin/activate`，然后：

```bash
python -m pip install -r labs/49-moe-mtp/requirements.txt
```

requirements采用既有课程核查过的[PyTorch2.8 CPU历史安装形式](https://pytorch.org/get-started/previous-versions/#v280)，不是macOS或所有硬件通用的wheel声明。此批没有实际新建环境安装依赖。

## 固定输入先于运行

`config.json` 在机制运行前保存，SHA256 为 `2316334b794cb4d85c1ff79e943544d9f57b094c8da18db56db5fec6dc9b78cc`。seed=4901；没有按输出挑seed。预先计划与后续实际范围分别保存在研究记录中。

|部分|输入和参数条件|目的|
|---|---|---|
|MoE|6行、d4、4专家、中间宽3；router单位阵和专家手工小矩阵|核对Top1/Top2门权、真实派发、容量与梯度|
|并列MTP|B2、T8、d4、2个attention头、FFN宽6、3个预测head、V8|同前缀多个未来目标；一次/逐head反传|
|顺序MTP|同一token布局、2个教师输入辅助深度|核对偏移输入、逐深度有效域与未来依赖边界|
|人工概率表|AA=.21、AB=.39、BA=.39、BB=.01|解释并列边缘argmax不等于逐步greedy|

输入布局是三个原创最短片段“学会”“写”“查”，用于看清索引，不能拿它们证明中文学习助手能力。词表 `PAD/BOS/EOS/学/会/写/查/UNK` 只有8项；其中UNK未出现在固定例子里。EOS可以作目标，PAD与跨文档目标不计分。

`config.json`既记录实验契约，也包含程序读取的输入值，不是通用训练器配置。dtype/device/threads记录固定CPU float64单线程约定；seed用于MTP随机初值，MoE采用手工矩阵。`capacity: 2`记录命名为`top1_capacity2`的固定对照，主报告并不会把它当成任意容量开关；直接试其他容量可调用`moe.forward(..., capacity=...)`。两个分组固定为前三行/后三行，资源表和保存验证器的112/544/504参数、7/4/1目标数也对应这套夹具。改形状或分组需同步改对照设计与验证期望；alpha则在v2明确同时控制整组和分组辅助项。

## 程序如何分工

- `common.py`：固定CPU/dtype、读取配置、梯度整理与源码SHA。
- `moe.py`：实际按专家gather/scatter、全专家诊断路径、Top1容量及辅助项。
- `mtp.py`：原创小因果块、文档mask、并列结构、顺序教师输入、标签与每偏移分母、顺序反传。
- `scalar_oracle.py`：标准库独立标量attention/FFN/专家路由，按文档缩短序列处理顺序深度，不调用Torch实现；中心差分工具。
- `run.py`：运行并保存原始参数、logits、loss sums/counts、全参数梯度、多路径差异、完整输入Jacobian禁路径的检查摘要。
- `check_examples.py`：34组行为检查，包括异cwd、默认不写文件、拒覆盖与两组alpha配置回归。
- `verify_saved.py`：核SHA、全部保存前向及全部参数坐标的独立差分。

## MoE 的定义和实际结果

原始门权取对全部4专家softmax后的概率，只有明确的 `top2_renormalized` 对选中门权再归一化。选中编号按分数降序、同分时专家编号升序。Top1容量2按输入顺序分配从0起的slot；溢出token保留残差，不删标签。辅助项仅对Top1按容量前统计，不将Top2定义默认为Switch原式。

主平方目标 `sum(Y**2)/(S*d)` 的分母24，是观察梯度的代理目标，不用于模型优劣排名。正式输出：

|配置|平方目标|行0输出第一个分量|
|---|---:|---:|
|Top1原门权|2.4477334321804247|3.105946464219354|
|Top2原门权|2.548286038291506|3.1632996431915292|
|Top2重归一化|2.5855362155730184|3.17309511767346|
|Top1容量2|2.43697954421036|3.105946464219354|

容量后负载 `[2,2,1,0]`，溢出行2。不能用这个代理目标较低，就说丢弃更有利于训练。Top1原门权的router最大梯度约.127159；改成唯一权重1后约1.6e-18。全batch辅助项.01417643，而两个路由group分别算再平均为.02347010。

总112个权重（float64仅权重896B）；单tokenTop1/Top2路径为40/64，但整个batch专家并集为3。此处没有优化器，也没有把梯度或运行时开销计进权重字节数。

## MTP 的有效域与损失

三份文档的偏移1/2/3有效目标数为 `[7,4,1]`。`K=3`包含主目标，辅助深度D=2。教学目标固定为

```text
S1/7 + 0.2/2 * (S2/4 + S3/1)
```

这是显式教学约定，不声称等于未读的2024官方训练reduction。空辅助偏移贡献0，保持固定D；无任何主目标则报错。微批量按完整批次每偏移分母累计，各自局部求mean再平均会改变目标。

并列结构用共同前缀，head是完整原创小因果块而非仅输出线性层。顺序结构深度k额外接入真实位置t+k的embedding，预测t+k+1。每深度query/key都采用自己的有效输入域；目标还要多存在一格。对无效query使用有限占位attention行后归零，有效query从不读取它们。文档编号不连续的输入拒绝；文档内positions从0开始。

两条结构输入embedding与输出矩阵不绑权，但各head共享自己的输出矩阵。TinyBlock为无bias、无dropout、pre-RMSNorm、2头attention、GELU双矩阵FFN；不是复制论文模型超参。并列544参数、顺序504参数，不进行同参数质量比较。

|结构|各偏移loss sum|教学目标|
|---|---|---:|
|并列|14.5749888872、8.3449764211、2.0525364309|2.4960193232085914|
|顺序|14.7018980503、8.1923963028、2.0884804794|2.5139291055508255|

完整logits张量有384个float64元素3072B，单head有128个1024B；这只算logits，不代表总内存峰值或真实GPU加速。

## 已完成检查及限制

旧v1结果 `runs/cpu-fixed-v1/report.json` SHA256：`3251bfa9d77c6479254e8dba26c10ac7c2ce09cca163f01fa8f259377518101d`。当前结果保存于`runs/cpu-fixed-v2/report.json`，来源身份包含本次修补。

- v1的32组行为检查已通过；全输入/参数派发与dense诊断梯度相符，空专家、容量、PAD、同分和无效输入覆盖。v2保留这些检查并新增2组alpha配置回归，修补运行范围单独记录。
- 完整输出词表通道对逐位置连续输入的Jacobian：并列检查22464个、顺序22848个禁止导数项，最大绝对值都为0。此处对输入位置求导，不能把共享词表参数梯度当作信息泄漏指标。
- packed与逐文档、一次总反传与逐head贡献相加、正确微批量、lambda0与主目标等价均核对。顺序反传还检查共享unembedding；故意清空其梯度产生约.098913差异。
- 标准库验证器对MoE四配置共544个输入/参数坐标、并列544与顺序504个参数坐标逐一中心差分。最大误差分别约3.13e-11、4.64e-11、3.93e-11。MoE差分还检查没有跨TopK/ReLU区域。
- 保存的Jacobian检查摘要由Torch真实计算；标准库验证器独立复算前向与参数梯度，但不会假称它也重算了完整输入Jacobian。`check_examples.py`重新执行该Jacobian检查。

源码/参数固定下异cwd输出整份JSON一致；新目录可保存，已存在目录拒绝且原文件SHA不变。正式环境没有GPU执行，不给CUDA/多卡位级一致性或吞吐保证。

低资源运行已是微型CPU机制检查。若只需查看公式，可先运行只用标准库的`verify_saved.py`；它需要已保存report。不要为追求更快随意减V或T：固定token ID、文档末尾和偏移检查会随之失效。改形状应同时设计新的合法输入并保存新配置/新输出。

## 来源与未知项

机制依据 [Switch v3](https://arxiv.org/abs/2101.03961v3)、[MTP v1](https://arxiv.org/abs/2404.19737v1)，以及已读DeepSeek-V3/MiMo研究。固定论文及实际图文阅读范围见 `research/reading/moe-mtp-research-handoff.md`。必要Switch源码只读固定提交指定片段；官方MTP训练/推测代码受限而未读，本程序全部原创，不借此声称复现该仓库。

不包含语言模型训练结果、推测采样分布保证、真实cache接受/回退、多卡通信实现或性能测量。人工AA/AB分布只说明为什么需要验证，不能当真实模型行为统计。
