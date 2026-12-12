# 选错候选会不会改变回答

2026-12-12。由[第 105 节](../../docs/zh-cn/course/01-understanding-models/model-and-product.md#same-input)进入 [ELIZA 原文带读](../../docs/zh-cn/papers/eliza.md)和 [Lab200](../../docs/zh-cn/labs/script-state.md)。在[早期 GPT 专题](../../docs/zh-cn/models/gpt-early.md)另设回读入口，区分程序状态的变化、输入示例的变化和训练更新。最终两次本地构建使用 `e08fa5d17`。

## 哪个词先退出

先把实验的原始输入与[原论文和转录](../reading/history-eliza-20261212.md)分别对齐。另从转录中解析外层表和所需分解模式，按前缀内的历史最高项与其余项目独立计算试用顺序，与本书 Python 程序对照。[检查程序](script-state-appendix.py) · [实算记录](script-state-appendix.json)

| 输入 | 论文附录规则能核到哪里 |
| --- | --- |
| 展览早开门 | LIKE 找不到需要的系词，第二条分解命中并转 NEWKEY，先到 MY。MY 的家庭类别不匹配，第二条分解可用。全排序会先到 IF。 |
| 胸牌损坏 | IF 先于 MY，IF 的第一条分解命中。改成正文假设的 5 分会改变首选。 |
| 展品像画 | IS 让 LIKE 的第一条分解成功，转交 DIT。展示页用本书自己的问句演示相似性追问。 |

范围限于三个固定输入、相关模式和首次动作。没有仿真整套历史程序。历史转录稿中 MY 的第二条分解连着四种重组，教学程序给它三种原创问法，便于按四次看见回绕。课堂移动的是一个编号，未训练模型。另从[模 7 读者包](../reading/mod7-alternatives-20261212.md)核到已训练小模型的 1,260 行分数。调换两条演示的答案后总有另一条一次函数可用，四条循环错位后则没有。这批对照留在研究记录，未改网页的判分或原分数。

## 阅读和复查

- [原文入口核查](../reading/history-eliza-access-20261212.json)里的 DOI 返回 302 指向 ACM，另用 [Crossref 条目](https://api.crossref.org/works/10.1145/365153.365168)对题名、发表年月、卷期和页码。未由重定向推断出版商全文可用。UMBC 的扫描件再次下载与已读件散列相同。版本页首次连接失败，重试后取得正文，与固定提交的版本页字节一致。两个 GitHub 资料链接分别打开对应路径。
- [普通预览](script-state-reader-normal.json)与[本地分包](script-state-reader-pages.json)各在 320、390、1280 像素核 3 句输入、2 个 MY 取值和 2 种排序。每组连发四次再重置。合计 72 组、288 次，逐项比较中间候选、退出、获选、槽位和整句。还从课程跳进实验，从实验回到原文，再进入指定小节，从模型页进入记忆段，检查焦点、可见区域、公式和答案开合。
- 每版都在 390 像素处实际下载一次实验 ZIP，核四个成员与仓库原件。每版从新目录执行两遍完整计算，核对 12 组命令行会话。标准库测试通过。再在临时目录改动一项预期选词，两次检查均以非零状态退出。26 行是人为枚举的结构，1、2、4、8 份是单进程分组，无多 GPU 实测。[复跑脚本](script-state-review.py)
- [第一次测试](script-state-rerun.json)在 `d3090fdd8` 有四处失败。前一批备份后通用署名文件多了一段续读改动说明，而 Lab120–124 的读者包保留先前版本。对照五份包的实际成员，把追加的说明移到[续读审校记录](answer-return.md)，恢复[与打包副本相同的署名文件](script-state-notices.json)。没有改写旧包、改校验值或降低测试要求。修正后的 624 项全部通过。另修正主题后增加一项样式测试，[最终 625 项通过](script-state-test.json)。
- [旧构建的颜色](script-state-contrast-before.json)由触屏截图触发复核。Vue 的作用域选择器编译后只剩全局 .dark，组件自身设定的浅色纸面仍在。深色模式的回复只有约 1.16∶1。改为主题祖先加局部组件的选择器，另测试实际编译结果。最终[普通版](script-state-contrast-normal.json)和[分包](script-state-contrast-pages.json)各核两种主题、三种宽度、15 处默认示例文字。每个主题的三档测值相同。按 [W3C 的相对亮度定义](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)合成计算样式中的前景和背景，最小值分别约 5.57∶1、5.71∶1，深色回复约 9.12∶1。未覆盖每个交互状态、抗锯齿、阴影、设备显示或整站无障碍合规。
- 每版另用 360 像素深色触屏模拟点选排序、换问法、重置。三档宽度在真实搜索框用回车分别打开四个指定标题，合计 24 次。[普通版](script-state-dialog-normal.json) · [分包](script-state-dialog-pages.json) · [两份索引](script-state-search.json)的 691 组查询命中集合与前 16 名顺序一致，含三项空结果。

## 整站随批复核

[普通构建](script-state-build.json)和[本地分包](script-state-stage.json)各 552 页，压缩后有大于 500 kB 的脚本提示。从 180 篇主线出发，正文、先修和相关阅读直接到达 365 篇非主线内容。[文章路径](script-state-routes.json) · [306 个源码入口及折叠框](script-state-code.json) · [静态资源](script-state-assets.json)

[普通预览实取 192 个 ZIP](script-state-downloads.json)。分包保留 163 个，另 29 个附件由本地拦截下载地址并逐一比对文件字节。[分包取件](script-state-release.json) · [校验命令](script-state-commands.json) · [两版站内链接和文件清单](script-state-verified.json)。每版各 13,037 处正文站内链接，含 10,142 处片段。上述 QA 使用本地 Chromium，未上传、发布或验证公网权限。

[汇总程序](script-state-verify.py)以含 pages 子目录的分包目录为参数，要求同级工作目录下有 normal，以及本次的研究记录与本地原始转录稿。它重新计算文章关系、对照源码和浏览器结果，不能替代实际运行浏览器或完整首版验收。[汇总结果](script-state-summary.json)
