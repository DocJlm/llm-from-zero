# 把相同的画面再送两遍

2026-12-11。[计算与原件核读](../reading/smolvlm-cross-20261211.md)分开记录了两件事。第一个实验让模型真的回答了五组问题，第二个实验只给计分器提交手写点位。

## 六页各在问什么

| 页面 | 读者可核对的量 |
| --- | --- |
| [SmolVLM](../../docs/zh-cn/models/smolvlm.md#positions-per-view) | 开关相同，缩放后长边不同，处理器是否切出局部视图 |
| [训练报告](../../docs/zh-cn/papers/smolvlm.md#location-spellings) | 多出来的 133 项中，除 128 项视觉位置外，还有哪五个编号 |
| [Lab195](../../docs/zh-cn/labs/smolvlm-views.md#same-panorama) | 空桌面重复全景的答案，加进新画面之前能否观察到同样的变化 |
| [Molmo](../../docs/zh-cn/models/molmo-grounding.md#same-card-next-frame) | 交换对象编号以后，点数与坐标集合相同，轨迹终点还能否对上 |
| [Molmo/PixMo](../../docs/zh-cn/papers/molmo-pixmo.md#why-point-first) | 消融增量依赖哪列和哪条基线，两份样本总数能否确定每一档的题数 |
| [Lab194](../../docs/zh-cn/labs/card-points.md#one-more-point) | 两个旧点不动，只多报一个点，最短配对会不会让原本命中的对象落空 |

[补充包](../../docs/public/labs/view-controls/view-controls.zip)保留 39 个成员，共 78,578 字节。[打包程序](view-controls-bundle.py)和[逐项清单](view-controls-bundle.json)只带本书图像、程序、证据与许可资料。模型文件须按版本另备。两个旧包留在原位置。`c6b1552e8` 固定方案，`c6891cdc1` 记录模型输出与计分复核，`887cb9333` 加上网页和补充包。

[单独解压验证](view-controls-replay.py)先查全体成员及摘要，运行两个轻量检查，再从此副本以固定的本地 256M 权重完整重跑 20 次 CPU 生成。两份运行记录逐字节相同。损坏一项输入摘要会报错，已有答案文件会被保留。[重跑结果](view-controls-replay.json)。网页实下载另跑不需要权重的两项检查。20 次为四张原图各五个条件，重放没有增加独立样本数。

## 本地核对

- [普通构建](view-controls-build.json)与 [618 项测试](view-controls-test.json)均通过。构建仍有压缩后超过 500 kB 的提示。站点只在本地预览。
- [站内链接](view-controls-links.json)核 543 个目录页、12,599 条正文内链和 9,753 个页内定位。[正文路径](view-controls-routes.json)有 536 篇和 3,766 条边。180 节课可以走到 102 个模型专题、144 篇带读、109 个实验与资源页。[来源记录](view-controls-sources.json)核渲染后的原文入口，外链响应沿用先前证据。
- [六页新增十二项解答](view-controls-entries.json)逐项核题面顺序。四类正文原稿一共 2,686 个折叠框。其余 30 个不用此形式的页面中，第十六编末课的六项行内题有[单独记录](exercise-entries.md)，仍需分别看 25 个实验、2 个模型专题和 2 篇带读里的问题与作业。没有把每个折叠框都计成一道习题。
- [浏览器步骤](view-controls.js)在 320、390 和 1280 像素下打开和收起新增解答，字号分别设为 16、19、22 像素，共查 108 组布局。第一次截图让表格顶端停在固定导航下面，改为拍摄前留出导航空间。窄屏的大表需要在表内横向移动。两表共八列，逐列检查表头可见范围和遮挡，共 72 项。普通版复看了三种宽度下的表格与左右两端。
- [普通浏览器记录](view-controls-ordinary-browser.json)含四条正文跳转、按标题搜索和从收藏回到第五行解释的段落，三个宽度的纵坐标差都为零。390 像素下从两个实验分别下载并逐项重放。[校验脚本](view-controls.py)另将图表选择器从 32 种起点分别切换到 32 种终点。三个宽度共 3,072 次，都保留了修订后的计数。
- [普通检索](view-controls-index.json)有 182 份索引、9,398 个文档、201,036 个词项。422 个旧查询加 189 个带目标位置的查询，逐个对照完整索引与按需加载的结果。这次加的六项都将目标段落排第一。
- [普通站下载复核](../reader-archive-audit-v1/production-downloads.json)从 278 个来源页核到 173 份 ZIP，逐一核对 HTTP 响应与文件，程序检查了包内 1,014 份 Markdown 或许可文件的 734 个相对引用。此处不覆盖外链或嵌套压缩包。

## 同一版内容的分包预演

[本地分包](view-controls-stage.json)与普通版使用相同的正文、实验和构建文件。页面目录共 6,175 个文件，760,919,888 字节。保留 144 个站内包，另 29 个附件在本地单列。未上传任何文件。[分包检查](view-controls-staged.json)逐页对照图像、20,452 处公式和其中的 4,180 处独立公式，并复查内链、页内定位、来源和附件映射。[180 节课翻页](view-controls-pagers.json)正反各 179 对，跨 16 个编界。

[分包检索](view-controls-pages.json)重新拼合了 182 份索引。按页面地址与锚点核对两版的 3,915,113 条词频记录。611 个查询的命中集合及前 16 名顺序一致。[分包浏览器](view-controls-staged-browser.json)重跑同一批题面、表格、跳转、下载和 3,072 次图表切换。收藏后同一段落恢复的纵坐标差均为零。两版的十二张截图按对应文件逐一比对，散列一致。

本次检查只对上述版本负责。尚待验收的全书项目继续列在[首版清单](../first-edition-remaining-20261021.md)。
