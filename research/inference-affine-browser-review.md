# 1306 仿射量化章浏览器验收

2026-09-21，独立检查者 `/root/quantization_affine_source`。按 agent-browser 与 agent-browser-verify skill执行；浏览器独立session为 `llm0-affine-qa`，新预览端口4282，不使用旧4280/4281。预览进程首次session为56225。未重建网站、运行Lab或改正文/全局组件。

最终页面在390×844与1440×1000的本轮限定验收通过。原始命令/输出保存在 `research/inference-affine-browser.json`，辅助脚本仅封装CLI记录与DOM检查，不导入实验。初查与旧缓存失败保留，不与最终结果混算。

## 已完成的初查

预览启动后，先立即打开1306、snapshot、errors和截图，再做其他工作。页面有实际标题/正文/侧栏，没有空白页或错误覆盖层；启动截图已实际查看。初次长snapshot在工具展示中截断，不把截断部分当成完整视觉检查。

初查390×844与1440×1000均渲染101个KaTeX公式、7个details（1个继续推导、6个练习答案）、4个代码块与4个复制按钮。所有公式在展开后有非零尺寸，无KaTeX错误、未渲染美元符段落、坏图片或Vite错误覆盖层。页面scrollWidth分别为390和1440，没有全页横向溢出。

每宽度将details复位关闭后，逐一调用页面原生`summary.click()`，记录打开状态与非零高度；7项均打开。这里真实触发原生summary切换，没有直接把open=true算作点击证据。最初通用检查脚本直接展开details只用于全公式测量，与后来的交互检查分开记录。

手机初查7个display公式宽于342px，分别为：一般s/z定义514px、五数s/z结果435px、对称q范围与scale437px、W矩阵与y400px、还原W_tensor355px、两输出并列360px、大矩阵载荷368px。它们被公式自身容器约束，因此未撑宽整页，但仍建议主动分行。初查JSON保留，已报告root进行局部正式页修订。

## 实际UI交互

- **表格横滑：** 手机首表容器342px、内容1001px，聚焦该可滚动表格后，实际发送3次ArrowRight，scrollLeft由0到120，整页仍390px；截图已实际查看。没有用直接改scrollLeft冒充键盘滚动。
- **代码复制：** CLI实际点击Python代码块的复制按钮，随后DOM记录对应按钮class为`copy copied`。截图已查看，但按钮反馈可能在截图时已消退；是否成功读取剪贴板内容没有验证，结论仅到按钮交互反馈。
- **章节跳转：** 只打开1305的footer/pager，实际点击“下一节 把一个数存成4位，究竟怎样还原”，到达1306并读取正确H1。没有重新验收1305正文或旧章节。
- **本地全文搜索：** 在真实搜索框输入“把一个数存成4位”，结果含1306主标题和章节命中；实际点击主标题结果后到达1306。搜索结果截图已实际查看。
- 本轮不复测未改动的收藏/进度组件，也不改localStorage来制造交互状态。

## 原始失败与恢复

1. 初次pager命令在PowerShell中将未加引号的`@e411`当成特殊语法处理，CLI报告Missing arguments，实际仍停1305。这次失败及后续H1证据均保留。重新snapshot后使用加引号的`'@e1027'`实际点击成功，另存正确到达证据。
2. 搜索填入后立刻snapshot只捕捉到输入框，结果尚未渲染；随后的真实截图已显示结果，再取新snapshot得到完整命中，才点击结果。没有把最初空结果快照当搜索失败，也未用直接URL打开冒充命中点击。
3. 初始7处公式超宽作为待修记录保留，不能用桌面不超宽证明手机排版通过。
4. root修订并重建后，4282新打开仍返回旧的7处未分行公式；JSON中`final-mobile-*`事件及`inference-affine-mobile-final.png`因此是一次旧缓存复查，文件名中的final不代表最终验收。按root授权另起4283预览（session14240），立即open/snapshot/errors/screenshot后，再测量得到新分行版本。
5. 一次把较复杂的箭头函数直接传给CLI eval，报`Invalid left-hand side in assignment`，未改变页面。错误事件`rebuilt-formula-index`保留；改用保存的JS文件经stdin传入后成功，`rebuilt-formula-index-corrected`保存完整21个display公式及尺寸。此错误是自动化命令问题，不是页面脚本异常。

## 最终分行复核

最终正式源文件：`docs/zh-cn/course/13-inference-deployment/affine-quantization.md`，31,483 bytes，SHA256 `651cf7bb6a5cd663b2a599aabfec3af8b4310f485882ee5304e2d014f601977b`，本次实际读取文件身份。root提供最终重建41.12s、exit0，本人未另跑构建。

最终验收URL在4283，分别记录`rebuilt-mobile-measure-4283`与`rebuilt-desktop-measure-4283`：

| 检查 | 390×844 | 1440×1000 |
|---|---:|---:|
| 全页scrollWidth | 390 | 1440 |
| 全部KaTeX公式 | 101 | 101 |
| display公式超自身容器 | 0 | 0 |
| 零尺寸公式 / KaTeX错误 | 0 / 0 | 0 / 0 |
| details原生点击打开 | 7/7 | 7/7 |
| 其中练习答案 | 6 | 6 |
| 代码块 / 复制按钮 | 4 / 4 | 4 / 4 |
| 坏图片、未渲染美元符段落、覆盖层 | 无 | 无 |

手机21个display公式逐项保存了annotation与宽度，包括分行后的s/z、对称码范围、W矩阵、还原矩阵、两输出和大矩阵字节账。关键分行截图（scale-formula、matrix、budget）均实际查看，数字、分数和下标没有截断；手机练习5展开截图也已查看。桌面最终测量无新超宽或零尺寸问题。

本轮保存并实际查看全部13张`research/screenshots/inference-affine-*.png`：start、mobile-initial、desktop-initial、desktop-copy、search、mobile-table-scroll、mobile-final（旧缓存）、mobile-rebuilt、mobile-scale-formula、mobile-matrix、mobile-budget、mobile-exercise、desktop-exercise。最后一张虽然文件名为desktop-exercise，实际由于视口改变及details复位后的滚动位置显示的是章节末尾来源与pager；不把它声称为桌面练习答案视觉截图。桌面7项答案打开及非零尺寸由实际原生点击/DOM记录证明。

本轮结束已执行`agent-browser --session llm0-affine-qa close`，返回Browser closed；JSON保留关闭事件。预览4282是旧缓存进程，4283是最终预览；没有发布公开站点。该验收只支持1306新增内容及与1305的一次必要跳转，不代表整书首版已验收。
