# Qwen2.5-Math，整数任务和平均值任务

另以 128 个新词元预算独立重跑四条同样的提示，其余推理参数不变。四条短结果的编号均是对应 256 预算输出的精确前缀。只有中文平均数题在 123 个词元内给出完整答案并结束，另三条因长度停止且无最终方框。不能用条件命中率 1/1 替代全题命中率 1/4。

对照作者代码提交 a45202bd：parser.py 的 extract_answer 有选择题分支、方框、英文与中文答语，以及默认的末数字回退；grader.py 数字分支默认考虑百分比缩放，并可用相对容差 1e−4 比较。evaluate.py 将各候选的布尔结果按列平均，acc 取第一列。math_eval.py 的推理分支则决定是否提取程序、调用执行器和拼回结果。仅读以上函数或分支，没有运行作者的整套评测。Lab189 用附完整右括号的最终方框与精确有理数判分，避免把中间算式的 37 或 8 误充最终值。两种评分合同的差异须随成绩保留。[作者结果提取](https://github.com/QwenLM/Qwen2.5-Math/blob/a45202bd16f1ec06f433442dc1152d0074773465/evaluation/parser.py#L499) · [数值判等](https://github.com/QwenLM/Qwen2.5-Math/blob/a45202bd16f1ec06f433442dc1152d0074773465/evaluation/grader.py#L73) · [聚合](https://github.com/QwenLM/Qwen2.5-Math/blob/a45202bd16f1ec06f433442dc1152d0074773465/evaluation/evaluate.py) · [工具循环](https://github.com/QwenLM/Qwen2.5-Math/blob/a45202bd16f1ec06f433442dc1152d0074773465/evaluation/math_eval.py#L295)

固定 Qwen2.5-Math-1.5B 的基座卡与配置、1.5B-Instruct 的模型卡、架构配置、生成配置、完整分词器与聊天模板。本批核了两份卡片的介绍、型号范围与使用说明；Instruct 卡一处以逐步求解并给出最终方框为系统提示，另一处加入结合程序求解的要求。指定调用工具的提示与真正执行程序、把结果交回模型是两个步骤。模型名单还区分基座、指令版本和数学奖励模型。1.5B-Instruct 的 28 层、12 个查询头、2 个 KV 头和 4096 个最大位置取自发布配置。[固定指令模型卡](https://huggingface.co/Qwen/Qwen2.5-Math-1.5B-Instruct/blob/aafeb0fc6f22cbf0eaeed126eff8be45b0360a35/README.md) · [配置](https://huggingface.co/Qwen/Qwen2.5-Math-1.5B-Instruct/blob/aafeb0fc6f22cbf0eaeed126eff8be45b0360a35/config.json)

39 页报告 v1，本批对照 PDF 第 10–13 页的表 2、3、4 和图 3、4 及紧邻的设置、讨论。表 2 的 MATH 是基座四样例 CoT，1.5B 的 49.8 不宜与表 3 指令版的零样例贪心结果合并。按三种大小依次看表 3 的英文 MATH，CoT 贪心是 75.8、83.6、85.9，TIR 贪心是 79.9、85.2、88.1，提升 4.1、1.6、2.2 个百分点。相邻两条小字行分别为八份候选的多数票和奖励选优。表 4 中文三列的平均数，TIR 减 CoT 分别为 −2.7、−0.9、−2.8 个百分点。图 4 只覆盖列出的英文任务，不能拿它替所有中文任务断言工具一定提高成绩。[英文表 3](https://arxiv.org/pdf/2409.12122v1#page=11) · [中文表 4](https://arxiv.org/pdf/2409.12122v1#page=12)

固定模型卡对 MATH 上三种大小的 TIR 列出 79.7、85.3、87.8。它们与报告 v1 表 3 的展示值不同。分别保存两个来源及各自数字，尚无足够证据把差异归因于测评代码、模型版本或一次更新。复算脚本从 PDF 表格坐标选择贪心行，另从模型卡提取三项叙述，未把本地题目计入基准复现。

Lab189 在 CPU 上用 bartowski 发布的 Q4_K_M 量化权重求解两道原创场景、各一个中英文版本。英文与中文装箱都是 5，平均数都是 4.625；以字串 37/8 为均值参考时字面匹配为 2/4，精确有理数比较为 4/4。中文装箱在 256 个生成词元上限结束，方框完整，另三条由结束标记停止。四条输出保留全文与编号并由发布分词器反解核对。没有测量 TIR、奖励选优、云 GPU 或基准集。[Lab189](../../labs/189-whole-boxes/README.md)
