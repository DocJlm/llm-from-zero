# 314 正则化与早停：研究范围、实际运行与交接

日期：2026-09-19。只修改分配的新正文、lab11 与本前缀独立研究记录；共享构建、导航、其他章节和图由根代理负责。

## 已完成文件

- `docs/zh-cn/course/03-math-ml/regularization-and-early-stopping.md`，order 314，id `course-regularization-early-stopping`，先修 313。
- `labs/11-regularization/regularization.py`、`check_examples.py`、`README.md`、`requirements.txt`。
- `math-foundations-regularization-run-20260919/run.json` 与六条 CSV 历史。
- `math-foundations-regularization-validate.py` 与 `math-foundations-regularization-validation.json`。

正文包含三段独立可运行 Python、完整 L2 梯度推导、普通 SGD 等价条件、实际训练/停止/恢复规则和六题解答。没有新增缺失页链接。无需云资源。

## 来源与阅读范围

本批没有把已有材料重复记为新通读，也没有新增论文全文阅读声明。

沿用 Datawhale math-for-ai 固定提交 `8a73d6b3c037981f575b877c77b7c7eda9ea32cc`：

1. `docs/ch8/ch8_2.md`，既有台账 `foundations-005.jsonl` 中 full_text_read。实际原记录范围为 Markdown 全部正文、公式、题目文字；图像和外部文献未检查，未逐题完成所有证明。其损失、L2、容量与泛化部分用于知识依赖。原记录已指出“权重大不普遍等于过拟合”和偏置是否惩罚需说明。本章明确特征缩放会改变 L2 作用，不惩罚 b。
2. `docs/ch8/ch8_6.md`，同一已有台账 full_text_read。用于区分模型选择和最终评估；本批不扩展 AIC/BIC 或嵌套交叉验证。
3. 先前线性回归相关章节与本项目 309 已提供均方误差、梯度与形状前提；本批所有新增推导均在正文展开，没有用外链代替解释。

早停实现是本书自行定义的规则，不声称复制 Keras、PyTorch 或其他框架的 callback 默认行为。最低验证快照与显著改善参考值分离，语义通过短表与检查固定。

L2 与 weight decay 的关系只在正文指定的普通 SGD 条件下作代数展开；没有宣称已阅读全文 AdamW 论文、源码或其全部优化细节。

NumPy 2.5.2 所用数组、广播、矩阵乘法和归约接口沿用前面已核过的 API。本批没有新增不确定接口。已直接读取本地安装元数据：版本 2.5.2，`Requires-Python: >=3.12`；实际运行 Python 3.12.10。没有把本机安装元数据当成读完 NumPy 文档。

## 实验是设计出来的，训练是实际算出来的

数据生成式 `y=2+1.5x+noise` 是设计者已知规则。训练 x=[1,3,5,7,9,11]，固定扰动较大；验证 x=[2,4,6,8,10]，扰动为 0；测试沿用相同 x 格点，加入较小固定扰动。

正文与 README 已明确：
- 不是同分布随机抽样，也不是新 x 位置的泛化实证。
- 直线基线与生成式形式相符，有构造优势。
- 反复看验证集、多候选选择会产生选择效应。
- 代码只调用一次测试指标，不会消除设计者依据观察调整数据和配置的选择效应。

开发时确实试算过一次、五次、八次特征与若干 lambda（0、0.001、0.01、0.1、1、10）及更长步数，以选择一个能清楚展示问题的教学例子。这些探索没有作为独立盲测结果使用，也没有伪造完整历史。最终保留并逐行核查的是配置公开、从零初始化重新运行的六条正式轨迹。

本例允许观察到 L2 有帮助，也保留过强惩罚的失败；没有硬编码目标曲线或虚构“实测”。预测都是由每步保存的 w/b 和特征矩阵算出。

## 固定配置

