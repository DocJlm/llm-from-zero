# 下载的 ZIP 怎样和书里的那份对上

打开资源页的[下载后核对方法](../../docs/zh-cn/resources/index.md#check-lab-zip)，可按文件名在[校验总表](../../docs/public/labs/archive-checksums.txt)找到 64 位十六进制摘要及完整相对路径。目录生成程序实际读每个现用 ZIP 的字节。单独分发的附件也列入表内，分包清单里的 20 个历史包跳过。按各包同目录中名称含 sum 或 sha256 的文件查找，64/189 个包可从这些文件中找到完整摘要。这一计数未搜索其他文档。[生成程序](../../scripts/build-zip-checksums.mjs) · [同名文件及等长修改回归](../../tests/zip-checksums.test.mjs)

## 跟读者一起算一遍

在两版资源页上用键盘打开纯文本总表，逐项检查取件卡那一行，然后通过资源页进入实验并下载。320 与 1280 像素各走两版；390 像素、像素比 3 的 Chromium 移动触屏模拟另在两版实际点按。模拟上下文报告一个触点、粗指针，视口宽 390。未使用实体手机。

同一台 Windows 上实际调用 PowerShell 的 Get-FileHash、Git for Windows 的 GNU sha256sum 和 Perl shasum。两份下载均为 2,680,576 字节，三种工具算出同一摘要。换成长度相同、只改变首字节的副本，三种工具均给出相同的另一摘要。改名保留原摘要。另将 45 个成员逐件原样存入新的 ZIP，解压后的每一项都相同，整包摘要改变。macOS、Linux 原生环境留待分别复核。[操作与原始结果](zip-checksums-commands.json) · [命令检查](zip-checksums-commands.py) · [浏览器脚本](zip-checksums-reader.js)

## 页面实际送出哪份文件

网页输入 `fe3abf754e7698152123a542a04442ae7f0532cd`，普通构建及本地 Pages 预演各核 548 页、12,978 处本地正文链接。普通站实取 189 个 ZIP，核对 808 处包内相对文件引用；两个站的校验文本逐字节相同，189 行均和独立下载记录一致。619 项测试通过，构建日志有分块体积提示。676 个实际搜索查询在两版的命中集合和前 16 名均相同，两种校验问题的搜索写法均直达资源页的核对小节。[普通构建](zip-checksums-build.json) · [测试](zip-checksums-test.json) · [分包构建](zip-checksums-stage.json) · [搜索](zip-checksums-search.json) · [公共资源](zip-checksums-assets.json)

两版的全体正文中有 402 个 ZIP 链接。其中 340 个在分包内继续从站点下载，62 个改指 29 件 Release 附件。从目录通过 Vue 客户端进入 50 篇含附件的正文，核对了每处链接和文字。每种附件各下载一次，15 次回车、14 次点击。保存文件合计 738,664,716 字节，全部与该版总表相符。浏览器接管准确的项目附件 URL，用回环地址提供分包的真实文件。公开托管的匿名访问和重定向仍需在发布时实测。[页面、链接及逐件下载摘要](zip-checksums-release.json) · [普通版下载](zip-checksums-downloads.json) · [两版汇总](zip-checksums-verified.json) · [前一网页版本的独立核查](release-downloads.md)

## 在已有预览上复核

使用与分包清单对应的站点目录，以及项目配置所用的 Playwright CLI。普通版、本地分包分别监听 4294、4295 时，可用以下命令重复附件点击。将两个尖括号参数换为本机路径，最后一个参数可给新记录另取文件名。

~~~text
python -B -X utf8 research/first-edition-review/release-downloads.py "<含 manifest.json 的分包目录>" "<playwright-cli.js 的完整路径>" --port 4295 --evidence-prefix zip-checksums --out my-release-downloads.json
~~~

资源页的读者操作另由[浏览器与命令检查](zip-checksums-commands.py)执行。生产构建和本地分包、清单的交叉核对见[构建与验收程序](zip-checksums-review.py)。重做其他版本时须使用该版本的成品目录和下载清单。
