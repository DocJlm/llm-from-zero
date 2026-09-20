# 数学基础 312–313：实际阅读、编写与检查交接

记录日期：2026-09-19。范围只含本批两篇正文、lab10 和本文件前缀的独立研究记录。未修改共享配置、导航、全局目录或其他作者页面。

## 正文与实验

- `docs/zh-cn/course/03-math-ml/data-splits-and-generalization.md`，order 312，id `course-data-splits-generalization`，先修 311。
- `docs/zh-cn/course/03-math-ml/classification-metrics-and-thresholds.md`，order 313，id `course-classification-metrics-thresholds`，先修 312。
- `labs/10-evaluation/evaluation.py`：仅标准库的真实小规模计算，没有模型训练。
- `labs/10-evaluation/check_examples.py`：22 组边界及行为检查。
- `labs/10-evaluation/README.md`、`requirements.txt`：数据、规则、运行、预期和保存说明。

两页合计 7 段独立 Python 示例、12 题完整折叠解答。文档段落原文、硬预测标签和构造概率全部可追溯。标题中“校准”仅解释观察方法，没有报告模型已经被校准。

312 核心教学判断：先定义将来“新”的单位，再划分数据。文档、用户、时间并非一个越严格越正确的固定阶梯；必须与部署目标一致。只认文档编号的查表在混分时得满分，是一个明确的捷径反例，不代表任意切分或真实语言模型都会有同样差距。

313 核心教学判断：正类、矩阵轴、类别集合、零分母和平均方式都是指标合同的一部分。阈值选择与测试评估分开；小样本频率吻合不证明校准。

## 已有通读材料的复用，不新增“已读”计数

本批沿用已逐篇记录的实际阅读，不把引用它们另算一轮通读。

| 材料 | 固定版本与既有记录 | 本批用途与注意事项 |
|---|---|---|
| math-for-ai `docs/ch8/ch8_2.md` | commit `8a73d6b3c037981f575b877c77b7c7eda9ea32cc`；`foundations-005.jsonl` 中该路径 full_text_read | 经验/期望误差、模型选择。编写时明确验证和测试的不同用途；未照搬上游可能混用的名称 |
| math-for-ai `docs/ch8/ch8_6.md` | 同一 commit 与 `foundations-005.jsonl` | 交叉验证/选择与评估角色；本批不新增嵌套 CV 实验，不把相关折的波动当独立抽样 |
| math-for-ai `docs/ch10/ch10_1.md` | 同一 commit 与 `foundations-005.jsonl` | 训练中心化统计量用于新输入；本批只讲一维标准化，未引入 PCA 推导 |
| math-for-ai `docs/ch12/ch12_6.md` | 同一 commit 与 `foundations-005.jsonl` | 区分评分、概率和决策标签；sigmoid 形式不自动证明概率校准 |
| thorough-pytorch `source/第三章/3.7 训练与评估.md` | commit `4fe55664dc6b37dd32d551a96e317a61ba69e83e`；`foundations-003.jsonl` | 训练/评估条件及平均口径，本文不使用 PyTorch，也未把 train/eval 模式当数据隔离替代品 |

上述原始阅读记录的范围和疑点保持原样；本批只是转化教学内容。

## 新核查的一手网页：真实范围

### scikit-learn 指标 API

来源：[precision_recall_fscore_support](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.precision_recall_fscore_support.html)。

2026-09-19 经网页工具访问时页面标题明确显示 **scikit-learn 1.9.1 documentation**。这是访问时的 stable 文档版本，不是本机安装版本，也不是 Git 提交。没有安装或调用 scikit-learn。

实际阅读全文范围：API 正文起点至 Examples 结束，工具解析行 633–782。包含 precision/recall/F-beta/support 定义、参数、labels 顺序、pos_label、macro/micro/weighted/samples 平均方式、zero_division 选项、Returns、Notes、文末示例。导航列表不计教程阅读；文末引用和源码链接没有逐一跟进，不声称读完库的用户指南或实现。

本批核实：
- 宏平均对各标签等权，加权平均按真实支持数，微平均先加总计数。
- 没有预测正例时 precision 未定义，没有真实正例时 recall 未定义；两者都没有时 F-score 未定义。
- zero_division 是软件约定，必须与定义区分。
- 类别顺序和纳入的类别集合会影响报告。

