# 从分包版找到第 1511 节，再把实验拿到手

2026-12-10。[普通构建](bind-result-render.json)来自 `56e52e793`，[本地分包](bind-result-stage.json)从 `0e106cb4c` 开始。对照两次构建的 docs、scripts、tests、两份 npm 清单与预览配置，六项 Git 对象相同。沿用普通版的 [618 项测试](bind-result-test.json)。本次未重跑 npm test。

## 读者从哪里进，拿到什么

从站内搜索框输入“查到哪条就读哪条”，第一个结果打开第 1511 节的三行工作流表。从首页重新搜索 `follow_record.py`，第一个结果打开只改候选版本的练习。再点击页面里的实验包。[浏览器记录](bind-result-workbook.json)覆盖 320 像素深色、390 和 1280 像素浅色三个模拟视口。每次都实际下载 1,606,269 字节的 ZIP，逐个比对 943 个成员和[打包清单](part15-control-bundle.json)的 SHA-256，并将包中课文与仓库正文逐字节比较。未请求外站。

第一次下载后，成员名检查把清单的相对名直接与 ZIP 中的完整名比较，因此报错。检查脚本现明确验证每个文件都位于 `assistant-workbook/` 下，同时保留成员数、全名集合和逐项摘要检查。修正后从三个全新的浏览器会话重跑通过，未修改实验包或网页。

## 全站还核了哪些内容

| 项目 | 结果 |
| --- | --- |
| 分包 | 站点 6,007 个文件，716,933,814 字节。按本项目的十进制 1 GB 上限尚余 283,066,186 字节。119 个站内 ZIP、29 个本地预留附件，20 个历史 ZIP 不进入这两份输出。 |
| 页面与公式 | 对照 515 个 HTML 的下载地址。509 个目录页有 12,100 处正文内链、9,361 处带片段的目标、2,018 条来源记录，两个成品正文的 20,030 处数学片段相同。 |
| 搜索 | 普通版 177 组，分包版 175 组。通过本地 HTTP 核分包版每组的字节，按网址和锚点对齐 9,154 个目标，核 197,854 个词项、3,801,170 条词频。4,080 个内部编号改变，457 条查询的命中集合及前 16 名次序相同。 |
| 浏览器回归 | 在 320、360、1280 像素打开另外两条搜索结果，经目录进入 Lab10，逐一核 70 种分法并下载第三编实验包。以站内导航和直接刷新对照预留附件链接，未实际请求外部附件。 |

[文件](bind-result-files.json)、[搜索](bind-result-pages.json)、[浏览器回归](bind-result-ui.json)与[汇总及散列](bind-result-summary.json)共同标记这次预演。构建仍有大分块提示。没有公网或真机实测，没有创建发布标签、上传附件、部署或改变仓库可见性。语音材料的分发依据见[单独核对](huihui-distribution.md)。

## 本地复查

在保持普通构建和配套回执一致的核验副本运行以下命令。`$work` 用第一条命令实际输出的临时目录，`$cli` 指向本机 Playwright CLI 的 JavaScript 入口。启动预览后另开终端，设置相同的变量，完成后关闭预览。

```powershell
$review = 'research/first-edition-review'
python -B -X utf8 "$review/bind-result-stage.py"
$work = '<本次 tmp/pages-随机后缀 目录>'
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4268 --strictPort --outDir "$work/pages"
```

```powershell
python -B -X utf8 "$review/bind-result-stage.py" - $work files
node --max-old-space-size=6144 "$review/search-parts-pages.mjs" $work bind-result
python -B -X utf8 "$review/bind-result-stage.py" $cli $work ui
python -B -X utf8 "$review/bind-result-workbook.py" $cli $work
python -B -X utf8 "$review/bind-result-stage.py" - $work summary
```
