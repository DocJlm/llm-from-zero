# Claude 首发视觉成绩表里的图表题，究竟有多少张图

核读 2024 年 3 月 Claude 3 家族发布和 6 月首版 Claude 3.5 Sonnet 发布中关于视觉输入的段落，并目视核过两页各自的视觉成绩表。两张发布表的图像原件均为 2,200 像素宽。三月表的图表问答行使用 relaxed accuracy，Claude 3 Opus、Sonnet、Haiku 的数值依次为 80.8、81.1、81.7，均标 0-shot CoT，同行 GPT-4V 注明 4-shot CoT。六月表把 3.5 Sonnet 和 3 Opus 分列，同一行分别是 90.8 和 80.8；文档问答另用 ANLS，两列分别是 95.2 和 89.3。后续引用应保留行名、分数单位、评测集和提示设置。这些是发布图上的成绩。[Claude 3 视觉段落及原表](https://www.anthropic.com/news/claude-3-family) · [3.5 Sonnet 视觉段落及原表](https://www.anthropic.com/news/claude-3-5-sonnet)

回到 ChartQA 作者仓库按图文件名计数。固定提交的测试集两份 JSON 各 1,250 行。人工提问的 625 张图各有两问。扩增部分有 987 张图，有一张图出现五次。两份文件有 103 个图文件名重合，合并共 1,509 个不同文件名。所以按题计分时，同一幅图可能多次影响总分。若比较两个读图系统的不确定性，应记录同一幅图下有哪些题与配对预测。此次没有取得 Anthropic 的逐题预测，也没有据此重算它的成绩。[固定版 ChartQA 测试集](https://github.com/vis-nlp/ChartQA/tree/044eabfc306abfe9340c5741f0093aefc5973d06/ChartQA%20Dataset/test) · [完整计数与文件身份](claude-chartqa-20261210.json)

实际查看两幅原图，并与仓库内的 CSV 和题目对读。第一张是 14 横条的食品价格指数图，条端分别标出羊肉 103.7、玉米 103.13，相差 0.57 个指数点。题目答案依次是 14、0.57。CSV 首列表头写作 Country，行值却是食品名，所以必须回到图题与轴标签核实字段含义。[食品图](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/ChartQA%20Dataset/test/png/41699051005347.png) · [对应 CSV](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/ChartQA%20Dataset/test/tables/41699051005347.csv)

第二张是按地区堆叠的门店数。题目要求查 2020 年西欧，底部蓝段标 47。同一年的北美深蓝段也标 47。只看回答的数字，错读图例的人也可能拿到这一题的分数。适合用来设计区分“答案对了”和“指到正确区域”的原创读图练习。[门店图](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/ChartQA%20Dataset/test/png/multi_col_803.png) · [对应 CSV](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/ChartQA%20Dataset/test/tables/multi_col_803.csv)

ChartQA 仓库提供 GPL v3 文件，食品图另署 Our World in Data 与 CC BY，门店图另署 Statista。原图、测试集与发布网页保存在忽略目录。教材仓库记录了链接、校验值、独立计数和教学观察。这次核查两张发布表和两个数据集实例，没有逐题通读全部题面、调用视觉模型或推定训练架构。[仓库许可文件](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/LICENSE) · [复算程序](claude-chartqa-20261210.py)

另从 ACL Anthology 获取 17 页论文出版 PDF。本次读第 1、4、7 个物理页的指定段落，并渲染查看图 1、表 2–4 和第 5.1 节。图 1 中用两条线的差异选出 2015，用橙线的最大纵坐标得 87。表 2 测试行的两个图数与题数分别对回固定清单；表 4 将 300 道抽样人工问题按题型分类。机器出题先从图表摘要提候选答案，再据摘要和候选生成问题，测试材料另有人工作清理。第 7 页说明数值 5% 容差及非数值精确匹配。本批只将这些位置计为实际选读。[指定页与算术检查](chartqa-paper-20261210.json) · [带读页](../../docs/zh-cn/papers/chartqa.md) · [书内归还册数实验](../../docs/zh-cn/labs/shelf-chart.md)

两份发布页、成绩图、出版 PDF、固定测试题、两张图与表、仓库许可及验证代码的 URL 和字节摘要统一登记在[文件清单](../manifests/claude-chartqa-20261210.json)。