本项目逐类保留 None、平均时按 0 的约定是明确的自有实现；不声称直接运行官方函数得到这些输出。

### scikit-learn 概率校准说明

来源：[Probability calibration](https://scikit-learn.org/stable/modules/calibration.html)。

同日访问时页面标题显示 **scikit-learn 1.9.1 documentation**。实际用于本批并精读的范围是导言与 **1.16.1 Calibration curves** 文字段落（工具解析行 73–94），同时核对 1.16.2 开头关于校准器拟合与数据独立性的说明（95–98）。网页工具还返回后续方法和参考文献；本记录不把返回这些内容算作它们已完成深读。

已读内容包含：
- 相近概率预测对应实际正类频率的校准含义。
- 每箱平均预测概率、正类频率、样本数各自的作用。
- 概率损失同时受校准、区分能力和数据随机性影响，不能仅以损失变小断定校准变好。
- 拟合校准器也是学习步骤，需要注意拟合数据的角色。

**图像没有实际查看**；不能声称审过文中模型曲线。没有阅读全文链接的 Platt/Guo 等原始论文，没有复现官方校准示例。本批不讲其完整算法或使用图中数值。正文分箱示例的原始数据与实现均为本项目原创，未引用上游图形或结果。

## 实际执行结果

最终脚本将分箱概率求和改为 `math.fsum`，与正文一致。十个 0.8 的报告均值显示 0.8；这只是累加舍入控制，不是校准证据。

实际命令：

```bash
python -X utf8 labs/10-evaluation/evaluation.py
python -X utf8 labs/10-evaluation/check_examples.py
python -X utf8 labs/10-evaluation/evaluation.py --output-dir research/reading/math-foundations-evaluation-run-20260919
python -X utf8 research/reading/math-foundations-evaluation-validate.py
```

第三条已经执行并创建结果，重跑时须换新目录；拒绝覆盖是预期行为。第四条可反复复验，会更新本批维护验证 JSON，不改原始实验报告。

实际保存：
- `math-foundations-evaluation-run-20260919/report.json`：原始数据、split ID、计数/指标、阈值候选、固定测试结果、分箱、Python 版本和脚本 SHA-256。
- `math-foundations-evaluation-validation.json`：7 个正文块的真实 stdout、22 组检查结果、维护核查范围与保存报告 SHA-256。
- `math-foundations-evaluation-validate.py`：在互相隔离的命名空间执行正文块；用另一种集合计数方式复算已保存的二分类结果，并从保存的原始标签复算多分类和阈值结果。

复算结果：
- 段落混分 1.0，文档分组 0.5，两种均为 4 条训练/4 条验证。
- 二分类手算矩阵 `[[4,1],[2,3]]`，accuracy=0.7，precision=0.75，recall=0.6，F1=2/3。
- 三分类 macro F1=28/45，micro F1=2/3，weighted F1=92/135。
- 验证选择阈值 0.3，测试矩阵 `[[1,2],[1,2]]`，测试 F1=4/7。
- 标准化训练均值 2、尺度 sqrt(2/3)，混入验证后的均值 26.5。
- 空校准箱保留 None；十条 0.8 构造记录正类频率 0.8。

22 组检查包括 729 种小规模单标签三分类组合；此穷举仅验证该指标恒等关系的程序实现，不是数据泛化实验。还覆盖非有限概率/阈值、空候选、浮点/布尔标签拒绝、分组交叉、预处理隔离、类顺序、缺失类别、分箱端点、测试不参与选择、测试只在候选之后计算一次、拒绝覆盖与默认无结果文件。

## 审读与未完成范围

两篇正文、实验主程序、22 组检查和 README 已经由根代理独立全文审读。根代理负责依据保存的 report.json 生成并核对 312 划分图，再做全站构建、公式/移动端/导航检查；本代理没有自行运行共享构建，也没有宣称浏览器验收完成。

未进行真实模型预测、真实用户数据评估或校准训练；未在 macOS/Linux 执行命令。L2 推导、早停训练曲线按计划留给后续 314，当前两章没有占位链接。

本批代码与正文交接后冻结，等待根代理下一项明确任务。

