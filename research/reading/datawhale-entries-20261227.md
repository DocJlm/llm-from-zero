# 从侧栏的章节名回到实际文件

2026-12-27。对[生成站点清单](datawhale-sites-20261227-review.md)中另列的 41 个 HTML 位置，旧台账能直接定位 31 个。本次补查其余十个。核过 106,754 字节的原文件，检查各自静态文字、脚本入口和导航设置。没有执行上游脚本或加载远程插件。下表的版本链接指向对应仓库固定提交中的侧栏原件。

## 六个站点的 187 条路径

每个站点的 `docs/index.html` 都启用了侧栏。逐一核过同版 `docs/README.md` 和 `docs/_sidebar.md` 的文件对象号。六份侧栏共 10,850 字节，按原行号拆出链接，解码路径中的空格并相对 docs 目录定位。186 处直接找到源码，另有一处按补全扩展名定位。没有用浏览器运行这些上游网站。

| 侧栏 | 链接数 | 已有全文记录 | 旧表列为非教程 | 具体观察 |
| --- | ---: | ---: | ---: | --- |
| [base-llm](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/_sidebar.md) | 46 | 46 | 0 | 第一章将环境准备与介绍分列。HTML 同时引用两个 Mermaid 脚本，不能凭静态配置推断图示运行效果。 |
| [code-your-own-llm](https://github.com/datawhalechina/code-your-own-llm/blob/9184e70e7419ebb4cdb4a16a22947d54e7a5290b/docs/_sidebar.md) | 13 | 6 | 7 | 目录中的分词、预训练、中期训练、推理、评测、安全及附录均能定位到文件，固定清单中这七个文件的长度都为零。 |
| [happy-llm](https://github.com/datawhalechina/happy-llm/blob/1e0b3a1e6f8936b8ba4bbd0673e8e2227d196c96/docs/_sidebar.md) | 12 | 10 | 2 | 首章链接含编码后的空格。全站导读用大写 README，第六章入口为小写 readme，索引保留大小写。 |
| [leedl-tutorial](https://github.com/datawhalechina/leedl-tutorial/blob/42006a081f7bd9b977bd830cc6baa9c83b1dfa07/docs/_sidebar.md) | 1 | 1 | 0 | 第二行只给 errata，本轮按同目录的 errata.md 找回勘误。课程作业仍须按[外部入口](foundations-external-access.md)另查。 |
| [math-for-ai](https://github.com/datawhalechina/math-for-ai/blob/8a73d6b3c037981f575b877c77b7c7eda9ea32cc/docs/_sidebar.md) | 100 | 88 | 12 | 旧表把若干导语和拓展阅读放在一起。本轮把这十二份文字逐篇读完并看过五幅配图，详见[单篇笔记](datawhale-entries-20261227-math.md)。 |
| [so-large-lm](https://github.com/datawhalechina/so-large-lm/blob/2fe3caf27bc9f2f893c58ca1345cb0e05663baef/docs/_sidebar.md) | 15 | 14 | 1 | 侧栏首项通往 docs 下的 README，另列 14 个目标。只读首页目录会漏掉侧栏中的入口。 |
| 合计 | 187 | 165 | 22 | 统计单位为原侧栏的一条链接。 |

这里保留原始台账的类别和行号，方便追溯当时的判断。22 项里有七个空文件、两份 happy-llm 导读、一份 so-large-lm 目录和十二份数学材料。新读的数学文字另行说明阅读范围。不把这次对路径的核对计作重读 187 篇，也不据此断言所有站外作业、图片或 Notebook 均已读完。

## 另外四个入口

[同版 easy-vibe 的 examples 目录](https://github.com/datawhalechina/easy-vibe/tree/130e9b75b28b524e8cc74e615fd9733a4e2b330d/examples)下的四个入口，检查范围为 HTML 中可直接提取的界面文字与脚本地址。

- `trae-3d-block-game/src/index.html` 把按键、鼠标、暂停和材料选择分列，入口另载入 main.js。没有核对实际键位事件。
- `trae-block-game/index.html` 直接列左右键用途。与前一例文字对照，两处放置与移除的按键恰好互换，仅凭项目名不宜合并检查。
- `trae-linear-dashboard/index.html` 有工作区、面板名称和所属人列。示例里的名字只能说明静态表格怎样排布。
- `trae-screenshot-demo/index.html` 有跳至正文入口、产品和招聘导航，交互另引 script.js。没有把宣传文字当成效果证据。

四项只用于辨认界面用途，不纳入教材课程、案例或实测。原件与许可沿用[固定清单](../manifests/datawhalechina--easy-vibe.json)和[项目来源说明](../../THIRD_PARTY_NOTICES.md)。此处仅有观察与定位记录，未复制示例代码或修改上游授权。

## 复核

从项目根目录以 Python 3.13 保留断言，依次运行[入口检查](datawhale-entries-20261227.py)和[侧栏核查](datawhale-entries-20261227-sidebar.py)。程序优先使用本地固定快照，缺失时只读指定版本并校验对象号。对照[十个入口](datawhale-entries-20261227.json)和[187 项定位及对应台账行](datawhale-entries-20261227-sidebar.json)。原有回执存在时只做相等比较。
