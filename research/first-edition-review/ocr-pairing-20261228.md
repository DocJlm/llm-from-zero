# 两个框的提交顺序和两条回答的平均顺序

重新逐篇读[混元 OCR 1.0 带读](../../docs/zh-cn/papers/hunyuan-ocr10.md)与[1.5 带读](../../docs/zh-cn/papers/hunyuan-ocr15.md)，各有六道自查题。旧文输入取私有作者 `d8d1cbf4a`。本轮用既有[报告快照与校验清单](../manifests/hunyuan-vision-ocr-primary-v1.json)，核到 [1.0 第 10 页](https://arxiv.org/pdf/2511.19575v2#page=10)表 2 及匹配描述、[1.5 第 9 页](https://arxiv.org/pdf/2607.04884v3#page=9)式 3–7、第 30 页保留范围和[第 31 页](https://arxiv.org/pdf/2607.04884v3#page=31)算法 1。用 Poppler 查看第 10 页上段、第 9 页与第 31 页上段，文字抽取仅用来找原式、相关段落及表格，未将扫描命中记作论文通读。

## 哪个预测框先用掉左框

[复算代码](ocr-pairing-20261228.py)使用[原项目已有的评分函数加载器](../hunyuan-ocr-integration-v1/check-rewards.py)取出固定版本的[框解析和评分](https://github.com/Tencent-Hunyuan/HunyuanOCR/blob/1ef4179e53cf860f7e6fd8276a292e5d05b3e927/train_verl/reward/task_scorers/spotting.py#L186-L340)及[文字距离函数](https://github.com/Tencent-Hunyuan/HunyuanOCR/blob/1ef4179e53cf860f7e6fd8276a292e5d05b3e927/train_verl/reward/task_scorers/text_metrics.py)。只选函数与格式常量，调用 JSON 格式分支，沿用源码内的 Python 编辑距离后备实现。没有载入整个推理框架或调用外部评分服务。

- 两个参考框左端分别为 0 和 6，高 10、宽 12，文本同为 BETA。一个预测框左端固定为 0，另一个从 1 移到 5。每个位置枚举预测与参考各两种顺序，共 20 次。分数和匹配数对照分数形式的交并比，另枚举两种参考分配求最多配对数。
- 取左端为 2 的预测框先交时，它以 5/7 占掉左框，第二框与右框只有 1/3。一次匹配、一次多报、一次漏报，代码得 0.333333556。交换提交顺序后，第二框能以 1/2 达到最低要求，得 1。两种参考顺序都核过。论文伪代码平均的是相似度，固定程序用 1 减平均距离，并在分母加小量，靠近端点时还会吸附到 0 或 1。因此教材用“约”描述三分之一。
- 另用单框核 BETA 与 BXTA 的一次替换。12.5 与 125 先去句点后在快捷分支相等，得 1。两项均用自拟字符串，不能换算为模型实际漏字或金额错误率。

## 两条回答的每个词元共用哪个优势

原来的四个独立优势数值可以检查负号和分母。为了看清式 4 的 $A_i$ 下标，另造一长一短两条回答，每条内部固定优势。第一条 4 个有效词元，优势 +1，权重分别 0.1、1、1、1。第二条 1 个有效词元，优势 −1，权重 1.5。补到相同长度后的三个空位置全程屏蔽。取更新策略与旧训练策略的比值为 1，只算负策略项。

| 汇总规则 | 损失 | 乙唯一有效词元的对数概率梯度 |
| --- | ---: | ---: |
| 式 5 用四个保留项 | −0.375 | +0.375 |
| 原有效掩码仍计五项 | −0.300 | +0.300 |
| 先按每条回答保留项平均，再令两条等重 | +0.250 | +0.750 |

第二行接上[权重函数](https://github.com/pspdada/verl-HYOCR/blob/24a15dab4813ce4962b43144b20da2a0a54254f5/verl/trainer/ppo/rollout_corr_helper.py#L566-L610)与[默认策略损失](https://github.com/pspdada/verl-HYOCR/blob/24a15dab4813ce4962b43144b20da2a0a54254f5/verl/trainer/ppo/core_algos.py#L1312-L1368)，第一、三行按明示规则另算。沿用[已有的函数提取与掩码运算](../hunyuan-ocr-integration-v1/check-loss-denominator.py)，去掉注册装饰器，用简化配置对象，省略与目标无关的统计。第一次把配置检查中的类用 object 代替，导致所有配置都命中排除条件，断言中止。按原检查使用独立空类型后复跑，保留原断言和配置。三条路径均用 CPU 双精度求导，逐元素对照手算。未计 KL、反向经过模型、更新优化器或做分布式训练。

从仓库根目录用 `python -B -X utf8 research/first-edition-review/ocr-pairing-20261228.py` 重放。需要对应的本机固定快照、Git 历史和 PyTorch。见[输入摘要、20 个配对结果与完整梯度](ocr-pairing-20261228.json)。
