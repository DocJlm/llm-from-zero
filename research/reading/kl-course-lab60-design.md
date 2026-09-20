# Lab60 固定设计：概率变了多少，梯度从哪条路来

状态：待 root 审定，尚未实现或运行。2026-09-20。目录为 `labs/60-policy-divergence/`，当前只允许放本设计说明的 README。主输入另保存在 `research/reading/kl-course-lab60-fixture.json`，批准后原字节复制为实验 fixture，不依结果改输入。

## 1. 要回答的问题和预算

同一批概率能计算 KL 的值，也能被装进不同计算图。实验只检查这两件事是否对应既定目标。沿用已核三事件概率及两步树，增加 old/current/reference 的明确角色、自动求导路径和保存合同，不重复 TRPO/正态矩/CG/回溯等 51 项研究套件。

固定上限：**39 个具名机制/保存行为检查，6 个中心差分坐标，0 SGD、0 critic、0 随机抽样、0 种子搜索、0 模型/权重/API**。CPU float64、Torch 2.8.0、单线程。无需训练预算或 optimizer checkpoint；报告不能被称作训练日志、推理质量或性能实测。

全部输入事前指定，不靠候选性能选择。程序若失败，先保留新建目录里的失败 JSON、实际错误及已执行检查，修实现时另建下一版本目录；不覆盖旧输出，也不换概率、奖励、有限差分步长来追求通过。

## 2. 具体固定输入

### 三事件同一个前缀

事件 ID 顺序为 `A,B,C`，是教学手算词表，不声称等于真实中文分词。

| 身份 | 概率 | 角色 |
|---|---|---|
| old | [.5,.25,.25] | 一次既有采样快照；本实验不真的抽样 |
| current | [.2,.3,.5] | 可训练 logits 的 softmax 分布 |
| reference | [.1,.6,.3] | 参考分布常量 |

current logits 初值直接为上述概率的自然对数，无随机初始化。研究包的 `q=(.2,.3,.5),p=(.1,.6,.3)` 现在在 current-reference 情况下使用；不把该研究的 old-current 梯度数值挪给本表。另用临时 current=old 的明确快照展示“本轮零变化，仍偏离 reference”，不作参数更新。

固定奖励 `[3,1,0]`，β=.2，奖励与β共同缩放因子 a=7。仅比较目标/梯度，不运行 optimizer，因此不会冒充 Adam 的轨迹验证。熵对照使用 current 的排列 [.5,.3,.2] 与均匀分布 [1/3,1/3,1/3]。

支持集例分别为 q=[1,0],p=[.5,.5]（KL 有限但 k3 缺覆盖）；q=[.5,.5],p=[1,0]（KL 无穷）。正常计算路径严格要求概率正且归一化，支持集诊断单独显式处理，不在通用代码里悄悄加 epsilon。JSON 无穷结果用类型与原因字段表达，不写非标准 `Infinity`。

### 两步二叉树

沿用已有研究的固定树，不沿用其计算函数：

- current 选 A 概率 `[root=.4, after_A=.8, after_B=.3]`。
- reference `[.5,.6,.1]`；old `[.7,.9,.2]`。
- 固定两次动作后任务终止，四条轨迹 AA/AB/BA/BB；没有额外 stochastic EOS，也不增加隐藏第三步。
- current 三个参数是三个 Bernoulli logit，其他分布固定。

另一项**仅用于变长聚合**的封闭树保留 root 与 after_A 的同一概率：根选 A 则继续，根选 EOS 就结束；A 后选 A 或 EOS 都按任务两步上限结束。完整事件为 AA、A-EOS、EOS，长度2、2、1。固定报告批次三条各列一次，不冒称新随机样本；右补 PAD 为 `[A,A]`、`[A,EOS]`、`[EOS,PAD]`。这是具备合法完整序列概率的教学树，EOS 若被选择计分，PAD 不计。

## 3. 精确目标和计算图

定义通用抽样符号 q、比较分布 p，ratio=p/q：

`k1=−log(ratio)`；`k2=.5*log(ratio)^2`；`k3=ratio−1−log(ratio)`。

**old||current：** q=old 固定，p=current 可训练。精确按 old 加权 k1/k3，核对 current logit 梯度 `current−old`。不会用脱离条件的“所有 k3 loss 都正确”表述。

