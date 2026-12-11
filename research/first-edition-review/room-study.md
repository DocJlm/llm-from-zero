## 2026-12-11 研究设计、失败记录和交接

第十七编原有的八题算例、假定标准误的区间和时间轴都保留。[主课](../../docs/zh-cn/course/17-independent-research/designing-controlled-comparisons.md)及 [Lab118](../../docs/zh-cn/labs/controlled-comparisons.md)、[Lab119](../../docs/zh-cn/labs/failure-evidence.md)、[Lab120](../../docs/zh-cn/labs/research-records.md)另接入一次独立的查号实验。真实输入、来源与运行范围在[研究记录](../reading/room-study-20261211/README.md)。十二题只描述这个固定检查点和这组输入。确认轮十八条未交付保留为零分。开发后的[启动条件修订](../reading/room-study-20261211/amendment.md)单独留档。

### 原有作业和新增离线包

[复跑入口](room-study-originals.py)在变更前的普通站实取原有六个包，核下载字节和 [Lab 交付清单](lab-deliverables.json)，分别解压到空目录。[核查记录](room-study-originals.json)保留本次选定的输入和输出。变更后的两个站又从浏览器取到相同字节。

- Lab118 改题序、条件序、单格键序，结果仍为 1/8 和 1/12。将 11 格 Q6 的 1 改为 0，两种结果归零。删 11、删单格 Q6 或给空值均拒绝。每格分别隐藏一次，用整数权重重新累计 256 份填法，两种权重的整个频数表与读者程序一致。
- Lab119 旧案例指向的六份仓库原件核大小和摘要。第一版与第二版在默认五个情形的报告数据相同。再对五个普通情形和六个边界情形各取 0.01、0.05、0.1，用正态尾概率二分反查临界值。33 组的两种区间端点差均小于 1e−14。0.05 时保留两个不同检验的未决项。没有从这些作业估算模型正确率的标准误。
- Lab120 先建包再从外存摘要核对，换摘要和改正文都拒绝。再把五个变体分别交给单包检查，仅原样副本通过。逐秒取 150 到 180，在末次观察、释放确认两种情况下逐一核区间并长、各段相加、指定设备秒、终点及完整性。149 和 181 拒绝。全是给定的时间轴。
- [打包程序](room-study-bundle.py)用同一批归档生成页面数据和 [19 个成员的读者包](room-study-bundle.json)。[隔离检查](room-study-guard.py)读回离线包，运行原文提取、重算及第二种算法。最初改坏冻结 ID 会在查等长配对时中断，改成在解析前核摘要。现有[七种损坏与禁用断言](room-study-guard.json)均被拒绝，恢复后输出字节不变。

### 两版本地站

基于 `0593721fa` 的 [618 项测试](room-study-test.json)、[普通构建](room-study-build.json)、[本地分包](room-study-stage.json)与[预演复核](room-study-staged.json)。普通构建和分包都提示个别文件压缩后超过 500 kB。分包站点 6190 个文件共 761991297 字节，152 个站内 ZIP 和 29 个待发附件，没有上传。[普通下载检查](../reader-archive-audit-v1/production-downloads.json)从 279 个来源页实取 181 个包，查 1054 份文档与许可文件、765 条相对引用，不含外站与嵌套包内链接。

[普通浏览器](room-study-ordinary-browser.json)及[分包浏览器](room-study-staged-browser.json)均在 320、390、1280 像素宽度操作。[脚本](room-study.js)用键盘逐题展开和折叠，检查三档字号，切换原回答、两端和中间假设、重置及两次采集时长。首次脚本误认为每页恰有三处 ZIP 链接。原页 Lab119、120 各重复提供一次入口，现核三个不同包及重复入口的具体去向。390 宽度实取七个不同 ZIP 并复算新包。人工查看普通版九张组件截图，分包对应九张的文件摘要均相同。这是浏览器设定视口，未用真机。

[正文](room-study-links.json)查 543 个目录页的 12660 条本地链接与 9813 个页内定位。[课程关系](room-study-routes.json)覆盖 536 篇正文的 3780 条连接。[公式与图像](room-study-staged.json)含 20519 处公式。[课程翻页](room-study-pagers.json)实取 180 个页面，跨 16 个编界，各走 179 次前后翻页。[原文入口](room-study-sources.json)核渲染位置，源站更新需另核。[手写解答](room-study-entries.json)共 2754 处，仍有 12 个实验页与第十六编末课用别的形式。

[普通检索](room-study-index.json)与[分包检索](room-study-pages.json)各 183 份索引，9424 个检索文档，201495 个词项，3931677 条词频记录。637 个查询的命中集合与前 16 名一致，三个新增查询的相应标题均排第一。

另见[四个综合项目间的原件核对](project-sources.md)和[仍需处理的范围](../first-edition-remaining-20261021.md)。
