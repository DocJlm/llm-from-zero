# 2026-12-11 让读者从三个实验看见中间一步

在 [Lab126](../../docs/zh-cn/labs/glm-blank-infilling.md#leak-by-layer) 改一个未来输入，在 [Lab127](../../docs/zh-cn/labs/glm130b-gradient-shrink.md#word-update) 看同一张词表的梯度与参数改变量，在 [Lab128](../../docs/zh-cn/labs/chatglm-context-budget.md#three-outputs) 分开数已选出的符号与已送回的符号。三篇各加四题。[原始 GLM](../../docs/zh-cn/papers/glm.md)、[GLM-130B](../../docs/zh-cn/papers/glm130b.md)、[ChatGLM](../../docs/zh-cn/papers/chatglm.md) 的带读分别回到对应的操作位置。

## 实验到网页

[固定输入和实跑范围](../reading/glm-windows-20261211.md)分开写明原程序、15 条短程训练、双进程检查和两层缓存续接。三个实验均没有使用真实发布权重。[提取程序](../../labs/126-glm-blank-infilling/short_cpu/read_runs.py)先按各自的输入和实验结果核查每一步的计数与数值关系。[打包程序](glm-windows-bundle.py)取其返回值构造[网页读数](glm-windows-data.json)。[控件](../../docs/.vitepress/theme/components/GlmWindows.vue)绘出未舍入值的相对长度，显示数字另行保留小数。

[16 个成员的补充包](glm-windows-bundle.json)共 91,951 字节，含计划、协议、程序、输出和许可说明。[解压复查](glm-windows-replay.py)在空目录重开解释器，实际重跑三个实验并比较全部输出字节。输入摘要、恢复身份、非法覆盖的检查和结果见[重放记录](glm-windows-replay.json)。站内三处入口另在 390 像素宽度下载，核摘要和包内成员，按三组种子与步号读回结果。

## 浏览器的逐项检查

[检查程序](glm-windows.py)与[读者操作](glm-windows.js)均在[普通站](glm-windows-ordinary-browser.json)和[本地分包](glm-windows-staged-browser.json)上运行。两版都在 320 像素暗色、390 和 1280 像素浅色下各走一遍。每个控件试 16、19、22 像素三档字号，默认布局未检出横向溢出。每种宽度另逐项检查下表。

| 位置 | 每种宽度检查量 | 对照 |
| --- | ---: | --- |
| 未来输入 | 3 个种子 × 2 种规则 | 四层的变化、条长和未读到后续输入时的零值 |
| 词表更新 | 3 个种子 × 8 步 × 4 个指标 | 三组读数、条长、相对比例、当前目标个数 |
| 续接 | 4 种提示与组数 × 3 步 | 已生成编号、未出现的占位符、已回送的个数、缓存长度与字节 |

每种宽度用键盘打开并收起十二个题解，点击五条正文跳转。从搜索进入第三个练习，收藏后从书架返回同一段落，纵坐标差都为零。查看了开发版大字号和普通站的代表截图。没有脚本捕获的运行错误与水合不匹配。

[像素比较](glm-windows-pixels.py)和[结果](glm-windows-pixels.json)显示 12 对截图中 11 对逐字节一致。桌面更新图中的一个像素绿色通道相差 1，坐标为 (94, 200)。两张原图均已查看，读数和布局一致。

## 全站对照

[618 项自动测试](glm-windows-test.json)、[普通构建](glm-windows-build.json)和[本地预演](glm-windows-stage.json)使用提交 `94252cdd7` 的输入。两次都提示个别文件压缩后超过 500 kB。分包得到 6,177 个站点文件，共 761,521,589 字节。站内 148 个 ZIP，29 个单列附件。未上传。

[入口图](glm-windows-routes.json)有 536 篇正文、3,774 条连接，无失联页。[目录与正文](glm-windows-links.json)有 543 个目录页、12,643 条本地正文链接和 9,796 个页内定位。[原文入口](glm-windows-sources.json)对照本次渲染的位置，没有代替外站时效核验。[手写折叠框清单](glm-windows-entries.json)共 2,731 个。没有这类标记的 21 页里有 20 个实验页、1 节已单独核过的多模态课。另在[五份实验包](glm-five-downloads.json)发现 Lab130 至 132 需要加强输出保护，读者默认命令得到与存档相同的结果。

[普通站下载](../reader-archive-audit-v1/production-downloads.json)从 279 个页面取得 177 个 ZIP，并查 1,025 个文档或许可文件里的 738 条相对引用。[分包检查](glm-windows-staged.json)另比对图片、20,514 处公式和其中 4,181 处独立公式、正文链接和下载地址。[180 节课的翻页](glm-windows-pagers.json)前后各 179 对，跨 16 个编界。

[普通检索](glm-windows-index.json)分为 182 份，[预演检索](glm-windows-pages.json)分为 179 份。分包的文档编号与分布会变化。按页面和锚点重排后，9,416 份检索文档、201,370 个词项和 3,927,068 条词频记录全部一致。629 个查询的命中集合和前 16 名均相同，新增三项均把目标段落放在第一位。[首版剩余项](../first-edition-remaining-20261021.md)另列。
