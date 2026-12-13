# 一个文件名怎么会对应两份不同的安装包

2026-12-13。网站输入 `c4df0d0d2`。从[实验资源页](../../docs/zh-cn/resources/index.md#lab-package-notices)可以查[当前 ZIP 来源表](../../docs/public/notices/experiment-packages.txt)，并单独保存[全书许可](../../docs/public/notices/BOOK-LICENSE.txt)和[来源与修改说明](../../docs/public/notices/THIRD_PARTY_NOTICES.txt)。后两份从浏览器落盘的文件名分别为 `LICENSE.md` 和 `THIRD_PARTY_NOTICES.md`，内容与仓库原件逐字节一致。

## 先看一个容易拿错的文件

第 1514 节和第十六编的多模态助手都用到 `llm_study_assistant-0.1.0.dev1-py3-none-any.whl`。如果把两个 ZIP 都解压到下载目录里，再单独收集 wheel，只看名字就无法区分。

| 哪个实验的附件 | 所在位置 | 字节数 | wheel 摘要前 12 位 |
| --- | --- | ---: | --- |
| [第 1514 节](../../docs/zh-cn/course/15-applications/delivering-a-debuggable-assistant.md) | assistant-workbook.zip 的 dist 目录 | 141,089 | 02bd978db6b8 |
| [Lab114](../../docs/zh-cn/labs/multimodal-evidence-assistant.md) | 本地安装包顶层，与扩展 wheel 放在一起 | 140,517 | 0d82e3cc827d |

完整摘要在查找表开头。两份各 64 个成员，有 57 项的路径和内容相同，含 15 个 Python 文件。共同路径中有五项内容不同，分别是两个资产清单、网页入口、METADATA 和 RECORD。另外各有一个 CSS 和一个 JS 文件名称不同。Lab114 随包的 SHA256SUMS.json 也逐项核过。两课应分别使用随包提供的文件和独立环境。本次比较没有重新安装软件或运行模型。

三个 wheel 的 RECORD 都与各自目录逐项对照，查了成员名、字节数及 URL 安全形式的 Base64 SHA-256，RECORD 自身留空。另对两个同名 wheel 分别在内存中等长改变网页入口、移除入口、增加未登记文件，六次均被检查器拒绝，原件复查通过。校验只能检出本次所测的不一致，不能证明来源可信。

## 给读者的说明从哪里来

[生成程序](../../scripts/experiment-notices.py)读取[现用下载摘要](../../docs/public/labs/archive-checksums.txt)和[站点分包清单](../../scripts/pages-downloads.json)。[逐包记录](zip-notices-inventory.json)与[独立核对](zip-notices-audit.json)覆盖 197 个现用包（65,814 个顶层成员）和 20 个历史包（11,240 个顶层成员）。这些是 ZIP 中列出的路径数，包含重复出现的文件。核过 217 个 ZIP 在指定 Git 树中的对象号和本地原件，现用包与[前次整站 HTTP 下载记录](code-review-downloads.json)中的路径、摘要、字节数和成员数逐项相同。本批未增删 ZIP，也未改变独立附件的摘要。

| 查找表所列第一种入口 | 现用包数 | 取证范围 |
| --- | ---: | --- |
| 全书声明 | 158 | 最外层的许可文件与仓库 LICENSE.md 字节相同，包含使用其他文件名保存的副本 |
| 包内 CC 声明 | 23 | 文件不同于仓库根声明，包内有自己的 CC BY-NC-SA 文字，具体范围按原文 |
| 包内 MIT 声明 | 3 | operation-order-v1、revision-ledger-v1、shop-count-v1 的原文指明适用材料和来源保留要求 |
| 说明中列出全书许可 | 5 | Lab114 安装包、Lab134、135、136、200 从 INSTALL、SOURCE-NOTES、SOURCES 或 README 定位 |
| 查来源记录 | 8 | 只定位说明、来源、原件或运行清单。没有按文件名替它们补发许可 |

八份中，Lab133 查成员清单和说明，Lab151、152 查原创边界，Lab156 的两个独立包查清单及[完整项目说明](../../labs/156-reservation-translation/README.md)。CPU 服务记录指向 provenance.json，Lab201 的说明区分例子和论文。Lab34 的[双语配对说明](../../labs/34-data-pipeline/parallel/README.md)写到 CC 的那一句说的是 LeeDL 固定仓库，不能当作整包声明。程序检索这八个包里列出的文本类型，检查常见许可名称及标识。没有把关键字检索当作逐项授权审查。

查找表另列可定位的其他说明，例如 Qwen3 配置许可、Lab110 的三个上游许可文件和 LibriSpeech 录音的随附声明。对照[项目采用的 CC 协议文本](https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.zh-hans)、[MIT 许可原文](https://opensource.org/license/mit)与 [LibriSpeech 发布页](https://www.openslr.org/12/)，保留项目和各项第三方来源的区别。未给包内的说明改写许可。Lab114 的安装包检查不能代替[合成音频原声的再分发核对](huihui-distribution.md)。

## 为什么需要单独的来源说明下载

在四个现用包中，`BOOK-LICENSE.txt` 的字节来自全书 LICENSE.md，其中提到同目录的 THIRD_PARTY_NOTICES.md，但包里没有这个文件。[前一轮的相对链接检查](local-preview-downloads.py)检查 Markdown 和若干常见许可文件名，未把改名后的 BOOK-LICENSE.txt 当成 Markdown。本轮从文件内容和实际相邻路径重新核对。

- [Lab154](../../docs/zh-cn/labs/star-surface.md)的工作流包、[Lab155](../../docs/zh-cn/labs/doorway-world.md)的推理资产与评估两包、[Lab156](../../docs/zh-cn/labs/reservation-translation.md)的完整代码包，现可从各自的说明跳转到补充文件下载。原包仍保留原来的文件集合，离线使用时需将原文另存到解压后的对应目录。
- 另有九个历史包缺这份同目录文件。没有把它们作为新的下载项目列进现用表。其中三份与 Lab158 外层 ZIP 中的便携包摘要相同，外层已附仓库原文，表里提示保留它。
- 内嵌文件按 `.whl`、`.tar.gz`、`.zip` 三类核了 12 件，包括 Lab154 的五个 ZIP、Lab158 的三个 ZIP、三份 wheel 和一个源码包。记录内部的声明路径。没有对任意文件递归推断用途或授权。

## 页面与下载实际检查

初版 `617e66482` 的本地纯文本响应没有标注字符集。两种预览的 Chromium 都选择 GBK，英文文件名能找到，但中文标题和 197 个分隔标识全部识别失败。[修复前实测](zip-notices-before.json)。修订版只给新生成的查找表加 UTF-8 BOM，去掉三个字节后与旧文件完全相同。原始许可、ZIP、原始校验表不变。

[普通预览](zip-notices-normal.json)与[本地分包预览](zip-notices-pages.json)各按 320 像素暗色、1,280 像素亮色检查。从六页逐一键盘进入新小节，合计 24 次，到达后展开和收起同名文件示例。通过下载属性分别保存三份文件，四组共 12 次，落盘文件名与字节均已核对。另以正文链接打开表，两种预览、两种宽度均识别为 UTF-8，中文标题和 197 个标识正确。对应宽度的两版截图摘要相同。查看了桌面和手机模拟的实际画面。打开纯文本时，Chromium 另请求域名根目录的 `/favicon.ico`，两种预览各记录一次 404。项目路径中的 `/llm-from-zero/favicon.svg` 另实取核对通过。

本轮只对七个改动页做两种生产模式的[局部渲染](zip-notices-preview.mjs)。其余 32 个被引用的本地页面路径仅对回原目录和 Markdown 文件，未纳入本次渲染。七页上的 15 对页面和 ZIP 关系逐一查 href，普通版全在站内，分包版 10 对站内、5 对指向预演标签，未访问远端附件。保留现有大分块提醒。新版本通过 644 项自动化测试。另在 `50ef040e1` 的两份全站预览中核有静态链接、含汉字且无 BOM 的指定后缀文本，86 个纯文本响应声明 UTF-8，20 个为 JSON，返回字节均与原件一致。不能把旧版全站结果记成当前七页以外的新版验收。正式冻结时仍需全站构建、传输、来源范围与真实线上检查。

用小节标题、文件名 `shop-count-v1.zip`、短语“两个安装文件同名”各查一次，在两种局部构建的手机和桌面布局中共完成 12 次搜索与跳转。[结果](zip-notices-search-local.json)均把新小节列为首项，只适用于这七页。另在[下一轮全站用例](zip-notices-search-cases.json)追加标题定位，保留此前用例。新版本的整站排名还未验证。

## 维护方式

在仓库根目录运行 `npm run catalog` 和 `python -B -X utf8 scripts/experiment-notices.py`。后者默认不写文件。新增或替换 ZIP 时，需要查实际条目、位置和适用范围，按需更新程序内的位置表和[测试](../../tests/experiment-notices.test.mjs)，再加 `--write` 写三份读者文件并运行 `npm test`。用 `--report` 指定新文件可另存一次逐包核查结果。检查过程中不会导入或运行实验包里的代码。

重跑局部实测需对应的 Git 版本与输入。用 `zip-notices-preview.mjs build MODE WORK` 生成独立预览，再用 `serve MODE WORK PORT`。MODE 分别为 normal 与 pages，端口为 4335、4336。运行[键盘检查](zip-notices-ui.py)时按顺序传入工作目录、模式、端口、Playwright CLI 的 JS 入口。最后对账用[核对脚本](zip-notices-audit.py)，传入本批与前批工作目录，后者须为对应的完整本地预览，并运行在记录的端口。修复前的浏览器证据还需最初输入和当时的浏览器区域设置。
