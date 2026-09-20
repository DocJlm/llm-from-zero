# 1101 / 1102 / Lab58 交接

2026-09-20，`rl_foundations_primary` → root。按`research/curriculum-reinforcement.md`完成两章完整候选与获批的Lab58，等待root接入审校。

## 已完成

1. 1101 `learning-from-scores.md`：从学习助手的两种回答、评分表与抽样阈值讲起，逐步解释期望、实际参数更新、评分来源、多步轨迹、token/工具映射和记录；2段完整Python、6题详解。
2. 1102 `policy-gradients-from-expectations.md`：从有限求和推score-function，解释logit/softmax与反传，再到固定样本loss、轨迹、外部环境条件、reward-to-go因果推导、方差和Lab实际输出；2段完整Python、6题详解。
3. Lab58固定3参数树，三配方各两次SGD。独立标准库多项式/逐路径score oracle、18坐标差分、3个新进程恢复逐字段相同，30项检查通过。
4. 作者片段/数值/CLI检查21项通过；严格及渲染数学121式、候选URL元数据/链接/先修DAG通过。尚未做网站/手机验收。

候选最终目标URL建议：

- `/zh-cn/course/11-reinforcement/learning-from-scores`，id `course-learning-from-scores`，order1101。
- `/zh-cn/course/11-reinforcement/policy-gradients-from-expectations`，id `course-policy-gradients-from-expectations`，order1102。

若root改目录，请同时改1102的先修link与1101结尾的下一章链接。1101依赖已有偏好/奖励模型与能力保留；1102依赖1101、梯度和自动求导。没有指向未写1103的死链接。

## 数值与文件

Lab路径：`labs/58-policy-gradient-tree/`，包含README、fixture、原创policy、独立oracle、checks、运行/验证入口、requirements与`outputs/cpu-formal-v1/`7份JSON。

正式报告SHA `f7965e1a59145b7ac4059aafb1e81d77c0d27fa0b7870c1a3447ddac7425e356`。3配方第2步后的精确J依次为1.4224320613、1.4202381954、1.4218964944；不是语言模型性能。最大差分误差1.7809043129e-10。固定tape人工设计，初始数学已知，不称盲测或IID采样。

详见`rl-foundations-course-execution.md`，含候选SHA、输入SHA、运行范围和审批历史。设计原文保留其先于批准/运行的状态；实际批准与结果单独存档。

## 留给root的工作

- 通读两候选及实验，接入docs和catalog后做全站、浏览器与移动端检查。
- 1103不在本次范围；等待GAE来源。没有修改原研究冻结包，没有写docs或Git。
- 实验保存恢复验证的是无动量SGD和固定输入表；不是Adam/RNG/大型模型恢复。样本方向和精确方向不同被如实展示，不要求每步或所有任务都改进。

身份清单在`rl-foundations-course-freeze.json`，`rl-foundations-course-freeze.py --verify`核对本包与原研究冻结依赖。原始参考资料不提交。
