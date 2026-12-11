# 互动例子打开后，刚跳到的标题去了哪里

[上一轮](study-routes.md)留下了三处定位失败。`4fcdd6a35` 只改了[阅读进度组件](../../docs/.vitepress/theme/components/ReadingProgress.vue)，课程、实验与下载包保持原样。

## 复现办法

从[算结构预算](../../docs/zh-cn/course/09-modern-architectures/architecture-budgets.md)用回车打开“另一张尺寸表”。目标在[混元 HY3 带读](../../docs/zh-cn/papers/hunyuan-hy3.md)第三节，前一节有一个按需加载的互动例子。再从[优势与基线](../../docs/zh-cn/course/11-reinforcement/baselines-values-advantages.md)打开“结束和截断的实验”，目标在 [SAO 实验](../../docs/zh-cn/labs/sao-credit.md)第三节。

[浏览器检查](heading-return-delay.js)暂缓返回这两个例子的脚本，等路由已给标题焦点，再做三种操作。第一种只等，第二种向下滚动，第三种按 PageDown。随后放行各自的脚本，等组件出现后再量一次。起点、放行前、放行后的屏幕位置与滚动量分别保存。测量用的是模拟的 320 × 900 像素窗口。负数表示标题已经移到视口上方。

[旧版记录](heading-return-before-delay.json)中，等待时两个标题都从顶部下方 124 像素起步，先后落在 1838、1923 像素。标题仍持有焦点，页面滚动量没有变。若读者已主动向下翻页，正确行为是保留新的位置。

## 修复范围

沿用进度组件原有的三秒观察期限。带页内定位的跨页访问，只有地址中的编号与仍持有焦点的正文标题相符时，才跟随正文高度变化修正位置。标题已移出原来的位置时，以约 128 像素为参考。切页、切换定位、移走焦点或开始用键盘、滚轮、触摸、指针操作后停止追踪。普通续读仍按原段落与段内位置处理。三秒后才发生的布局变化和任意设备字体组合不在本次保证范围。

## 复查结果

[修复后的普通版](heading-return-ordinary-delay.json)和[分包版](heading-return-staged-delay.json)在上面的延迟加载测试中得到相同位置。

| 动作 | 加载前的标题位置 | HY3 加载后 | SAO 加载后 |
| --- | ---: | ---: | ---: |
| 等待 | 124 | 125 | 124 |
| 向下滚动 | −301 | −300 | −301 |
| 按 PageDown | −663 | −662 | −663 |

[普通版全部键盘跳转](heading-return-jumps.json)按[段落清单](study-routes-passages.json)顺序，逐条聚焦链接、按回车，等待目标二级标题、字体和短暂布局变化。全量使用深色 320 × 900 视口。208 条都到达指定地址，标题可见，没有页面横向超宽。原来错位的三处在常规加载下都停在 128 像素。该次全量检查只覆盖本轮新加的链接。

[普通版抽样](heading-return-ordinary-browser.json)和[分包抽样](heading-return-staged-browser.json)各用 320、390、1280 三种宽度，从主课、带读、实验和模型专题选六个入口，分别做 18 次跳转和返回，交替使用鼠标和回车。另将所有新增段落放入真实文章容器，320 像素视口正文宽 272 像素，16、19、22 像素字号下均未测到横向溢出。

[窄屏普通版](heading-return-ordinary-width.json)和[窄屏分包版](heading-return-staged-width.json)用已有的[折叠检查](record-weights-layout.js)和[行内公式检查](record-weights-math.js)重新测量 538 页的静态内容片段。22 像素字号下，3044 个折叠项和 6818 个含行内公式的段落未测到超宽。每页计数与[上次逐页记录](record-weights-ordinary-width.json)相同。此项没有穷举交互控件状态，也不代表真机检查。

抽样时“拆开一行”小节的[截图对照](heading-return-pixels.json)在 320、390 像素宽度下逐字节相同，1280 像素宽度下有 428 个像素不同，限于 r004 按钮的边框。截图没有作为全站像素相同的证明。[普通版续读](heading-return-ordinary-positions.json)和[分包续读](heading-return-staged-positions.json)各在 360、1280 两种宽度下收藏四页，再从阅读记录和带不同查询参数的地址重开。每版 16 次返回均落在同一段落，测得的参考位置误差为零。

## 同一组结果能不能叫顺序相同

[第一次核对](heading-return-initial-rank.json)要求 660 个查询的前 16 名地址按位相同。`Kimi` 没有通过。保留两版索引与初次核查摘要，未重新挑一对恰好同序的构建。

| 带读 | 普通版名次 | 普通版分数 | 分包版名次 | 分包版分数 |
| --- | ---: | ---: | ---: | ---: |
| Kimi K2 | 4 | 40.25817912414963 | 5 | 40.25817912414965 |
| Kimi Linear | 5 | 40.25817912414963 | 4 | 40.25817912414965 |

逐版本看，两篇分数完全相同。跨版本看，同一篇的分数末位有差异。按位一致的查询是 659 个，前 16 名集合一致的查询是 660 个。没有给用户端添加第二排序键，仍可能见到同分项换位。

[补充检查](heading-return-ties.mjs)重新读取两版索引，核分组摘要和原始检索结果摘要。若两个位置发生交换，两条结果在普通版要精确同分，在分包版也要精确同分。还要求前 16 名成员完全相同。五个反例分别覆盖普通版有细小分差、分包版有分差、同分但跨越截点、缺失和重复。按这项规则重跑分包检查，另列[次序差异](heading-return-ties.json)。这个判据只用于本轮复核，原来逐位相同的要求仍单独报告。

[普通版检索](heading-return-index.json)和[分包检索](heading-return-pages.json)都含 9456 个文档片段和 202391 个词项。按地址和锚点配对，逐项核对 3961948 条词频记录。六个新查询都把指定小节排在第一。

## 交付前的其他检查

[汇总](heading-return-verified.json)绑定[普通版](heading-return-build.json)、[本地分包](heading-return-stage.json)和[618 项测试](heading-return-test.json)。两个构建都提示有压缩后超过 500 kB 的文件。[分包核查](heading-return-staged.json)含 20580 处公式和 184 个 ZIP，其中 155 个留在站内，29 个另作附件，均无上传。[双向翻页](heading-return-pagers.json)覆盖 180 节课、16 个编界，前后各 179 次。另核[正文与小节](heading-return-links.json)、[300 处代码入口](heading-return-code.json)、[折叠练习](heading-return-entries.json)及[原文入口](heading-return-sources.json)。原文地址沿用已有版本和访问记录，此次核对网页是否仍指向它们。

用 `python -B -X utf8 research/first-edition-review/study-routes-verify.py` 核两批已存记录。重跑网页检查时，设置 `LLM_BOOK_REVIEW_DIR` 为独立的临时根目录，普通版放在 `normal` 中，`heading-return.py` 的普通检查和浏览器检查分别使用 `ordinary` 与 `browser <CLI路径>`，预览端口 4273。`heading-return.py stage` 为分包生成独立目录，`site-notices-serve.py staged <CLI路径> --review heading-return --folder <分包目录>` 临时占用 4268。全量回车检查用 `study-routes-jumps.py <CLI路径> heading-return`。分包服务器仍在运行时，可用 `heading-return-width.py <CLI路径> staged` 核窄屏，普通版对应 `ordinary`。按本次冻结输入和所记录的构建环境分别复查，不能把本地预演当成线上验证。