共同条件：float64、学习率 0.05、权重与偏置全零初始化、全批量六条训练记录、上限 3000 步。特征 center=6、scale=5，只从训练 x 计算。

目标：训练 MSE + lambda/2 * sum(w²)，不惩罚 bias。训练 MSE 对 n 取平均，正则项不再除 n。

正式六条：
- fixed_no_l2：degree5，lambda0，固定步数。
- fixed_l2_001：degree5，lambda0.01，固定步数。
- early_no_l2：degree5，lambda0。
- early_l2_001：degree5，lambda0.01。
- early_linear：degree1，lambda0。
- early_strong_l2：degree5，lambda1。

后四条 patience=80、min_delta=1e-5。每步评估，step0 初始化不消耗 patience；最低值严格更新快照；低于上次明显改善参考值减 min_delta 才重置等待。最终恢复已观察到的最低验证值快照。

## 实际保存结果

执行命令：

```bash
python -X utf8 labs/11-regularization/regularization.py
python -X utf8 labs/11-regularization/check_examples.py
python -X utf8 labs/11-regularization/regularization.py --output-dir research/reading/math-foundations-regularization-run-20260919
python -X utf8 research/reading/math-foundations-regularization-validate.py
```

保存命令已经执行；重跑保存须换新目录，原目录不覆盖。纯运行默认不生成结果文件。维护验证脚本可反复执行，更新独立验证 JSON，保留原始正式 CSV。

| 运行 | 行数 | 最佳步 | 最后步 | 最低验证 MSE | 最后验证 MSE |
|---|---:|---:|---:|---:|---:|
| fixed_no_l2 | 3001 | 322 | 3000 | 0.0061953191554 | 0.2463212309928 |
| fixed_l2_001 | 3001 | 400 | 3000 | 0.0043449150944 | 0.0548756399900 |
| early_no_l2 | 402 | 322 | 401 | 0.0061953191554 | 0.0212191048872 |
| early_l2_001 | 479 | 400 | 478 | 0.0043449150944 | 0.0085078533223 |
| early_linear | 364 | 363 | 363 | 0.0408163742559 | 0.0408163742559 |
| early_strong_l2 | 291 | 290 | 290 | 4.8136693734466 | 4.8136693734466 |

共 7538 行。最终只在四个早停候选中按验证值选择 early_l2_001 第 400 步，对其恢复状态算一次测试 MSE=0.0465603622003。

## 自动检查与人工审读严格分开

自动执行：
- 三段正文 Python 分别在独立命名空间运行，与保存配置和结果核对。
- 19 组 lab 检查通过，含中心差分、均值口径、bias、尺度、SGD等价、早停精确边界/快照拷贝、同初始化/首步/历史前缀、测试隔离与调用顺序、保存拒绝覆盖。
- 维护验证器用 Python 的求和/乘方计算，从原始 x/y 和每行 w/b **独立复算全部 7538 行**的预测、MSE、惩罚、目标、权重长度，以及相邻行的梯度更新；另核对每一步的等待状态、最低步和最后/恢复状态。它没有把重新调用主程序当成唯一复算证据。
- 正文一级标题、代码围栏、存在的本地链接、六个折叠答案容器得到结构检查。

人工完成：
- 作者逐段阅读完整正文并手算六题，特别核对 lambda/2 系数、偏置不惩罚、调和式无关内容未混入、早停短序列和特征缩放平方比率。
- 根代理已独立全文审读主程序与正文，并对数据构造/选择效应提出边界补充；补充已落盘。
- **六个答案容器计数不证明答案正确。** 验证 JSON 与终端输出专门将容器检查和人工阅读区分，避免上一批“12答案通过”表述的歧义。

未执行云训练、GPU 或真实用户评估；未在 macOS/Linux 实际跑 shell。图表生成、视觉检查、公式渲染、移动端和共享构建由根代理继续完成；本代理不把代码验证写成网站验收完成。

交接后不自行扩写下一章或修改其他页面。

