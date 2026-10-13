# Lab99实际数值运行与作者接收

2026-10-13。冻结输入已62343d33私有push后，才编写`labs/99-image-text-alignment/pipeline.py`和`run.py`。原49文件未更改，冻结SHA仍e931b137ff43ae71599ca3a050a1a345198627ec98d95dec0a52064d85d55f61。

## 完整首轮

实际命令：`.venv-image-input\Scripts\python.exe -X utf8 -B labs/99-image-text-alignment/run.py --output results/development-v1`。工具975695，exit0；65/65符合，实际33complete/32rejected/0error，116项补充全过，驱动记录计算/比对等阶段elapsed1.646834199782461秒。这是原创小数组程序的执行记录，不是模型训练时间或硬件性能测试。

全矩阵与真实分块两路和预存参考比较共15210字段、6639数值字段；另核两路一致。通过范围含范数/单位向量/完整cosine与logit、行列LSE/概率、逐对sigmoid、目标明细/Q/梯度、每块范围/ID/贡献/局部LSE与coverage、拒绝码与历史阶段。全局ID重排C03为非对角正对，尾块仍完整；sigmoid忽略pair不会偷偷改变分母。

分块路径只接收归一化向量和关系/参数，真实两遍重新计算块scores；第一遍online LSE合并，第二遍用全候选分母及全局标签计算。诊断输出还要行列softmax，所以sigmoid路线也经历这些诊断步骤；不能据此推断SigLIP数学loss本身需要全局softmax。它的loss项仍按pair直接相加。

归一化与chain_gradient由两路共享，不能把两路写成两位作者完全独立的实现。独立于NumPy的是先冻结的Decimal参考。保留完整trace的教学程序也没有测量峰值内存节省。

116补充项：每例pair覆盖与两个轴归一化/忽略概率为0，置换/正倍缩放/公共bias/单正目标一致，多正mass与mean确实不同，候选重复改变softmax而不改同pair sigmoid；比对器拒绝错轴、最终loss不变但中间梯度被改、sigmoid错误MN分母、忽略项非零梯度、局部对角和错误多正target。禁用全矩阵score函数后单独分块仍算对；故障注入返回status=error/stage=score，不混成rejected。另有语法错误JSON明确decode拒绝。上述故障记录在supplementary.json，不修改正式fixture。

## 浮点误差与实际证据

最大绝对差2.384185791015625e−7，来自C10/blocked/gradient/image_raw/0/0：实际−1506174677.3664582、参考−1506174677.3664584，相对1.582941093648159e−16。采用冻结的atol1e−10+rtol1e−9，并未按结果放宽。最大占允许误差比例0.00016736612096224235出现在C05的近零bias梯度。C06大倍率loss打印0，属于有限精度下微小数舍入，不声称数学精确0。

输入副本、源码副本、manifest逐条核查4ac360，完整运行120文件（manifest列119、排除自身）。记录显示全部65计算完成在03:55:25.747616 UTC，随后首次语义解析expectations在03:55:25.749776；预先仅按字节核SHA/复制。病例中的expected_*字段被丢弃，不传计算函数。有限AST检查确认pipeline只import json/math/numpy，无open/eval/exec和案例ID/答案路径字面量；这是配合源码审查的有限证据，不是安全沙箱证明。

## CLI与子集

789713用真实子进程检查已有目录、未知ID、越界输出、绝对输出；四次exit2，均未创建新输出，原120文件逐项SHA不变。证据`research/alignment-cli-guards-v1.json`。

d1d890另跑`results/subset-v1 --case C03`：1/1、4补充通过，full_matrix=false；只证明子集分支按范围报告，不能替代完整运行。此目录56文件（manifest列55）。未为了换成reference-v1名称重复跑已通过全矩阵或覆盖原目录。

f57be2复核两套manifest、两套源码副本及原49冻结文件，接收`research/alignment-lab-acceptance-v1.json`。完整report SHA5181e958a4d17c9883edb3f3f5b208b434ee53ca5e792f5acfbc30c92cc37dc5；原始失败注入/拒绝和成功均保留。README是冻结时排除的可变说明，已更新实际状态；合同及参考保持原字节。

## 尚未完成

固定开放编码器checkpoint/processor、文本和视觉pool/mask/tokenizer的采用源码及完整CPU至多GPU协议；1603正文、六解答、交互/构建/浏览器验收；16编独立审阅扩展。当前只是作者数学实验验收，未运行预训练模型、训练、分词器、GPU；唯一Datawhale全文新增0。全书Goal active，网站227+7未变，仍仅私有备份。
