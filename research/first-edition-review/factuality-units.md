# 两种计数和三个多模态实验的读者复核

2026-12-11。正文与组件以 `e6617ddf2` 为准。[普通构建](factuality-units-build.json)和[分包预演](factuality-units-stage.json)都能对回相同的源码树。两次都有压缩后超过 500 kB 的文件提示。[618 项测试](factuality-units-test.json)通过，无跳过。[预演结果](factuality-units-staged.json)留在本地，未上传，没有把私有备份当成首版验收。

## 哪些可以实际重做

- [家族专题](../../docs/zh-cn/models/gpt6-factuality.md)、[系统卡带读](../../docs/zh-cn/papers/gpt62-system-cards.md)和 [Lab197](../../docs/zh-cn/labs/factuality-units.md)分别练习改变每份断言数、改变两份名单交集、改判四张卡片。来源是[较早两份系统卡的局部复核](../reading/gpt6-comparison-20261211.md)与[11 月两份卡的选读](../reading/gpt62-factuality-20261211.md)。只复算显示值和构造例子。没有逐题原测量，也没有运行 GPT 模型。多 GPU 部分是设计。
- [离线包](../../docs/public/labs/factuality-units/factuality-units.zip)由[打包及核查程序](factuality-units-bundle.py)生成，含五个成员。[清单](factuality-units-bundle.json)逐件核对摘要。解压到含中文与空格的新目录，在 32 位 Python 3.12.4、64 位 3.13.7 分别核 [9 条正常命令和 9 条拒绝路径](factuality-units-guard.json)。每份取“未判完”“没有可核断言”或一条、四条断言的各种错数，共九种状态。四份逐一组合得到 6561 种，逐格展开后独立核两个错误率、覆盖率与逐份平均。另由实际分配对回 270 对可行长度。
- [Lab112](../../docs/zh-cn/labs/video-generation.md#frame-counts)、[Lab113](../../docs/zh-cn/labs/unified-multimodal.md#same-tally)和 [Lab114](../../docs/zh-cn/labs/multimodal-evidence-assistant.md#quote-boundary)接入[从原始输出重新分组](../reading/multimodal-units-20261211.md)的三个练习。[复跑程序](factuality-units-drills.py)从正文直接提取两段 Python 和四条命令，使用相应 ZIP 的独立副本。[两个解释器的输出一致](factuality-units-drills.json)。定位失败按三条规则分组，两次 152 题答对的交集是 96，转写“6除以9”后还有两个关键字符。没有添加语音、改变听核范围或撤销分发限制。

## 网页和目录

[操作脚本](factuality-units.js)在 320、390、1280 像素宽度检查三页，分别走过 6、3、11 个状态，在 16、19、22 像素正文字号检查宽度。初版的滑块随浏览器默认外边距超出内容栏 2 像素。组件限定输入控件外边距为零后，重新测试并构建两个版本。六页共 18 道新增自检题，每种宽度逐题用键盘开合，并从搜索框跳转到六处新小节。390 像素下实际下载 Lab197 包并从下载副本重跑。已查看[普通版](factuality-units-ordinary-browser.json)九张组件截图，和[分包版](factuality-units-staged-browser.json)逐张核摘要。这里是浏览器视口模拟。

[阅读位置检查](factuality-units-positions.js)使用单独的临时浏览器。在 360 和 1280 像素下对六页分别收藏，从阅读页核收藏后移除，再从最近阅读和带参数的文章地址两次返回同一段落。核对文字、标题与距视口顶部 128 像素处的段内位置。[普通版](factuality-units-ordinary-positions.json)和[分包版](factuality-units-staged-positions.json)各 24 次返回，实测最大位置偏差均为 0 像素。

[核验程序](factuality-units.py)逐项检查旧目录未改，新增一篇专题、一篇带读和一篇实验。[来源入口](factuality-units-sources.json)含 103 篇专题的 428 处来源、414 个地址，以及 145 张带读卡、143 个原始地址。本轮四个新站外入口实际取回，其余沿用原访问记录，重查两套构建里的链接。[源码检查](factuality-units-code.py)对回 Git 的文件或目录对象，两套构建均核 [300 个源码入口](factuality-units-code.json)，对应 192 个目标。未当作外部匿名访问实测。

[课程关系](factuality-units-routes.json)核 3807 条。[本地链接](factuality-units-links.json)核 546 页的 12723 处正文目标、9855 个页内定位。分包版核到 20560 处公式。[180 节主线翻页](factuality-units-pagers.json)前后各 179 次，经过 16 个编界。[手写折叠项](factuality-units-entries.json)共 2793 处，另有两篇实验与第十六编末课采用其他交付形式。折叠项数不等于习题数。

[普通搜索](factuality-units-index.json)与[分包搜索](factuality-units-pages.json)各 183 份，9452 个检索文档、201918 个词项，核 3946612 条词频记录。650 个查询的命中集合及前十六名一致，六个新增小节均为各自查询第一名。[普通预览的 ZIP](../reader-archive-audit-v1/production-downloads.json)按 HTML 中的链接实际读取 184 个，核对源文件、构建与 HTTP 字节及顶层成员完整性。包内 1063 份 Markdown 和许可文档中的 768 条相对路径均有对应目标。分包对照 155 个站内包与 29 个拆出附件，未执行远程发布。其余见[首版剩余清单](../first-edition-remaining-20261021.md)。
