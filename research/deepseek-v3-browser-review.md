# DeepSeek-V3 三页：原文、实验与网站局部验收

日期2026-09-19。范围为历史V3架构案例、原报告带读与Lab14实验页；不是DeepSeek全家族完成，也不是整套首版验收。

## 内容与独立检查

根代理在完成报告v2全部53页文字与图表、固定推理代码阅读后原创三页：`docs/zh-cn/models/deepseek-v3.md`、`papers/deepseek-v3.md`、`labs/deepseek-mechanisms.md`。每页6份练习答案，共18份，作者逐项核算；没有把文件数量或答案容器计数当成质量证明。模型、带读与实验有双向关联及现有数学/资源前置链接。模型目录与实验目录增加真实内容入口，没有注册空的家族页。

read_foundations独立审校了指定三页、Lab14及原始资料的明确子集，实际阅读27页原PDF文字、9页渲染图和记录所列源码范围。反馈中的页码/节号、维护笔记一处错数及手抄SHA、README“单头键更长”、可运行摘录承诺和MTP措辞均已修正。根代理重读p26/27/34并查看p26原图确认数值；未隐去错误过程。详见`reading/deepseek-v3-independent-review.md`。其三个可选教学建议随后也已采纳：embedding短释、下投影及形状、FIM/PSM/warmup/greedy/EMA中文解释。

Lab14正式报告未改写。根代理重跑`deepseek-mechanisms-validate.py`：18组机制检查通过，三种保存输出以独立标量Attention复算，两行路由、MTP位置和KV字节核算通过；CLI默认不写文件，保存新目录成功，已有目录拒绝且旧报告字节不变。无GPU、权重下载、完整网络训练和服务性能测量。

新增`reading/deepseek-pages-validate.py`，5个独立Python块从仓库根目录分别运行通过；einsum阅读摘录改为text，不冒充独立代码。另独立核算8项权重/成本/缓存/路由算术，以及PDF SHA与manifest/笔记一致。最新页面hash与输出在`reading/deepseek-pages-validation.json`。

`plot-deepseek-routing.py`从正式report读取人工构造分数，独立排序与求和核对名单及门权后生成PNG/SVG。图中上半比较原始与修正分数，下半显示从原始分数得到的混合系数；图与caption均明确不是训练负载/能力评测。原图已完整查看，数值和文字无裁切。

## 构建范围

初次生产构建15.20秒，最终14.99秒。两次catalog均为53篇正文、7篇导航，先修DAG/关联ID/本地路径与严格数学渲染构建通过。20组既有JavaScript测试通过。仍有大于500kB的chunk提示，尚未完成整站性能优化。

**53不等于全部已root审校**：此前47篇加本次3篇，逐批局部验收累计50篇。407–409已由协作者完成，但不包含在本批root内容验收中。后续410/411制作也另记。完整首版远未完成，没有公开站点。

## 浏览器实测

使用agent-browser。每次启动preview后先查看首页截图和UI状态：内容749字、两张样式表、width390、无覆盖层。首轮port4175，最终port4176；重建前先关闭旧preview，本轮没有旧dist样式失效问题。

- 实际从首页→模型目录→V3模型页，经正文链接→报告带读→实验页。三页本地关联和读者入口可达。
- 390×844下展开全部18份解答。初次模型页两条展示公式宽347/350、容器342，实验页一条347；已改分行。最终三页KaTeX数量66/10/13、错误0、超宽展示公式0，整页scrollWidth均390。
- 模型路由表可用宽342、内容宽501，tabindex0；实际focus后按ArrowRight，scrollLeft从0变40，页面本身不横向溢出。
- 原图加载naturalWidth1512；点击打开Viewer，八个按钮中文，真实放大后宽386.09375，Escape关闭。手机深色与1280×850桌面图文实际查看。
- Ctrl+K搜索“修正分数”，首项是实验练习4；点击到正确hash，再真实点击summary打开，open=true。搜索、答案与锚点不是仅凭静态HTML判定。
- 最后console/errors均无输出。没有重测所有旧组件、系统剪贴板或跨浏览器兼容。

## 一次自动点击的失败

模型页的“报告带读”链接恰好在手机上分成两行。两次agent-browser元素中心点击都点在两段文本之间的段落空白，URL不变，后一次等待25秒超时。读取`getClientRects`确认：第一段x313/y396/宽51、高21；第二段x24/y427/宽17、高21；包围盒中心命中p而非a。随后按实际第一段文本坐标330/406进行鼠标down/up，成功到papers/deepseek-v3。记录为自动点击定位问题，不把前两次当作导航通过，也没有用修改路由来掩盖它。

## 已实际查看的截图

- deepseek-home.png、deepseek-home-final.png
- deepseek-model-mobile.png
- deepseek-paper-mobile.png：此图仍是模型页，来自上述首次未导航，**不是带读页通过截图**
- deepseek-paper-mobile-top.png、deepseek-lab-mobile-top.png
- deepseek-lab-mobile-figure.png、deepseek-lab-viewer.png
- deepseek-lab-dark-figure.png、deepseek-lab-desktop-figure.png
- deepseek-search-answer.png
- deepseek-lab-formula-final.png、deepseek-model-formula-final.png、deepseek-model-table.png

正式测量报告未覆盖。浏览器已关闭，preview会话77608与43608已分别Ctrl+C结束。继续407–409审校、下一批主线制作及其余一手资料阅读；总goal保持active。
