# 一道题的两个版本，结论可能换了位置

2026-12-31。对照[固定作业索引](../manifests/datawhale-notebooks-20261227.json)的 70 条重复标记。全部能指向同仓库、同提交中有全文记录的 10 个原件，70 对文件的字节均不同。这次做版本核对和指定段落复读，没有增加课程全文计数。下列 PDF 页码与 Notebook 单元从 1 数起。

## 同样的 63.38% 和 69.37%，该把哪一个给谁

[对齐作业第 190 格](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/README.ipynb)把较高值写给 `masked_normalize`。[导出 PDF 第 72 页](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/README.pdf#page=72)把较高值给了 `masked_mean`，旁边还有 +1.4%。两个显示数相差 5.99 个百分点。用 Poppler 重新渲染该页，视觉上也能看到两行结果和四条图片标签，图本身没有嵌入。原有的[逐格比对](language-alignment-pdf-comparison.json)保留中文缺字限制。

打开同一提交的四张原图。每张都按图例分别检查蓝、橙两条线。

- [验证图](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/images/grpo_length_norm_eval_acc.png)中蓝线代表固定分母，终点略低于 0.70，橙线代表逐回答平均，终点略低于 0.64。高低顺序与 Notebook 一致。不能从折线宽度推出小数点后两位百分数，也没有原始逐题日志证明哪次运行生成了图。
- [训练损失](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/images/grpo_length_norm_train_loss.png)里橙线后段上下波动较大。[梯度范数](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/images/grpo_length_norm_train_grad_norm.png)中橙线末段超过 3。实际代码先调用梯度裁剪，记录其返回值，不能读成裁剪后的范数。[训练熵](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/images/grpo_length_norm_train_entropy.png)的蓝线早期降得快，末端又上扬。数值尺度与训练稳定性仍需分开解释。
- Notebook 第 143、145、147、149、157、176、187–195 格分别核对函数签名、计算片段、默认设置、两个实验的开关与结果。[实现第 406–417 行](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/cs336_alignment/gpro_helper.py#L406-L417)先在每份回答内求和，分别除有效长度或固定 1,024，才对批取平均。相同大小的单项在固定分母下系数相同，有效位置多的一整份回答累计系数会更大。对组内奖励除标准差另有开关，不能从图例的 normalize 推断它也开启。第 157 格所用的关键字和第 147 格的签名也不同，实际实现使用自己的相应签名。

## 256 在哪里停止起作用

[长度实验入口](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/cs336_alignment/grpo_experiments.py#L602-L626)用 50 轮，默认每 10 轮做一次验证。第 223–230 行在内存里备好至多 256 条，但[第 432–440 行](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/cs336_alignment/grpo_experiments.py#L432-L440)把文件路径交给另一函数。该函数[重新读取整个文件](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/cs336_alignment/evaluate_math.py#L46-L114)，按返回结果逐行记分。实际分母为写入结果的行数。它只选每项的第一个候选。原[奖励函数](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/cs336_alignment/drgrpo_grader.py#L1008-L1047)有格式前提，答对与否给二值。

用摘要锁定两个 Python 文件，分模块取出数据加载、格式化、准备、验证调用和统计函数。只让这条路径在临时目录执行。自己生成加一题，替身只答对前两题，评分使用字符串相等。没有加载训练脚本的顶层导入、真实模型、原奖励器或日志服务。

| 输入 | 配置上限 | 备好 | 替身交回 | 统计值 |
| --- | ---: | ---: | ---: | ---: |
| JSONL 四行 | 2 | 2 | 4 | 2/4 |
| 同文件 | 3 | 3 | 4 | 2/4 |
| JSONL 只保留两行 | 2 | 2 | 2 | 2/2 |
| JSON 数组四项 | 2 | 2 | 4 | 2/4 |
| 人为漏交最后一项 | 2 | 2 | 3 | 2/3 |
| JSONL 257 行 | 256 | 256 | 257 | 2/257 |

漏交只用于探测统计函数的边界，不表明真实推理服务发生过丢失。第 31 格中 1,319 是另一个评估示例的题数。假定二值等权、同一分母、百分数按四舍五入保留两位，1–1,319 内有 9 个共同分母可解释这两个数，最小是 284。单靠显示精度无法认定具体题数。

另核第 291、405、442 行三处日志调用。按本组设置每轮提交一次采样、一次更新，每第十轮另交一次验证。如果用[默认横坐标](https://docs.coreweave.com/products/wandb/track/log/customize-logging-axes)，从 0 开始，每次调用前进一步，则五次验证会落在 20、41、62、83、104。这能解释图上为什么出现 100 之后的点。它是对调用顺序的条件推算，没有查阅在线运行历史。

## 同样的题目，译本改掉了哪一步

- [系统作业英文版](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment2-systems/相关文档/cs336_spring2025_assignment2_systems.pdf#page=27)和[中译版](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment2-systems/相关文档/【翻译】cs336_spring2025_assignment2_systems.pdf#page=27)均重看第 27 页。若 128 个样本均分给 4 个设备，每个拿 32 个，所以 4 整除 128。这里译文修正了英文的整除方向。上下文仍要求归约各参数梯度、验证单进程对照并另计通信时间。没有据此判断所有数据并行方案必须等分。
- [easy-vibe 课后作业](https://github.com/datawhalechina/easy-vibe/tree/130e9b75b28b524e8cc74e615fd9733a4e2b330d/docs/zh-cn/stage-2/assignments)仅用来检查版本映射与教学提示。68 份译稿指向八份中文稿，按配对次数累计，二级标题数量各对相同，各有一个 Mermaid 块，文本提示块分别为 147 和 149 个。三对还要看段落。其余 65 对只核了结构与原阅读行，同数量不能证明行文或操作等价。
- 德语版文案作业第 187–195 行仍给出两条操作路径，中文第 263–288 行另有部署检查提示词。考试作业德语第 136–167 行保留接口和评分方式，中文第 191–219、246–258 行另有接口提示词与五项部署检查。智能体作业德语第 110–138 行仍有权限和记录要求，中文第 155–159 行另列五项检查。没有把缺了检查框解读成取消所有相应要求。未运行这些项目，未用于教材案例。

## 复核

[脚本](task-variants-20261231.py)需作者固定快照、Git 和 PyMuPDF。运行 `python -B -X utf8 research/reading/task-variants-20261231.py`，检查 88 个来源对象、原有记录与[本次结果](../manifests/task-variants-20261231.json)。PDF 的文字检验可以复跑，前述视觉观察单独记录。上游材料没有纳入仓库。
