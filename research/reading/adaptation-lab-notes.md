# 1004 / 1005 与 Lab53：作者制作与验证记录

2026-09-20，`/root/read_foundations`。原LoRA/QLoRA研究包不变；正式docs、共享配置、旧Lab均未改。正文属于作者完成草稿，等待root独立审读和网页验收，不计为整书已发布内容。

## 顺序与身份

1. 先创建 `adaptation-design-fixture.json` 与详细设计，再运行只含有理数/整数的设计核算。这个阶段未实施梯度/量化实验。
2. root全文审定设计后，`adaptation-design-freeze.json` 锁5份设计文件以及131份既有来源SHA，全部验证后才建立Lab53。
3. 主网络参数、alpha/r、标签、loss分母、Dropout seed5301、量化两组fixture、一步SGD预算按预登记执行，没有按结果挑seed、改数据或增加训练步数。
4. 首次实验结果保存在 `adaptation-lab-first-run.json`，原文件内容未改。这是开发记录；其源码SHA对应当时版本，尚未补目标选择/格式拒绝检查，不能用当前校验器声称它是最终交付版。所有计算结果未美化。
5. 正式源冻结前补齐目标名/形状核对和量化状态拒绝检查，然后新建 `labs/53-low-rank-adaptation/outputs/cpu-formal/report.json`；没有覆盖首次结果。后续复验与正式完整JSON一致。

## 真实技术结果

- 三个浮点分支（零B、非零B、固定Dropout）各81个连续坐标；NF4与NF4+DQ分支各46，共335。PyTorch autograd、独立列表解析反传、标准库列表前向中央差分三方核对。中央差分步长1e−6，最大差1.7398510410160384e−10；标量解析最大差5.551115123125783e−17。
- 最小ReLU前激活绝对值约0.0406674，全部分支避开零点。计算图中的底座数学导数只在诊断副本核查；真正LoRA更新base35数冻结、grad=None。
- 初始两层A梯度为零，B均有非零项；实际一步只改变B1/B2。双零A/B梯度全零。没有把“可训练22”说成22个数均变化。
- 五目标loss分母一致。正确3+2微批累计与整批最大梯度差2.78e−17；错误平均两批均值的最大梯度差0.0381313。padding行梯度0；改变padding不影响其他独立MLP行。这不代表因果序列的隔离证明。
- eval两层merge的本组logits恰好相同；固定训练Dropout差0.0311101。差分与scalar oracle使用同一实际mask。序列化独立Generator状态能还原下一次随机数组，不冒称完整训练续训。
- 双量化一级编号保持不变；标准库Fraction动态码本和独立列表分组解码核对，真实尺寸数据解码最大差1.11e−16。报告保存两个误差分量、负交叉项与总MSE；未把MSE直接相加，未断言二次量化总误差必增。
- 主网络W1/W2各只有一个scale，因此DQ无额外误差；正文解释这个退化条件，另用16数/16449数展示多分组误差与尾组。
- `D(Q(W_hat+delta))` 相对 `W_hat+delta` 的网络logits最大差0.0336176；`D(Q(W+delta))` 相对原量化底座adapter路径差0.0745066。两种起点明确分开。
- 条件资源账逐张枚举28矩阵；静态核心载荷4,777,392字节，共享码本另1,088字节。不是CPU进程内存或GPU峰值；真实计算float64，情景计算BF16/FP32，不混报。

## 代码和文字检查

`adaptation-lab-validation.json` 保存实际检查输出：19组行为检查；335坐标独立复算；默认stdout完整报告、外部cwd新建报告都与正式JSON相同；默认没有新增cwd输出；已有目录报错且旧报告hash未变。PyTorch导入可能产生解释器缓存，不把这种运行时缓存当实验产物。

正文3个独立Python块在临时目录分别运行，输出与文内数字一致。`adaptation-lab-math.json` 用KaTeX严格解析25条display公式与137条inline公式，共162条，没有语法错误；它不等于手机宽度验收。12个details只做结构计数；答案由作者另逐题核算，不能把容器数说成答案正确性证明。

作者审读重点：LoRA rank约束增量而非底座；第1步s²只限零B/普通SGD起点；全量分支忽略共同记录中的A/B；冻结W不切断dX；mask只作用adapter输入；NF4和动态8bit都不是有符号整数值本身；NF4+DQ权重存储与float计算分开；原精度merge与解码底座merge起点分开；条件字节账不充作峰值测量。

第十编1001–1003尚由root安排，两页未写虚构先修ID或链接。1004暂引用现有Module/autograd/loss章；1005引用同批1004。root统一接链后再做搜索/导航/浏览器验收。

## 来源使用范围

本批直接复用本人已经完成的LoRA v2与QLoRA v1全文/图表阅读，以及固定microsoft/LoRA、artidoro/qlora、PEFT0.4.0、bnb0.40.0所选代码台账；`sources.json`列具体版本与范围。没有再次计入全文阅读数，没有把完整仓库都标为已读。设计期间仅局部复核bnb functional.py 306–353的动态码本规则。

另于2026-09-20通过web工具实际阅读PyTorch官方 [Previous Versions](https://pytorch.org/get-started/previous-versions/) 的v2.8.0安装小节（工具行229–250）。范围仅OSX与Linux/Windows CPU wheel命令，不是整页通读。用于README的安装平台区别；官方Linux/Windows段给CPU索引，OSX给普通2.8.0包。本批未安装任何依赖，也没有把旧QLoRA脚本当现行安装命令。

代码均为原创教学实现：Tensor与scalar/Fraction两条路径独立组织。没有复制上游函数，没有执行/导入上游仓库，没有下载权重、真实语料或调用API；NF4代表值及动态码本方法注明原始来源。Lab自定义JSON不兼容PEFT/bnb checkpoint。

## 未覆盖

不包含真实SFT语言模型训练、GPU/BF16数值复现、分页内存实现/传输测速、生产库target匹配全覆盖、真实权重量化质量、长训练优化器续训、峰值内存测量。本文没有把这些设计成“已通过”；后续真实库实践需独立版本/硬件/任务评测。root整篇技术审校和站点验收仍待进行。
