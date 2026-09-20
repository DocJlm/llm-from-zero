# Lab31：KDA的定长记忆、误差修正与分块计算

原创CPU小矩阵实验。输入明确给定，没有模型权重、真实语料、token生成或GPU内核。通过手算、独立标量循环和干预检查，把Kimi Linear报告的递推公式与UT块计算连接起来。

## 运行

在仓库根目录，使用Python与兼容PyTorch环境。参考Python3.12.10、PyTorch2.8.0+cpu。计算统一float64、CPU单线程。

```text
python -m pip install -r labs/31-kimi-linear/requirements.txt
python labs/31-kimi-linear/run_lab.py
python labs/31-kimi-linear/check_examples.py
```

依赖已满足时无需第一条命令。默认只打印；保存结果需选择一个尚不存在的目录：

```text
python labs/31-kimi-linear/run_lab.py --chunk-size 4 --out labs/31-kimi-linear/runs/first
```

已有输出目录会报错。`validation/default/report.json`是实际参考运行，保存全输入/输出、环境和代码SHA。模型来源在`sources.json`，研究逐页范围保存在`research/reading/kimi-linear-primary.md`的既有冻结包中。本实验没有重新宣称阅读整个FLA库。

## 接口与计算

`kda_memory.py`是一头KDA的教学实现：Q/K/alpha `[T,dk]`，V `[T,dv]`，beta `[T]`，state `[dk,dv]`。输入为有限的CPU float64张量。alpha与beta取[0,1]；键不自动规范化，示例自行L2规范化。查询的任何尺度已经包含在q中。

逐步版本先逐行衰减状态，再用当前键预测值，把差额乘beta写回，最后查询新状态。分块版本构造累计遗忘Gamma和严格下三角系统，调用`solve_triangular`；支持末尾短块。它没有调用原FLA函数，亦不复现其bf16/Triton性能。

显式Gamma比值仅适用于短且数值温和的例子。逐步版允许零遗忘系数，UT版要求正系数；累计乘积下溢为0或倒数溢出时明确报错。两个函数都不修改输入。空序列返回空输出和未改动的初态。

`reconstruction_step`对衰减后的状态实际求梯度并更新一次；投影权重并不存在于此实验。资源函数是假想四层网络的条件算术，未读取发布模型配置。

## 参考结果

| 场景 | 实际结果 |
|---|---|
| 单位键、beta1写入[5,0] | 第一行变[5,0]，再次写入不变 |
| 简单累加两次同一值 | 第一行由[2,1]变[12,1] |
| 第三个冲突键写成10 | 旧关联1/2变为6.571068/7.571068 |
| fast-state SGD重构损失 | 7.881129150→1.260980664，比例.16 |
| 调换非标量遗忘与纠错次序 | 新状态最大差.36 |
| 六位置、dk2/dv3、chunk4的UT/递推输出 | 最大差4.440892098500626e-16 |
| 分两段传末态续算 | 输出与末态最大差均0 |
| 改未来value | 过去最大差4.44e-16；后段最大变化6.00275672 |
| 4096token假想缓存 | 四层MLA16MiB，3KDA+1MLA7MiB |
| 1,048,576token假想缓存 | 四层MLA4GiB，混合1GiB+3MiB |
| 128token假想缓存 | 四层MLA0.5MiB，混合3.125MiB |

缓存条件：3层KDA×16头×128×128×4字节；1层MLA每token512元素×2字节；batch1。未计卷积缓存、权重、临时buffer与分配器开销。6:1之类的吞吐数字不属于此实验。

## 24项检查覆盖

独立Python标量循环；不同UT块长与短尾块；可手算的变beta/当前写入；关联替换与冲突；单位键损失收缩；状态梯度有限差分；非单位键反例；状态SGD与递推对应；非交换遗忘；beta0；标量alpha退化；续算；未来全输入干预与非空效应；写入顺序；不修改输入；空序列；零alpha范围；累计下溢；形状/类型/NaN/取值错误；非法块长；资源单位、batch和序列长度；核心FLOPs代数交点。

24指unittest方法数量，部分方法检查多个输入或块长，不将子条件数冒充独立实验数量。检查耗时不作模型性能指标。

## 来源

Kimi Linear技术报告固定提交`8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3`；公式主要对应第4—5页与附录C。FLA固定`f0de028bf3a4a6bb7c39f9c9585c4f03a7b72641`的四份必要代码此前已读，实验独立编写，只借其输入/尺度约定进行核对。原报告在区间端点和一张机制表的矩阵顺序上有不一致，本实验从核心式1推导，使用写入后区间`Gamma_r/Gamma_i`；未修改上游文件，也未据此声称生产kernel有错。
