# 910 / Lab51 作者交接与实际运行记录

日期：2026-09-20。作者子任务 `/root/olmo_lab_review/llama2_appendix`。只写授权的新Lab51、selective-state-drafts与lab验证脚本；未改docs、Lab50、原88页研究记录/manifest或上游快照，未commit/push。

## 已完成

- 完整910章稿 `selective-state-spaces.md`：从两维递推到固定卷积、输入相关系数、精确ZOH与代码输入项区别、Mamba1 shape、scan结合律、SSD对偶/分块、边界与恢复、参数梯度、资源和证据限制；六题完整解答。
- 实现前由root逐篇确认 `lab51-contract.md` 和fixture。数学数组未按运行结果调整，只有fixture状态字段由proposal改approved。
- Lab51独立recurrent/dense/chunked三路；标准库oracle不import PyTorch/mechanisms。非零初态、padding、doc reset、精确a=0、[3,3,1]尾块、首尾/内部空块、T=0、all-padding合同均有行为检查。
- X84、a28、B56、C56、H0 24、write_gain4，共252坐标：三路完整梯度对照，以及标准库逐坐标中心差分。FD步长固定1e-6，未换seed寻找更好结果。
- 内存恢复保留计算图；JSON只保存数值，前缀输入梯度为0且后缀梯度非零，require_graph请求拒绝。真实参数/输入变更在内存继续、保存时重新贴身份、磁盘加载三个环节被拒绝。
- 独立附加shape为b1/T5/H1/P2/N3，局部generator seed5101，实际数组保存在report，不更改正式fixture。

## 实际命令与结果

使用已有 `.venv/Scripts/python.exe -B -X utf8`，没有安装新依赖或运行上游模块。

1. `labs/51-selective-state/check_examples.py`：最终154项通过。每项名、阈值、实际误差或拒绝原因均在正式report。
2. `labs/51-selective-state/run.py --output-dir labs/51-selective-state/runs/cpu-fixed-v1`：成功写入四文件，目录此前不存在。
3. `labs/51-selective-state/verify_saved.py labs/51-selective-state/runs/cpu-fixed-v1`：独立标准库重算输入/参数/源码身份、checkpoint对应的实际前缀、三路输出/末态/目标和全部数值差分，验证通过。
4. 从项目外的Desktop工作目录以绝对脚本路径运行默认命令：154通过，输出目录为null；默认不保存结果。
5. 再次请求同一个正式目录：按约定拒绝覆盖，CLI非零退出；不是新的失败实验。
6. `research/selective-state-lab-validate-chapter.py`：实际执行章稿的2个标准库Python块，复算全部6题以及分块手算；内部调用KaTeX静态脚本，27个块公式、230个行内公式、6个details解答均通过。结果保存在 `chapter-validation.json`。

正式运行保存：

|对象|位置/实际结果|
|---|---|
|原输入快照|`labs/51-selective-state/runs/cpu-fixed-v1/fixture.json`|
|完整结果|同目录 `report.json`|
|cursor4数值状态|同目录 `checkpoint.json`，明确autograd_graph_preserved=false|
|产物SHA|同目录 `sha256.json`|
|三路输出/末状态对标量最大绝对误差|8.881784197001252e-16|
|完整梯度对独立中心差分最大误差|1.2833684809310242e-10，来自a坐标|
|声明FD容差|2e-8；结果记录原始误差，没有取整为零|

## 开发中实际出现的一次检查失败

首次完整检查把“内存分块恢复后的共享参数梯度”要求为逐bit相等。write_gain最大差异为 **5.551115123125783e-17**，其他五组梯度差异均0；前向输出也相同。分块计算图改变共享参数反向加法的累加次序，严格bitwise条件过严。

处理：只将该组“同算法内存分块梯度”的容差改为1e-12，并保留实际误差；没有改变fixture、参数、seed、模型输出或训练预算。前向数值恢复仍以0容差检查。重新运行全部检查后通过，后续正式结果154项均通过。这不是掩盖一个模型质量失败，也不是改公式来贴预期答案。

设计审阅时还补了Cache对实际参数与完整输入的绑定，防止保存时给旧state重新写一个新身份；这些补充都在首次正式产物冻结前完成。未把“没有执行报错”冒称已执行失败。

## 数据和梯度合同中的限制

1. 数学核心无局部Conv1d、门、norm或完整Mamba投影，数值cache不含这些状态。整个模型的恢复与精度没有被这份Lab验证。
2. a已经离散，支持0到1；主梯度fixture严格位于内部。a=0做三路前向/末态和当前写入检查，没有用越界中心差分冒充边界梯度证明。
3. 不做log-domain衰减比值，避免0引发-inf差；显式枚举连乘会重复工作。Lab能说明数学与边界，不充当论文高性能内核或其所有复杂度常数的实现。
4. 固定参数模型的缓存绑定完整fixture；这是本实验的可追溯恢复合同，不是通用流式服务可以随意追加未知后续输入的缓存接口。
5. JSON摘要是完整性/身份核对，不是对抗篡改的密码学身份认证；独立verify另按固定fixture重算状态。没有声称序列化保存计算图或优化器。
6. PyTorch2.8.0 CPU/float64软件条件来自实际运行；不报告用户电脑配置，不做测速、吞吐、GPU显存或语言质量推论。

## 原文范围与写作复核

原88页研究包完整保留：Mamba v2的36页、Mamba-2 v1的52页与全部图表；代码7份全读/2份部分的身份/边界仍以原manifest为准。写稿时对Mamba物理p34/35与p24–29的相关标题/原文做了局部回查，修正音频出处为附录E.4.1，未借此改称阅读全文更多上游资料。

没有将MQAR附录矛盾总量写进资源预算；没有给缺少完整batch/dtype条件的速度图补造配方。精确ZOH与ΔBx差异、SSD不等价任意softmax、简明Listing跨块平方项、reset放在新文档第一步、半可分不等于整体低秩均进入正文。

主线先修909只引用其外积记忆/读出关系，没有复制Lab50输入或实现。909最终标题/导航由root集成时对齐。本轮未做浏览器/移动端/站点验收，也未将稿件复制到docs。作者检查不等于独立审校，root可按冻结清单继续审阅和集成。