**current||reference：** q=current，p=reference。完整目标 `Σ current*k` 中求导要经过 current 权重与 k 两处；固定样本直接梯度用 `Σ stopgrad(current)*k` 精确求其期望。它们前向数值可相同，梯度可不同。

给某个 k 补上 score 项时，供自动求导的代理标量为：

`Σ stopgrad(current)*[k + stopgrad(k)*log_current]`。

这产生 `E_current[∇k+k∇log_current]`，而其前向值不是原 KL。current 权重 detach 是在当前参数点核对“固定样本直接梯度的期望”，不声称把采样分布永久改成不依参数。需要将同一目标完整求导、固定样本导数和代理标量分三列保存。

标准库 oracle 不 import 实验 Torch 目标：对单步 current-reference KL 使用闭式 logit 梯度 `c_i(log(c_i/r_i)−K)`；熵使用 `−c_i(log c_i+H)`；固定 old KL 使用 `c_i−o_i`。直接 k1 梯度期望为0、直接 k3 为 `c−reference`，都核对明确的图。

两步树的标准库从四条轨迹概率及 log 比率求完整序列 KL；另一条链式计算使用根 KL 加 current 根分支概率乘两后继 KL。冻结后继前缀权重只针对权重计算图，局部 current 分布仍可训练。根完整梯度与冻结前缀的差为 `p0(1−p0)(K_A−K_B)`。

进一步按四条轨迹枚举 `Σ_t score_t Σ_{u≥t} log(current_u/reference_u)`，与完整序列 KL 梯度比较；不拿仅当前 token 的 score 反馈冒充完整序列目标。

## 4. 有限检查清单

每个编号计为一项检查，其内部张量坐标或对照项如实列出；差分另记6个坐标，不拿一个表格格子伪增检查数量。

| 编号 | 核验内容 | 对教学/保存的用途 |
|---:|---|---|
| 01 | 三行正概率、归一化、事件顺序与角色对应 | 先明确事件空间 |
| 02 | current=old 快照的 old KL 为0，reference KL 非零 | 区分两类参考 |
| 03 | current/reference 两方向完整 KL 不相等 | 不凭函数名猜方向 |
| 04 | current 排列熵相等，固定 reference KL 改变 | 熵与 KL 不同 |
| 05 | 均匀参考 KL=log3−H，熵 Torch 梯度对闭式 | 熵的明确关系 |
| 06 | k1 的 current 加权均值等于完整 KL | 数值无偏含义 |
| 07 | k3 均值等于完整 KL，逐项非负 | 控制变量与非负性 |
| 08 | k2 均值与 KL 不同 | 局部近似不当恒等式 |
| 09 | 一个 k1 为负而完整 KL 非负 | 不把负样本夹成0 |
| 10 | q 有支持缺口时 E_q ratio=.5、k3 少 .5 | 支持集条件 |
| 11 | p 漏掉 q 正质量时返回显式 infinite 状态 | 不隐式平滑改变问题 |
| 12 | 固定 old 的 k1/k3 期望梯度同为 c−old | 固定采样分布的情况 |
| 13 | current 权重 detach 后直接 k1 梯度为0，前向仍等 KL | 值与梯度不同 |
| 14 | 直接 k3 梯度为 c−reference，且不同于完整梯度 | 非负不保证梯度正确 |
| 15 | k1 补直接项+score 项恢复完整梯度 | 乘法求导对应代码 |
| 16 | k3 同样补两项恢复完整梯度 | 不能只复用 k1 特例 |
| 17 | 单前缀完整 KL 的3个 current logit中心差分 | 3坐标，h=1e−6，绝对误差≤2e−8 |
| 18 | 奖励与β都乘7，目标及梯度整体乘7 | 同目标比例缩放 |
| 19 | 只乘奖励、不动β时不等于整体乘7 | 相对权衡变化 |
| 20 | 完整四轨迹序列 KL 等于 current 前缀链式和 | 序列/局部关系 |
| 21 | 换 old 后继前缀权重会改结果 | 动作修正不替代前缀修正 |
| 22 | 冻结 current 前缀权重时根梯度少规定项 | 全词表精确仍可漏梯度 |
| 23 | 完整序列 KL 三个 logit中心差分 | 另3坐标，总共6 |
| 24 | future log-ratio score 枚举等于完整序列梯度 | 接回 reward-to-go |
| 25 | 两步等长的 token 平均等于序列和/2 | 限定等长特例 |
| 26 | 三条变长固定批：全token mean=(3/5)×回合sum mean，逐回合长度mean另算且不同 | 分母和相对权重 |
| 27 | 修改 PAD 的有限哨兵值不改有效值、梯度或计数5 | 右PAD不是动作 |
| 28 | 全无效 mask 明确拒绝归约 | 不让零分母产生伪0 |
| 29 | 对已存在输出目录拒绝覆盖 | 原记录留存 |
| 30 | 从其他 cwd 生成同样语义报告 | 所有路径从脚本/参数解析 |
| 31 | 从其他 cwd 用完整验证器路径复核保存包通过 | 独立保存入口 |
| 32 | 篡改单个数值结果的副本被拒绝 | 防止只信passed标签 |
| 33 | 改有序事件 ID 的副本被拒绝 | shape相同不代表任务相同 |
| 34 | 改 old/current/reference 角色元数据被拒绝 | 数字相同也不能偷换身份 |
| 35 | 改 reduction 元数据被拒绝 | 固定明确分母 |
| 36 | 改 dtype 元数据被拒绝 | 不能把float64证明移给float32 |
| 37 | 改生成源码身份被拒绝 | 绑定实际实现 |
| 38 | 报告 software 与来源身份记录不一致被拒绝 | 历史运行环境合同 |
| 39 | 不支持的报告 schema 被拒绝 | 不隐式接受另一格式 |

