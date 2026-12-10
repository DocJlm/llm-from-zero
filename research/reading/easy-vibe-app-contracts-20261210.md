# 模型返回了什么，读者后来又能看见什么

SwiftUI 食谱和编辑器项目问答分别把模型结果交给本地数据库和流式界面。本次完整阅读英文 734 行与 902 行，另按选段核对 15 个译本。简中食谱明确要求保存经用户确认的结果，简中编辑器则从本地检查做起。两份英文稿各有独立实现步骤。此前已经处理过的德语 iOS 缩编沿用原记录。[逐篇阅读范围](easy-vibe-app-contracts-20261210.jsonl)

## 同一个菜名下的两种做法

SwiftUI 英文稿要求模型返回菜名、食材、步骤。持久化表单另列名称、时长、难度、说明、时间、标识和颜色。怎样保存两个列表仍需设计；说明字段也可以承载序列化内容，前提是读写两端采用同一约定。[固定原文的模型请求和实体字段](https://github.com/datawhalechina/easy-vibe/blob/130e9b75b28b524e8cc74e615fd9733a4e2b330d/docs/en/stage-3/cross-platform/ios-app/index.md#L375-L431)

给两个自编结果都取名“番茄豆腐”，食材相同。第二步分别写“煮汤”和“拌匀”。用标准库 SQLite 写入后关库，再重新打开按编号倒序读回。只看标题，两条相同。读回保存的完整 JSON 后，记录 2 的第二步是“拌匀”，记录 1 是“煮汤”。这个对照能检验丢字段的情况，没有运行 SwiftUI、Core Data 或模型。[离线复算](easy-vibe-app-contracts-20261210.py) · [重开记录](easy-vibe-app-contracts-20261210-history.json)

## 一段循环在两个 API 版本上分别遇到什么

VS Code 英文稿把模型返回的 `response.stream` 逐块交给 Markdown 输出。使用本机 TypeScript 5.3.2，从固定教程提取这三行及斜杠命令提供者赋值，分别用微软两个版本的公开类型声明编译。另试仅将响应属性改为 `response.text`。在相同编译设置下，两个原版循环的诊断不同。[固定教程](https://github.com/datawhalechina/easy-vibe/blob/130e9b75b28b524e8cc74e615fd9733a4e2b330d/docs/en/stage-3/cross-platform/vscode-extension/index.md#L485-L508)

| 片段 | 1.90.0 | 1.150.0 |
| --- | --- | --- |
| 遍历通用流后直接输出 Markdown | 返回类型未声明 stream 属性 | 已有 stream，取得的块不能直接作为字符串或 MarkdownString |
| 遍历 text 再输出 Markdown | 调用处零诊断 | 调用处零诊断 |
| 给参与者赋值 slashCommandProvider | 类型没有这个属性 | 类型没有这个属性 |

版本 1.90.0 是教程声明的最低版本。1.150.0 对应 2026-12-09 的发布，本次固定到具体提交。只检查调用方，采用 strict、noEmit 和 skipLibCheck；没有据此推断完整插件可编译、模型可用或运行中不会断流。两份声明与 MIT 许可的校验值均已归档。[1.90.0 声明](https://github.com/microsoft/vscode/blob/89de5a8d4d6205e5b11647eb6a74844ca23d2573/src/vscode-dts/vscode.d.ts#L18999-L19026) · [1.150.0 声明](https://github.com/microsoft/vscode/blob/c1c08d4bc39acf595a956a93846b9cd257d466af/src/vscode-dts/vscode.d.ts#L20473-L20514) · [诊断回执](easy-vibe-app-contracts-20261210-types.json)

在仓库根目录运行 `python -B -X utf8 research/reading/easy-vibe-app-contracts-20261210.py`。要复查类型，按[来源清单](../manifests/vscode-api-editions-20261210.json)还原四个文件及固定的 easy-vibe 树，再运行 `node research/reading/easy-vibe-app-contracts-20261210.cjs "<本机 TypeScript 5.3.2 的 lib/typescript.js 路径>"`。
