# 关掉一个目标，哪一项权重改了方向

2026-12-11。读者站与实验目录对应 `16064d736`。条件见 `b8ca579c6`，实际更新与新包见 `39a4330b0`。本次保留上轮[标准库与单进程自动求导的枚举](../reading/microbatch-angle-20261211.md)。现在两组更新方向相互妨碍的例子都可在网页中选择。

## 六处课堂问题

| 读者入口 | 新增解答 | 先检查的动作 |
| --- | ---: | --- |
| [第四编优化器](../../docs/zh-cn/course/04-neural-networks/optimizers-and-learning-rate.md#first-adam-step) | 1 | 把第一步的两个矩代回去，看梯度乘四对 SGD 与 AdamW 的作用 |
| [第十编对话标注](../../docs/zh-cn/course/10-finetuning/chat-templates-and-labels.md#cut-before-labels) | 2 | 先标后截与先截后标分别保留哪些目标 |
| [第十二编数据并行](../../docs/zh-cn/course/12-training-systems/data-parallel-training.md#three-plus-one) | 1 | 第二个微批只有一个 7，为什么它占一半或四分之一 |
| [第十二编流水线](../../docs/zh-cn/course/12-training-systems/pipeline-parallel-training.md#pipeline-direction) | 1 | 分开改排程与损失分母，找出梯度换号的条件 |
| [训练手册带读](../../docs/zh-cn/papers/ultrascale-pipeline.md#two-adam-steps) | 4 | 对齐两张吞吐图，比较日志、首步与次步的更新量 |
| [Lab193](../../docs/zh-cn/labs/microbatch-reduction.md#one-weight-two-ways) | 4 | 勾选八个位置，检查单项换号、完整梯度的余弦与两种损失在一步后的变化 |

[Happy-LLM 第五章的复查](../reading/happy-window-20261211.md)含两份数据集代码和四处损失计算。另将[两进程送回的梯度与单进程更新](../reading/microbatch-steps-20261211.md)分开保留。新核的[两进程 Picotron 梯度桶](../reading/picotron-buckets-20261211.md)是平行的技术证据，尚未写进页面。

## 网页、计算和下载

[计算模块](../../docs/.vitepress/theme/utils/microbatch-directions.mjs)用两类分数之差计算交叉熵。对每个位置，按其真实标签分别取另一个分数和正确分数。两者之差经 sigmoid 后就是损失对这个差值的导数。按两套份额加权后，再从相同起点移动十二个参数，各做一次新的前向。和 [Python 两类 softmax 复算](../../labs/193-microbatch-reduction/inspect_run.py)对照时，全部 255 份非空选择的 6,120 个梯度分量、6,120 个新权重和 1,020 个新损失的最大绝对差均小于 `3e-16`。余弦和内积的最大绝对差小于 `1e-15`。另核全空状态和 11 种错误参数。[校核程序](gradient-steps-math.py) · [逐类误差](gradient-steps-math.json)

[补充包](../../docs/public/labs/gradient-steps/gradient-steps.zip)共有 13 个成员，30,326 字节，原两阶段实验包仍可另取。[打包程序](gradient-steps-bundle.py)只收录本书程序、测量、输入和许可说明。[独立解压检查](gradient-steps-replay.py)按[清单](gradient-steps-bundle.json)检验每个成员，在新目录实跑两个 CPU 进程和 24 条单进程优化轨迹。三个新文件都与记录逐字节相同。另将一个已存的二阶矩故意改坏、输入六种无效位置串、重复指定相同的输出目录，都没有被接受。[复跑记录](gradient-steps-replay.json)

## 实际阅读检查

[浏览器脚本](gradient-steps.js)在 320、390、1280 像素宽下试过预设、键盘、全空及只留一个位置，切到例甲时检查两个上升的数值。三个宽度各试 16、19、22 像素的正文。初看开发版时，最窄屏的大字号下个别读数换了行，后改为统一的上下排列。检查了普通构建的原例、例甲、清空及 AdamW 解答的代表截图。

390 像素下另在浏览器内枚举全体选择，每个非空选择轮换十二项权重，分别核对两组份额、方向、相对条长、读数和更新结果。最初脚本对占位横线后的空白也进行了比较，改为先去掉无意义的外侧空白，数值与条长的容差保持不变。从两页实下载相同的包，分别在普通站和分包解压后重算 255 组及已存优化轨迹。[普通浏览器](gradient-steps-ordinary-browser.json)与[分包浏览器](gradient-steps-staged-browser.json)逐字段相同，含十二张截图散列。每个宽度打开并收起 13 项解答，点击六条跳转，从搜索定位到实验，从收藏返回同一段，纵坐标差均为零。

[全站正文](gradient-steps-routes.json)有 536 篇、3,770 条连接，180 节课可以走到其余四类的全部入口。[543 个目录页](gradient-steps-links.json)有 12,617 条正文内链和 9,771 个页内定位。[上游入口](gradient-steps-sources.json)按此次渲染位置核对，外链响应沿用此前范围。[四类折叠框](gradient-steps-entries.json)共 2,699 个，新增 13 道带解答的题。28 个未用手写折叠框的入口中，第十六编末课的六道行内题[已分开核过](exercise-entries.md)，还需逐页核 24 个实验、两个模型专题和一篇带读。折叠框数量只帮助查漏。

[普通构建](gradient-steps-build.json)和 [618 项测试](gradient-steps-test.json)都通过。[普通站下载](../reader-archive-audit-v1/production-downloads.json)核了 279 个来源页的 174 个 ZIP，以及包内 1,016 个 Markdown 或许可文件的 735 条相对引用。

## 对照分包

[本地预演](gradient-steps-stage.json)与普通站使用相同的正文、构建脚本和实验文件。站内保留 145 个 ZIP，另有 29 个待发附件，未上传。站点为 6,176 个文件、761,087,474 字节。两次构建仍提示有文件压缩后超过 500 kB。[分包复核](gradient-steps-staged.json)逐页比较图片、20,487 处公式和其中的 4,181 处独立公式，另核站内链接和下载地址。[课程导航](gradient-steps-pagers.json)核过 180 节课，两个方向各 179 对相邻链接，跨 16 个编界。

[普通站检索](gradient-steps-index.json)有 182 份索引，[分包检索](gradient-steps-pages.json)有 182 份。两边均有 9,406 个检索文档、201,149 个词项。按页面和标题锚点核 3,919,421 条词频记录，619 个查询的命中集合和前 16 名逐位相同。新增八项查询都把目标段落排在第一位。

[首版清单](../first-edition-remaining-20261021.md)仍保留全书的未结范围。
