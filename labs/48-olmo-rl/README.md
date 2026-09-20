# Lab48：两个概率比，为什么不能合成一次剪裁

本实验用给定的四条人工轨迹计算 OLMoRL 风格代理损失。没有加载语言模型、采样真实回答、运行验证器服务或训练模型；保存的数值是实际 CPU 小张量计算，不是模型能力成绩。

公式依据 [Olmo 3 v2](https://arxiv.org/abs/2512.13961v2) p45 式(1)/(2)、p109 表49。论文的采样旧概率、训练引擎重算旧概率和当前概率是三个对象；本实验分别叫 rollout、old、current。截顶重要性系数不保证无偏，更不是完整序列分布的精确修正。

## 环境与命令

正式执行：Python3.12.10、Torch2.8.0+cpu、CPU float64、单线程。项目共享环境的NumPy2.5.3未被本实验导入或修改。已有环境可直接运行：

```bash
python -X utf8 labs/48-olmo-rl/check_examples.py
python -X utf8 labs/48-olmo-rl/run.py
python -X utf8 labs/48-olmo-rl/verify_saved.py
```

默认只打印JSON，不写文件；验证器只需标准库。独立Windows/Linux x86_64、Python3.12环境可用固定requirements安装CPU wheel：

```bash
python -m venv .venv-lab48
```

PowerShell运行 `.venv-lab48/Scripts/Activate.ps1`，Linux运行 `source .venv-lab48/bin/activate`，然后：

```bash
python -m pip install -r labs/48-olmo-rl/requirements.txt
python -X utf8 labs/48-olmo-rl/run.py --output labs/48-olmo-rl/runs/my-run
python -X utf8 labs/48-olmo-rl/verify_saved.py labs/48-olmo-rl/runs/my-run/report.json
```

这不是macOS通用wheel要求。CPU安装形式沿用此前已核查的[官方2.8历史安装说明](https://pytorch.org/get-started/previous-versions/#v280)。无需GPU或API密钥。输出目录必须不存在；参数相对调用时cwd解析，配置按脚本位置读取，因此也可在别的目录以脚本绝对路径运行。

## 输入与程序

`config.json`固定四响应奖励 `[1,0,0,1]`、长度 `[1,2,3,4]`；rollout概率 `[.1,.5,.8,.2]`，old `[.2,.8,.4,.6]`，current `[.3,.4,.7,.3]`。每条响应内重复同一概率。当前选中token概率由二分类logits `[z,0]` 给出，`z=log(p/(1-p))`。这些概率组成完整的二分类分布，没使用任意“不归一的模型概率”。

数组为 `[4,4]`：第一轴响应，第二轴时间；mask每行前length项为真，合计10个目标。每个位置logit独立可导；报告中的row_gradient_sums是把一行有效位置梯度相加，等价于同时平移该响应全部logit的导数。

优势是组内奖励减均值，得到 `[.5,-.5,-.5,.5]`，不除标准差。重要性上限2、更新比例剪裁区间[.8,1.272]；表49的实际group是8，本实验缩成4，不能把输入称原模型真实轨迹。

- `mechanisms.py`：负代理目标、输入检查、停止梯度、同步固定队列与状态恢复。
- `oracle.py`：标准库按优势正负选择分支，独立计算标量和闭式导数。
- `run.py`：三种比值算法、分母比较、微批量与队列，默认无写入。
- `check_examples.py`：22组实际检查。
- `verify_saved.py`：标准库重算保存结果、梯度、队列与文件身份。
- `runs/2026-09-20-cpu-v1/`：实际report、队列中途状态、输出SHA。

旧概率、rollout概率、奖励和优势在求导时固定。输入需CPU float64、匹配shape；mask必须bool；所有占位值也要有限且概率在开区间(0,1)。全mask、非法概率、非有限输入或非有限的逐token代理目标报错。当前logit可取±1000，sigmoid及损失仍可有限；程序没有为任意极端旧概率提供通用安全除法保证，也不能只凭有限目标就保证全部中间比值与梯度有限。

## 已保存的实际结果

|比较|负代理损失|
|---|---:|
|两个比各司其职|−0.06795|
|错误合成current/rollout再clip|−0.10675|
|旧引擎比不截顶|−0.16795|
|每个响应先平均、再等权平均|−0.173625|
|microbatch按1/10和9/10加权|−0.06795|
|两个microbatch均值直接平均|−0.6030833333333334|
|加入两个零优势组、仍按30目标平均|−0.02265|

正确损失对四行共同logit的梯度为 `[0,0,0.039375,-0.14]`。这是固定代理的方向和尺度，不是“损失更负的算法训练更好”。无截顶方案是另一个目标，不能按此标量排名。

首次差分检查真实发现：错误合比中的第二行恰好有 `.4/.5=.8`，在不可导拐点；中心差分得到两侧平均，不能强行要求等于自动求导采用的边界约定。保留原输入，改为分别核验左右斜率；其他非边界位置用中心差分，步长1e−6、容差2e−10。没有为了通过检查移动原输入。

## 队列与保存恢复

8组候选的顺序在config逐项固定，4组有信号、2组全错、2组全对。每次凑齐2个有信号组才输出一批，最终为 `[mixed-1,mixed-2]` 和 `[mixed-3,mixed-4]`。消耗前两候选时保存，游标2、pending索引[1]；JSON实际落盘后加载，后续事件与连续消费一致。

状态同时检查候选队列及目标组数的hash、游标和pending内容。这个小例子通过回放前缀核验pending是否匹配；不同身份、bool冒充整数、错游标或丢pending报错。队列耗尽仍不足一批时保留pending并标记skip_incomplete，不暗中更新较小一批。全无信号则没有训练批次。

此队列没有随机采样、并发actor、异步预取、权重版本、优化器或真实模型。它证明固定队列恢复所需的信息，不证明真实OLMo异步训练的吞吐或完整续训。原报告的active sampling还会改变请求调度，完整系统需要另做实现研究。

## 检查范围与来源

22检查包括手算、独立分支导数、中心差分与拐点单侧导数、正负优势剪裁、mask零梯度、旧状态停止梯度、不同reduction、零优势分母、极值、非法输入、队列恢复/耗尽/身份、实际保存读取、拒覆盖和异cwdCLI。源码/配置的SHA属于report；改变这些文件应创建新正式运行，不覆盖旧结果。

采用的是报告所印公式的原创小实现，没有复制上游程序、实际训练数据、权重或图表。报告阅读包与本批采用源码范围分开见维护区 `olmo3-report-*`、`olmo3-delivery-*`。核心实验不依赖未读的open-instruct实现，不把论文没给出的奖励缩放、跨prompt分母或异步版本处理补成官方事实。