01–28 是数学/协议检查；29–39 是运行/保存行为。所有坏副本写新子目录并保存实际拒绝理由；不修改正式报告。不增加训练算法、标准库镜像逐函数测试或任意数量随机边界。

## 5. 产物与验证器合同

批准后的拟实现文件：`mechanisms.py`（Torch目标和必要聚合）、`oracle.py`（标准库独立公式/四路径）、`checks.py`（前28项）、`run_lab.py`、`verify_saved.py`、`fixture.json`、`requirements.txt`、`sources.json`、README。行为检查驱动可放 `research/kl-course-lab60-behavior.py`，不塞进正常运行。

正式输出目录拟为 `labs/60-policy-divergence/outputs/cpu-formal-v1/`，必须新建，内部至少：

- `report.json`：schema、完整有序输入、角色、所有按事件/按轨迹中间值、梯度、6差分结果、检查状态和比较误差、dtype/reduction/termination约定、software。
- `identity.json`：fixture精确字节SHA、生成与验证所需全部源码SHA（包括 oracle/verify_saved）、requirements/source manifest身份、Python/Torch版本、设备CPU和dtype、图定义标签；报告存相同identity。无时间戳/绝对cwd等无关因素进入语义数值，使 foreign-cwd 可以完整逐字段比较。
- 失败时保存 `failure.json` 和当时已经形成的中间输出，不把失败写成完整 passed report；修后另目录。

`verify_saved.py` 只用标准库，不执行优化或 Torch 自动求导。它校验当前完整源码/fixture身份、报告与identity一致、schema/role/reduction/dtype等合同、必须存在的结果及检查ID，然后通过 oracle 和解析梯度重新计算关键数值；不只比较报告里的自报 SHA。报告中声称的历史 software 只能与绑定身份比对，标准库验证器不冒称自动证明过去真实执行环境或与当前 Torch 二进制等价。

完整命令预定为：

```powershell
python labs/60-policy-divergence/run_lab.py --output-dir labs/60-policy-divergence/outputs/my-run
python labs/60-policy-divergence/verify_saved.py labs/60-policy-divergence/outputs/cpu-formal-v1
```

foreign-cwd 调用将使用仓库绝对路径，参数输出路径也用显式绝对路径；源码来源相对仓库保存。这里只是命令合同，目前没有这些可执行文件。

主检查允许显式绝对容差1e−12用于值、1e−11用于Torch/闭式梯度、2e−8用于6坐标差分；适合这些远离零概率的固定小数，不承诺任意大比率数值稳定。k3 实现可用 `expm1(log_ratio)−log_ratio`，但仍需在允许有限范围内，不隐藏 clipping 或 epsilon。

## 6. 验收和正文连接

成功只表示这些有限公式、计算图和保存协议一致，不表示训练改进。1104 的基础公式与已有研究已核数字可以先写，Lab60 新结果和通过数量必须等实际执行并审读后再填。若未来改变文件，旧来源需原样归档并用显式映射验证，不能改旧 report 重盖 SHA。
