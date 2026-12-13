# 197 个读者包和整站文件的本地传输

2026-12-13。沿用[第 1102 节修订后](lab58-version.md)的分包预览，网页和实验输入为 `14bc94076f3e185ad1257420d7c8d0f15d26dda0`。记录见[本次回执](lab58-version-transport.json)。本次从现有文件组装临时归档，未重新执行正式构建。

## 三次数文件，为什么数字不同

1. 预览目录本身有 2,760 个文件。服务还会从同一版本的 docs/public 读取 3,483 个文件。合计 6,243 个，800,882,208 字节。只拿目录会漏掉约 326 MB。核对了 [预览清单对应的先前 HTTP 记录](lab58-version-assets-pages.json)和 docs/public 的 4,097 个 Git 对象。这个对象总数还包括 29 个独立附件与 20 个历史包，后两组都不能混进站内文件。
2. 按[正式准备程序](../../publishing/prepare.py)相同的取舍，归档去掉两份合计 42 字节的 .gitignore。其余 6,241 个文件共 800,882,166 字节。先按名字、长度和 SHA-256 得到文件树摘要，再用[同一个打包和回读程序](pages-payload.py)写 tar 并压缩为 298,268,783 字节。校验覆盖每一项和压缩流末尾。
3. 回环服务器传输 29 个独立 ZIP 和 1 个网页包，共 1,036,937,618 字节。其中 738,668,835 字节在独立附件里，不计入网页体积。[解包程序](../../publishing/site_release.py)检查每个附件后，才从下载的归档还原网页。重新打开全部落盘文件后，树摘要仍为 `60c22ddf2eda1a43c0411612e922920eeb9c68723256c986b4ae75bccd989045`。

## 读者实际访问哪些地址

[站点核查](../../publishing/check_site.py)从包内目录和入口提取 745 个地址，在本地分包站点逐件读取。包括 554 个目录页、站点根、3 个元数据文件、1 个搜索入口、181 个搜索分组和 5 个入口资源。再读余下 5,496 个地址，包括 168 个 ZIP、音视频、字体、图、延迟加载的脚本等。两组响应分别共 326,155,672 和 474,726,494 字节，每个地址的长度及摘要都与归档相符。ZIP 总数为 168 + 29。归档外层的 tar.gz 不计入读者实验包。

两个端点用途不同。独立附件和网页归档从临时回环服务器传输，网页地址由预览服务器提供。还原目录另按文件逐一重读。检查音频字节不能解决音频分发权。这里没有实际 GitHub 下载、Actions 执行或线上部署。

## 复核

[本次脚本](preview-transport.py)要求未改动的构建输入和对应前一轮回执，预览目录、固定清单与本地服务需一起保留。它从明确的文件表读取，临时写出的压缩包和还原目录在退出时释放。使用 Python 3.13.7、actionlint 1.7.12，跑过 11 项发布单测和仅保留四个工作流输入的目录检查。磁盘余量检查按此批容量设置，实际还须留出系统运行空间。

```powershell
$work = Join-Path $env:LOCALAPPDATA 'llm-from-zero/previews/lab58-version-20261213'
$env:NO_PROXY = '127.0.0.1,localhost'
python -B -X utf8 research/first-edition-review/preview-transport.py $work lab58-version 4328 (Get-Command actionlint).Source
```

如未启动服务，先在另一终端设置同一 $work 并运行 `node research/first-edition-review/local-book-preview.mjs serve pages $work 4328`。新批次需使用自己的预览清单、检查记录、前缀与端口。脚本仅接受 first-edition-rehearsal。正式发布须回到[发布说明](../../publishing/README.md)，另做完整实体分包与正式标签检查。
