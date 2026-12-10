# 第五项任务做完后，第六项能开工了吗

这道题出自 easy-vibe 的 GitHub 迭代开发课，例子是一个 macOS 联系人应用。查阅简中原文的既有笔记后，本次完整读了英文缩编的 550 行，另对照七个语种的任务表、CSV 导入、收尾审查和交付记录。八份均对应同一项目与主要练习，归作缩编映射。日语稿有 299 行，其余六份短稿各 287 行。[阅读台账](easy-vibe-issue-delivery-20261210.jsonl)

**第六项要同时等第三项和第五项。** 第二项完成后，第三、四项都可以开始。第五项得等第四项完成。把五张任务卡排成一列，共有三种满足所有约束的次序，分别为 2–3–4–5–6、2–4–3–5–6、2–4–5–3–6。这个计数只考虑前置关系。实际还要看人员、优先级和验收结果。首次读表时按最后一列提取，发现简中多了一列状态，改为按任务、优先级、交付物之后的依赖列取值，再与 GitHub 的五份原生前置关系列表逐项比对。[快照与次序复算](easy-vibe-issue-delivery-20261210.json) · [第六项任务](https://github.com/sanbuphy/relationship-compass-macos/issues/6)

## 一份错误的导入文件会留下什么

从固定提交 `d1c83bee5` 看，`importCSV` 会先核表头，再把已有联系人复制到候选数组，逐行处理，最后才替换当前数组。测试里的两个具体输入值得分开读。重复表头时验证抛错并比较整个原列表。名为 `invalidCSVIsAtomic` 的测试用的是缺少 name 表头的文件，程序读到数据行之前就会抛错。如果要直接覆盖“第一行有效，第二行无姓名”这个情境，还需为它单独提供输入并比较调用前后的列表。这样的题可以教读者从测试输入辨认覆盖的路径。[导入实现](https://github.com/sanbuphy/relationship-compass-macos/blob/d1c83bee5bddcea08f2194304413fac6b2b81f1a/Sources/RelationshipCompass/RelationshipStore.swift#L74-L154) · [相应测试](https://github.com/sanbuphy/relationship-compass-macos/blob/d1c83bee5bddcea08f2194304413fac6b2b81f1a/Tests/RelationshipCompassTests/RelationshipStoreTests.swift#L29-L95)

启动恢复的测试分三种情况。有保存文件时从中读到一名联系人，缺文件时加载六个样例，文件内容损坏时也加载六个样例并返回提示。最后一个断言检查了提示文字。恢复出用户原来的数据则是另一项行为，需要另外的备份与内容比对。应用启动时调用 `bootstrap`，保存入口经文件选择面板获得目标，再写入 JSON。[启动入口](https://github.com/sanbuphy/relationship-compass-macos/blob/d1c83bee5bddcea08f2194304413fac6b2b81f1a/Sources/RelationshipCompass/RelationshipCompassApp.swift#L10-L18) · [恢复测试](https://github.com/sanbuphy/relationship-compass-macos/blob/d1c83bee5bddcea08f2194304413fac6b2b81f1a/Tests/RelationshipCompassTests/RelationshipStoreTests.swift#L116-L135)

## 证据对应哪一版

固定提交的历史有九个提交，规格含 24 条编号用户故事，测试文件有 13 个 `@Test` 声明。六个 Issue 的状态、评论及实现项前置关系按 2026-12-10 返回的公开记录保存了摘要。第 1 和第 6 项的完成评论报告 13 项测试通过、构建和打包成功。该提交的 Checks API 返回零个 check run。本次独立核查覆盖文件、依赖关系、测试声明和断言，macOS 运行结果采用作者报告。项目元数据的许可字段为空，这里仅链接案例并作原创转述。[规格](https://github.com/sanbuphy/relationship-compass-macos/blob/d1c83bee5bddcea08f2194304413fac6b2b81f1a/specs/relationship-compass-mvp.md) · [打包脚本](https://github.com/sanbuphy/relationship-compass-macos/blob/d1c83bee5bddcea08f2194304413fac6b2b81f1a/scripts/package-app.sh) · [作者报告](https://github.com/sanbuphy/relationship-compass-macos/issues/1)
