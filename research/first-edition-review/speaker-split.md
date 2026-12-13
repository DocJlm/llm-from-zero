# 两种分组，十句话与 4,286 条语音

2026-12-13。页面与练习包输入 `995f67a7d9402c65001acadb3f7d0c4c50dfee0f`。从[第 312 节](../../docs/zh-cn/course/03-math-ml/data-splits-and-generalization.md)和[第 1608 节](../../docs/zh-cn/course/16-multimodal/audio-inputs.md#same-two-frames)都可进入 [Lab10 新练习](../../docs/zh-cn/labs/document-splits.md#new-speaker)。[作业来源及取数范围](../reading/leedl-hw2-20261213.md)与[实际分组结果](../manifests/leedl-hw2-20261213.json)分开记录。

| 随机种子 | 分组单位 | 留下哪些人验证 | 训练里也出现过的验证人数 | 验证句数 | 验证帧数 |
| --- | --- | --- | ---: | ---: | ---: |
| 1337 | 语句 | 2、5 | 2 | 2 | 13 |
| 1337 | 人 | 5 | 0 | 3 | 14 |
| 0 | 语句 | 4、5 | 2 | 2 | 11 |
| 0 | 人 | 4 | 0 | 2 | 4 |

图中十句与帧数为原创小例。公开作业另核 4,286 条带标签语音，默认按句分出的 858 句涉及 227 位说话人，全部在训练中出现过。先打乱说话人编号、再按人划分时，留出的 50 人都没在训练中出现。两套划分没有重新训练模型，不能据此推断泛化成绩。

## 下载和图表使用同一份输入

[制作脚本](speaker-split-pack.py)从[读者程序](../../labs/10-evaluation/speaker_split.py)生成两次划分与图表数据。运行 `python -B research/first-edition-review/speaker-split-pack.py` 时会对照两个种子的实际输出和六项离线检查。可选 `--fetch` 通过两个分段请求取回 1,224,721 字节，比对公开作业的汇总结果。[Python 3.12.14](speaker-split-python3.12.14.json)和 [3.13.7](speaker-split-python3.13.7.json)均完成联网复算。没有下载整个上游 ZIP 或验证完整归档入口。

最初的四项压缩包在许可证中引用了一个缺失的文件。加入仓库同版 THIRD_PARTY_NOTICES.md 后生成[五项压缩包](../../docs/public/labs/speaker-split/speaker-split.zip)，10,373 字节。SHA-256 为 `a41788f900a05d9ca195aa1ecbf2deaf2ba0a997e7c2db736c54cdf4da9c9a92`。没有加入上游代码、音频、训练标签或特征文件。

## 在浏览器里如何核对

旧预览 4321 的 320 像素截图暴露了暗色按钮低对比度。原选择器经当前 Vue 编译器得到单独的 .dark，变量被组件自己的浅色值覆盖。修改为祖先类选择器后，编译结果把作用域属性附在组件上。旧预览与旧 ZIP 均排除在以下结果之外。

[浏览器脚本](speaker-split-browser.js)通过 Playwright CLI 访问 4323、4324，分别从数学页和音频页按 Enter 进入练习，也从练习回到音频页。逐页核对到达的标题、可见区域、键盘焦点和客户端导航。每版 320、390、1280 三种宽度各取六次状态，覆盖两种种子与两种划分、恢复原顺序及离页返回。每次检查十句的标签、颜色、短条和帧数，总共 360 个格子。每版下载三份 ZIP，在独立目录解压运行两个种子，与画面和数据文件对照。结果与分组程序共享输入，检查的是显示和传递的一致性。

- 每个状态检查 23 处字色与底色，以及正文 16、19、22 像素下的横向溢出。320 深色最低 5.99∶1，390 和 1280 浅色最低约 5.62∶1。此处只覆盖这件控件及所测状态。
- 每版测试两个新搜索词各三种宽度，检查首项、键盘打开和焦点。320 和 1280 各从收藏与续读页返回练习段落，再取消收藏。[普通版](speaker-split-browser-normal.json) · [分包预览](speaker-split-browser-pages.json) · [逐项比对](speaker-split-browser.py)

分包版首次运行时，浏览器的地址已变，目标标题尚未渲染，脚本提前读取位置失败。改为等页面初始化并等目标标题可见，保留焦点、位置与客户端导航三项断言。两版全部重跑。九对截图逐对比较摘要，一致。实际查看了普通版 320 按句、390 按人，分包预览 320 按人、1280 按句及 390 搜索画面。没有遍历所有设备和辅助技术。

## 本地构建与发布范围

[预览工具](local-book-preview.mjs)使用 VitePress 构建真实页面与索引，启用项目原有分包规则。普通和分包两棵目录都明确标为不可部署。为限制占用，分开的清单把 labs 下的 PNG、JSON、TXT 和不小于 1 MiB 的 ZIP 映射到固定版本的本地资源。请求时检查对应 Git 对象，ZIP 再查 SHA-256。另用[独立 HTTP 检查](local-preview-assets.py)遍历映射文件。站点目录里的实体文件、按请求提供的文件和将来独立发布的附件分开统计。

| 本地预览 | 目录内实际文件 | 通过清单读取 | 两者合计字节 | 本地 ZIP 链接 | ZIP 内核对的相对引用 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 普通 4323 | 2,775 | [3,520](speaker-split-assets-normal.json) | 1,607,792,181 | [197](speaker-split-downloads.json) | 825 |
| 分包 4324 | 2,763 | [3,483](speaker-split-assets-pages.json) | 800,812,363 | [168](speaker-split-pages-downloads.json) | 561 |

- [归档核对](local-preview-downloads.py)从页面读取站内 ZIP 链接，逐件下载、核对字节和成员 CRC，再定位 Markdown 与许可文本中的相对文件链接。普通版读取 1,126 份文档，分包版 848 份。两个报告的缺失列表都为空。
- [交叉核对](speaker-split-check.py)确认 29 件附件的预演地址、对应来源页面集合和普通版完全相符。它们与 20 个历史包都排除在分包目录及映射清单之外，原 49 个本地路径逐个用 HEAD 检查，均返回 404。没有请求拟发布的远程下载。
- [索引](speaker-split-index.json)核对 554 页和站点地图 555 个地址，去除新增两标题后其余 9,512 个标题的层次摘要与此前相同。20,717 个 KaTeX 节点中有 4,193 个行间公式。逐页 TeX 序列未变。另对 13,098 处站内正文链接核目标，其中 10,198 处带片段，没有未定位的目标。没有据此宣称外站仍有效。
- [搜索结果](speaker-split-search.json)覆盖两版各 728 次查询，命中集合和前 16 位次序相同，16,134 处分值有小差异，最大绝对差约为 9.1 × 10⁻¹²。两个新增标题各自排在对应查询的第一位。原有三个空结果用例保持为空。
- [汇总记录](speaker-split-checked.json)绑定运行文件、输入摘要和 637 项通过的测试。构建仍有分块大于 500 kB 的提示。当前检查未走完整发布传输路径。上一轮归档回读覆盖的是当时的 196 个包，发布前要按最终输入另核完整文件树、独立附件、实际归档和线上访问。

### 复查入口

本次预览根目录为本机项目缓存下的 `speaker-split-20261213`。本地预览无需上传。复现时使用包含本文与检查脚本的干净检出，先核对网页和实验输入没有变化，再用本次检出的真实提交号生成新报告。下例用 PowerShell 7，工作目录为仓库根，运行两个 serve 时分别开终端。

~~~powershell
$work = "tmp/speaker-split-recheck"
$reference = "995f67a7d9402c65001acadb3f7d0c4c50dfee0f"
$rev = git rev-parse HEAD
git diff --exit-code $reference $rev -- docs scripts labs package.json package-lock.json preview.config.mjs
if ($LASTEXITCODE) { throw '页面输入已变，请核对版本' }
$qa = "research/first-edition-review"
New-Item -ItemType Directory -Path $work -ErrorAction Stop
npm.cmd test *> "$work/test.log"
if ($LASTEXITCODE) { throw '测试未通过' }
node --max-old-space-size=11264 "$qa/local-book-preview.mjs" build normal $work $rev
node --max-old-space-size=11264 "$qa/local-book-preview.mjs" build pages $work $rev
node "$qa/speaker-split-index.mjs" $work
node "$qa/local-preview-search.mjs" $work speaker-split
node "$qa/local-book-preview.mjs" serve normal $work 4323
node "$qa/local-book-preview.mjs" serve pages $work 4324
~~~

索引与后续检查会写同名报告。重跑前保留原始报告。复查时检查脚本使用本文所在的后续维护版本，页面、公开资源和实验输入仍应与上述提交一致。脚本通过 Git 检查构建输入。浏览器驱动需要本机 Playwright CLI，参数 `$cli` 为其 JavaScript 入口的绝对路径。

~~~powershell
$work = (Resolve-Path -LiteralPath $work).Path
$env:NO_PROXY = 'localhost,127.0.0.1'
foreach ($kind in 'normal','pages') {
    $port = if ($kind -eq 'normal') {4323} else {4324}
    $out = if ($kind -eq 'normal') {'downloads'} else {'pages-downloads'}
    python -B -X utf8 "$qa/speaker-split-browser.py" $kind $cli $work $port
    python -B -X utf8 "$qa/local-preview-downloads.py" "$work/$kind" $port "$qa/speaker-split-$out.json"
    python -B -X utf8 "$qa/local-preview-assets.py" $work $kind $port "$qa/speaker-split-assets-$kind.json"
}
python -B -X utf8 "$qa/speaker-split-check.py" $work
~~~
