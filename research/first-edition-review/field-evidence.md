# 第 1503 节 · 原文相差一位，程序读到什么

2026-12-10。[正文](../../docs/zh-cn/course/15-applications/structured-output.md#decimal-example)在第 8 节增加两种读法、标准库示例和一道文字复核题。[组件](../../docs/.vitepress/theme/components/FieldEvidence.vue)只重放[已核算的数据](../../docs/.vitepress/theme/data/field-evidence.json)。原写法与两种读数都以字符串交给浏览器，避免再经一次数值转换。

## 一次只改变梯度原文

从 C01 的 F01 取原始 UTF-8 文本，保留 `stop`、梯度以外的字段和文字。原样保留一行，再换五种写法。不扩充 29 条手写样例，也不修改现行判题规则或读者包。[重放程序](field-evidence-data.py)调用原检查器，从业务检查记录读取梯度观察值。独立路径从同一份原文直接构造十进制数，再用原数字串表示的分数核对数值。[逐行结果](field-evidence-data.json)包括把浮点数事后转回十进制的反例。

| 写法 | 普通读数 | Lab85 应用状态 | 原文表示的数等于 4 |
|---|---|---|---|
| `4` | `4` | 待人工复核 | 是 |
| `4.0` | `4.0` | 待人工复核 | 是 |
| `4e0` | `4.0` | 待人工复核 | 是 |
| `4.0000000000000001` | `4.0` | 待人工复核 | 否 |
| `4.000000000000001` | `4.000000000000001` | 内容拒绝 | 否 |
| `3.9999999999999999` | `4.0` | 待人工复核 | 否 |

原检查器的浮点比较在第 4、6 行看不到差异。把示例改成 `Decimal(usual)`，恰好也只有这两行的最后一列改变。参照 Python 3.13 的 [JSON 解码参数](https://docs.python.org/3.13/library/json.html#json.load)、[Decimal 构造](https://docs.python.org/3.13/library/decimal.html#decimal.Decimal)与[浮点数表示](https://docs.python.org/3.13/tutorial/floatingpoint.html)。这里只讨论有限的已知输入和等于 4 的要求。重放不代替任意输入的协议、重复键、资源上限和字段校验，也未验证一般十进制运算规则。

[固定包](part15-retrieval-bundle.json)的 1,236 个成员逐一核摘要。取出 Lab85 及相应历史响应检查文件与工作区比对。六组测试通过，复跑 29 条样例，63 个产物逐字节与参考版一致。汇总另去除时间戳和 Python 版本字段后比较。4 条待复核、21 条内容拒绝、2 条不完整、1 条拒答、1 条服务错误。四份历史响应的检查与存档一致。没有新模型请求、人工签核或云端计算。

## 浏览器和普通构建

- 构建输入 `0832e5f4f`。[613 项测试](field-evidence-test.json)均通过，[普通构建](field-evidence-build.json)成功，保留压缩后超过 500 kB 的分块提示。
- [浏览器记录](field-evidence.json)来自同一台机器的模拟视口。320 暗色、360 与 1280 亮色，各核六项选择和回到原样共七个状态。使用空格、回车和点击，逐字比对读数及状态说明，检查折叠题、两处锚点、页面代码和下载地址。在略小于四时逐档检查正文 16 至 22 px，所查区域没有横向溢出，按钮高度至少 44 px。无所监听的脚本错误、控制台错误或水合不一致。
- 逐张查看 [320 暗色](../../output/playwright/field-evidence/rounded-320.png)、[360 亮色](../../output/playwright/field-evidence/rounded-360.png)、[1280 亮色](../../output/playwright/field-evidence/rounded-1280.png)和相应的三张 `next` 截图。三个视口均通过页面链接下载 6,147,220 字节的包，解出上述文件并重跑检查、正文代码和负对照。
- [搜索检查](field-evidence-index.json)核 175 组字节、完整索引和按需查询。441 条查询顺序与结果吻合，两条新增标题均命中第一位。[汇总](field-evidence-render.json)核 509 个目录页、12,079 处正文区中文内链、2,018 条来源记录、20,030 个公式标记，其中 4,167 个为行间公式。9,141 个搜索目标含 3 条辅助路由上的 13 个目标，未发现锚点缺失或多重匹配。245 页链接 148 个 ZIP，689 处包内相对文件引用无缺失。
- 未检查外链时效、所有公式语义、真机、辅助技术或公网。本次构建晚于既有发布预演，公开前还要更新分包与线上验证。未公开仓库，未部署 Pages。

## 复查顺序

在保留本次构建输入的检出目录执行。先准备站点依赖和 [Lab85 指定依赖](../../labs/85-structured-output/requirements.txt)。以下命令会重写本地检查结果。前两项构建检查需要干净的站点输入。预览单独开一个终端，以下用的 `$cli` 指向 Playwright CLI 的 JavaScript 入口。

```powershell
.venv/Scripts/python.exe -B -X utf8 research/first-edition-review/field-evidence-data.py
python -B -X utf8 research/first-edition-review/search-status-build.py test field-evidence
python -B -X utf8 research/first-edition-review/search-status-build.py build field-evidence
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4267 --strictPort
```

预览就绪后，在项目根目录的另一个终端运行，完成后关闭预览。

```powershell
python -B -X utf8 research/proof-pages-v1/check-production-math.py
python -B -X utf8 research/reader-archive-audit-v1/check-production.py docs/.vitepress/dist
node research/proof-pages-v1/check-search-index.mjs
node --max-old-space-size=6144 research/first-edition-review/split-ties-index.mjs field-evidence
.venv/Scripts/python.exe -B -X utf8 research/first-edition-review/field-evidence.py $cli
.venv/Scripts/python.exe -B -X utf8 research/first-edition-review/field-evidence-render.py
```

同期的 [TypeScript 译文核读](../reading/easy-vibe-ts-20261210.md)单独记账。九份译文里的示例没有作为本节技术依据。
