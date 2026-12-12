# Lab122：改进记录求和，同时检查原有表现

给模型一段短记录，让它取出指定两项相加。缺项或指定项出现不同数值时，应返回证据不足；相同数值的重复记录不应重复相加，无关项冲突也不应让它拒绝回答。数据来自本项目原创规则，参考答案可以独立计算。

本版已完成数据与**CPU工程实验阶段**，148次真实更新、恢复与1120次固定生成详见[CPU结果说明](CPU-README-v1.md)。公开模型的训练、保存恢复、开发选模与确认入口已实现，命令和有限检查见[公开研究说明](PUBLIC-RESEARCH-v1.md)。[综合项目报告](PROJECT-REPORT-v1.md)已将真实结果、完整研究设计和结论边界对应；1708正文、两处保存证据互动及读者包已接入网站，实际构建与浏览器验收范围另见research制作记录。研究设计在 `research/reading/capability-project-design-v1.md`，冻结约定在 `contract-v1.json`。

比较固定起点、全量SFT和LoRA。任务有完整正确示范，先不加入奖励训练。这样能把“哪些参数可以改变”作为主要比较，并继续记录相同数据预算下的真实耗时、显存和产物大小；相同样例数不代表相同计算量。

CPU工程检查使用原创小decoder，已在旧任务上训练一次并冻结公共起点；公开模型研究固定Qwen3-0.6B的一个提交。两种基座的数据、词表和预算都有区别，结果不能合并。公开模型权重尚未下载，发布者文件身份不等于本地验证通过。

公开模型的固定tokenizer、标签边界、meta形状和原创LoRA前置检查见[公开模型前置说明](PUBLIC-FOUNDATIONS-v1.md)。全部1680题已编码并独立重建。新入口另用22720参数随机Qwen检查连续3步与新进程1＋2步恢复，两方法共12次真实更新；确认内部流程另复用三个已有状态完成21题、84次生成前向，零新训练。这些机制检查不是预训练Qwen的能力成绩，也不是实际CUDA/NCCL验证。

## 先制作和核查数据

从仓库根目录，在已有Python环境运行，不需要Torch、GPU或网络：

```powershell
python -X utf8 labs/122-capability-project/prepare_v1.py --output labs/122-capability-project/results/my-data
python -X utf8 labs/122-capability-project/audit_data_v1.py --prepared labs/122-capability-project/results/my-data --output labs/122-capability-project/results/my-data-audit.json
python -X utf8 labs/122-capability-project/test_task_v1.py
```

输出目录和审计文件必须不存在。运行后读取 `report.json` 与 `manifest.json`。数据制作、单元检查或独立重建均不是模型推理，不能把其中的正确答案或测试输入写成模型成绩。

120个原始数值组按固定SHA排序分为80/20/20组。同一组的五种求和情形、两个旧任务和两种表达一起划分。CPU子集固定取其中12/4/4组，规则在看任何模型结果前确定。公开研究包括800条新任务训练示范、200条开发和200条确认题；旧任务320/80/80条，其中320条只供CPU基座或可另立协议的回放实验，默认公开模型适配不使用它们。

这里的“旧任务”指适配前后共同测量的单项查找和整数复制。必须先测固定起点；起点没有答对的题，不能在适配后叫作新遗忘。它们不是通用能力评测，更不证明原模型训练时见过或练会了这些具体问题。题目由作者生成和审校，确认集不是对作者隐藏的数据。

## 判分保留什么

回答必须正常结束，且完整字节能严格解码为一个JSON对象。对象仅有`status`、`value`两键。成功答案使用`{"status":"ok","value":整数}`，证据不足使用`{"status":"insufficient","value":null}`。JSON允许空白和键顺序变化；重复键、布尔值冒充整数、非有限数、额外文字、额外键和多个对象均拒绝。

保留七类互斥结果：未正常结束、编码错误、格式错误、错误拒答、无依据作答、数值错误、正确。JSON正确但没在预算内生成停止符仍是未正常结束。训练损失另按答案正文与结束符分开累计，不拿会输出JSON或会停止替代理解正确。

所有无依据题都是资料不足或冲突的判断，**不属于有害请求安全拒答测试**。将来的安全和广泛能力结论需要独立题集及评审，不能由本Lab推断。

## 还未完成的部分

CPU固定基座、LoRA冻结、回答标签、完整恢复与三seed逐题推理已完成有限检查，未观察到验证/确认正确率改善。公开研究入口与资源记录设计已接入，但没有下载或加载公开预训练权重，没有运行研究矩阵的1800次更新或真实GPU通信。完整报告、正文与读者入口已经连通；公开GPU研究按完整实验设计交付，不默认要求付费实跑。新工作使用新版本结果目录，不修改原合同和数据来改善分数。

## 检查解压包的有限入口

做 CPU 模型检查时，参数摘要会用到 NumPy。原第二版 ZIP 保持不变，另在这里补充 64 位 Python 3.13 独立环境的准备命令。

~~~sh
python -m pip install numpy==2.3.5
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python -c "import torch, numpy; print(torch.arange(3).numpy())"
~~~

从解压根目录运行 `python -X utf8 labs/122-capability-project/reader_check_v1.py --output labs/122-capability-project/results/my-reader-check`，在已装好 PyTorch 与 NumPy 的环境加载 base 与 lora-17081，各对前8条旧训练题推理，核原ID、字节、停止与概率；16次实际推理、0次优化。它只核解压后的有限连接，不重跑整套1120生成，也不作新能力结论。包内保留labs/121-small-lm-project/model_v1.py作为固定原创依赖。完整来源身份在MANIFEST.json，ZIP外部SHA另附。
