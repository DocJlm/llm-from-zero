# 从普通构建到本地分包，怎样认出同一批内容

2026-12-10。[第 1509 节加入引证练习后的普通构建](joint-evidence.md)来自 `f219a5bf4`，[本地预演](joint-evidence-stage.json)从 `3ac0f0813` 开始。两者提交号不同。逐个比较 `docs`、`scripts`、`tests`、`package.json`、`package-lock.json` 和 `preview.config.mjs` 的 Git 对象，六项一致。预演前后另查这些路径的工作区修改和版本差异。复用同组输入的 [618 项测试回执](joint-evidence-test.json)，本批没有再跑一次 npm test。这个核对不覆盖环境变量、忽略文件和依赖目录本身。

## 哪些文件留在站内

| 输出 | 本地结果 | 复查依据 |
|---|---:|---|
| 普通站点 | 1,523,879,807 字节 | 含现用和历史 ZIP |
| 预演站点 | 6,008 个文件，共 716,900,188 字节 | 保留 119 个现用 ZIP |
| 预留附件目录 | 29 个 ZIP，共 738,664,716 字节 | 独立于站点，未上传 |
| 历史包 | 20 个 ZIP | 不进入本轮站点和预留附件 |

[分包脚本](../../scripts/stage-pages.mjs)按项目采用的十进制 1 GB 上限检查，预演版留有 283,099,812 字节余量。正式发布前仍需核实时点限制。普通构建大小与两项新输出之和还受历史包、链接、索引和客户端资源变化影响。

[构建记录脚本](joint-evidence-stage.py)为站点和附件分别取目录摘要。逐个文件记录相对路径、字节数与 SHA-256，按路径排序，将这些三元组编码为紧凑 UTF-8 JSON 后再取 SHA-256。只存最终目录摘要、文件数和总字节。核验时重新遍历实际目录。另在临时目录用同一长度的两份内容和改名后的文件做对照，三次文件数和总字节都相同，目录摘要各异。摘要只用于与可信回执比较，不能替代发布签名或逐项内容审核。

## 哪些结论有独立证据

1. [文件与跳转](joint-evidence-files.json)覆盖两套输出的 515 个 HTML 文件。逐页比 ZIP 地址次序，49 个页面上共 61 处改往预留附件地址，完整客户端模块中也核对应链接。普通站与分包版共用 148 个当前包，逐包对照[下载记录](../reader-archive-audit-v1/production-downloads.json)中的字节与散列。当前浏览器只实际下载第三编包。
2. [交叉核验](joint-evidence-rehearsal.py)在 509 个目录页核正文区 12,097 处站内中文链接，含 9,358 处带片段目标。首次公式核对把目录页的 `index` 当成根首页，摘要检查报错。补上 `zh-cn/` 前缀后重新逐页核对普通构建 HTML 摘要，并比较两个成品正文的 20,030 个静态数学片段，字节和顺序一致。未据此认定数学推导已审完。
3. [搜索对照](joint-evidence-pages.json)通过本地 HTTP 取预演入口和 176 个索引分组。两版 9,152 个目标中有 4,344 个内部数字编号改变。按实际地址和锚点对齐后，核 197,832 个词项和 3,799,953 处词频记录。454 条查询的命中集合一致，前 16 名的地址次序无变化，另核 32 条指定目标排名。预演版内部逐条比较按需搜索与完整索引，普通版重算的查询结果摘要与[上次记录](joint-evidence-index.json)相同。
4. [浏览器记录](joint-evidence-ui.json)覆盖模拟宽度 320 深色、360 和 1280 浅色。各打开两条搜索结果，走到第 70 种分法。经实验目录再次进入 Lab10，每种宽度核全 70 种分法，下载第三编包并核散列。第 209 节核带空格参数。第十六编通过站内导航与刷新对照同一个预留下载地址，未请求外部附件。

[汇总及证据散列](joint-evidence-summary.json)对应本轮本地输出。预览已经关闭。构建仍有大分块提示。未创建标签、上传附件、公开仓库、部署站点或做公网、真机、弱网验收。占位标签 `first-edition-rehearsal` 不作为正式发布标签。更新站点输入后须重建并核对相应版本。

## 在核验副本重做

保留与[普通版回执](joint-evidence-render.json)一致的成品和相关输入。若另行构建普通版，需要一起刷新它的测试、索引、浏览器与公式等配套回执，不能把不同构建的摘要拼用。下列预演会生成一个新目录，更新同名核验结果。第二行用实际输出路径代替占位符。

```powershell
python -B -X utf8 research/first-edition-review/joint-evidence-stage.py
$work = '<本次输出的 tmp/pages-随机后缀 绝对路径>'
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4268 --strictPort --outDir "$work/pages"
```

另开终端，在项目根目录设置同一 `$work`，将 `$cli` 设为已安装 Playwright CLI 的 JavaScript 入口。每个命令成功后再运行下一条，最后关闭预览。要单独核对已有目录时，直接把该目录作为 `joint-evidence-stage.py` 的唯一参数传入。

```powershell
$review = 'research/first-edition-review'
python -B -X utf8 "$review/joint-evidence-rehearsal.py" - $work files
node --max-old-space-size=6144 "$review/search-parts-pages.mjs" $work joint-evidence
python -B -X utf8 "$review/joint-evidence-rehearsal.py" $cli $work ui
python -B -X utf8 "$review/joint-evidence-rehearsal.py" - $work summary
```
