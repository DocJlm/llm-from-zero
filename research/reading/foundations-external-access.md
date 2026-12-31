# 基础组外部入口核查

## 2026-12-31 七份未取得的外部材料按已确认的首版范围处理

用户确认，找不到的这批外站原件可以略过。本次仅对下列七个外站原件应用这项调整。它们保留“未取得、未通读”的原始状态，不计入通读数，不作为首版发布的前置条件。仓库内的相关教程、配套练习和本书采用的材料仍逐份核查。

- [六个 Hydro 链接](foundations-hydro-20261213.json)分别对应[课表](https://datawhalechina.github.io/learn-python-the-smart-way-v2/Schedule/schedule/)第一至六章。课程页说明进入作业域有成员要求。[当期学习规则](https://datawhalechina.github.io/learn-python-the-smart-way-v2/Schedule/team_learning/)中安装环节免编程作业，不能据此扣掉后面六章中的一章。没有注册、入域或认领作业。没有把学习者笔记写成原题。
- [第十份课堂 Colab](https://colab.research.google.com/drive/1BcYS4bAInDCTo4Ilsc6w4o_SEoFTuHSO?usp=sharing)保留原始文件号。[已读讲义和留存文件](leedl-axis-20261227.md)按实际版本与范围记录，不替代课堂文件。书中的例子不引用未取得的内容。

此前各日的余项是当时的状态。若以后原件另行提供，可再核指定版本的差异。

## 2026-12-31 课表调试原文已读，仍缺七份外站原件

指定的 [CSDN 调试文章](https://blog.csdn.net/limafang/article/details/133146469)已从原地址取得并通读，包含代码、输出、命令表及 16 张教学图。见[逐节阅读和两版对照](p2s-csdn-20261231.md)与[来源清单](../manifests/p2s-csdn-20261231.json)。与此前读过的讲者博客合并计一次，不增加第二套教程。没有据此确认课程视频所用的版本。

余项为[六组 Hydro 课表作业](foundations-hydro-20261213.json)和 [HW10 课堂 Colab](https://colab.research.google.com/drive/1BcYS4bAInDCTo4Ilsc6w4o_SEoFTuHSO?usp=sharing)。本次网页访问没有返回这七份正文，按原地址分别做公开页面抽取也未返回内容。用课堂文件号向已连接的 Drive 查询元数据，收到 404 notFound。这只说明本次未取得。[课程站的作业讲义和同题副本](leedl-axis-20261227.md)保留原范围。以下按当时状态保留，各日期的“八份”不再表示当前余项。

## Mo 课程目录能证明是同一批作业吗

2026-12-31。重新核对固定版 [README 第 10 行](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/README.md#L10)和[课表第 7 至 12 行](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/docs/Schedule/schedule.md#L7-L12)。本地两份原件的 Git 文件对象号、字节数与同版清单逐项吻合。前者指向 [Mo 课程](https://momodel.cn/classroom/class/659fb7610d52022658248509)，其介绍页也链接回这个 GitHub 仓库。

用浏览器在未登录状态打开[课程目录](https://momodel.cn/classroom/class/659fb7610d52022658248509?activeKey=section)。能看到一章六节。第 4 节写作“条件”，课表写作“条件语句”。前后对应的变量与函数、循环也在各自的位置。章次和主题可以互相核对，但课表中各有链接的六个作业无法逐一对应。还查了[公开问答](https://momodel.cn/classroom/class/659fb7610d52022658248509?activeKey=qa)当时加载的页面，没有点加入、登录或提交。

对介绍、目录、问答三个页面各取一次加载后的可访问性快照。在这些快照内逐个检索[此前核对的九个原样标识](foundations-boundaries-20261230.json)，均无命中。控制台有错误和警告，仅据已显示的文字判断，不能推出平台内部没有练习。三份快照长度分别为 10,383、10,562、18,047 字节。没有将页面原文或学员发言收入仓库。八份外站原件的阅读状态保持不变。

2026-12-30，补查下载包里的原样标识。[前一轮检查](foundations-boundaries-20261230.json)有六个作业编号、一个文章编号、一个课堂文件编号和一个域名路径片段。它当时只查了指定的普通文件。现在用[归档检查脚本](foundations-archives-20261230.py)先从读者版 `fdc0d5cda` 本地演练的 172 个站内包和 29 个模拟附件取输入，按下载清单核 SHA-256，再从作者 `e5d61b0f8` 的 Git 对象逐包读回，核对[记录](foundations-archives-20261230.json)。两次输入检查结果一致，文件路径和内容都没有匹配这九个原样字符串。

外层 201 个 ZIP 有 65,946 个非目录成员。按文件头识别后，继续检查内部的 4,878 个 ZIP 格式容器，共 63,933 个内层成员，另解开 28 个 gzip 数据流。没有执行包内代码或反序列化模型。逐个检查成员名和原始字节，gzip 内的 tar 整体按字节检查。各层累计处理 4,835,457,205 字节，含外层已压缩数据和内层展开内容，不能当作不重复的材料总量。此法不能识别图片上的字、拆写、重编码或间接提及。原件获取与通读状态均不变。

从仓库根目录运行 `python -B -X utf8 research/reading/foundations-archives-20261230.py` 可直接从本地 Git 核验，不用把 201 个 ZIP 再检出一份。

2026-12-30 补核原件与教材的直接联系。依照[课程进度表](https://datawhalechina.github.io/learn-python-the-smart-way-v2/Schedule/schedule/)和[当期公告](https://github.com/datawhalechina/learn-python-the-smart-way-v2/discussions/10)区分课表、题库和作业。网页工具对六组 Hydro、调试文章与第十份课堂 Colab 的原网址均未返回正文。对课堂文件号另查已连接的 Drive，元数据请求仍为 404 notFound。未注册、入域或认领作业。保留[已读的讲者博客](p2s-talk2-20261213.md)和[作业文件比对](leedl-axis-20261227.md)原范围，没有用其他网页补写题干。

[回查脚本](foundations-boundaries-20261230.py)从 Git 读取 `24a7295db` 的 560 个中文页面、主题文件、实验、脚本和两份入口文档，限[记录所列的后缀](foundations-boundaries-20261230.json)，共 23,215 个位置。先在旧台账核八个编号和课程地址中的 `datawhale_p2s` 路径段都存在，再按这九个原样字符串逐项搜索。未在所查范围发现直接引用。此项能检查显式链接风险，不能据此断言没有间接引用、关闭阅读缺口或推断原站内容。压缩包内部、截图文字及分拆拼写不在范围内。

2026-12-30。用[先前记录的六个 Hydro 作业地址](foundations-hydro-20261213.json)逐个请求，当前路径均返回 HTTP 403。[CSDN 原文](https://blog.csdn.net/limafang/article/details/133146469)本次返回 521。[课堂 Colab](https://colab.research.google.com/drive/1BcYS4bAInDCTo4Ilsc6w4o_SEoFTuHSO)的普通页面请求返回 200，但 100,125 字节页面只有网页框架，未见 Notebook 的单元或格式字段。用同一文件号查已连接的 Drive，元数据请求仍返回 404 notFound。网页检索可定位到[当期课程公告](https://github.com/datawhalechina/learn-python-the-smart-way-v2/discussions/10)，未据公告补写作业题干。以上只描述本次访问，八份原件均未计入通读。

2026-12-29。按[六个原作业地址](foundations-hydro-20261213.json)、[指定调试文章](https://blog.csdn.net/limafang/article/details/133146469)与[课堂文件](https://colab.research.google.com/drive/1BcYS4bAInDCTo4Ilsc6w4o_SEoFTuHSO)再次从网页读取，当前途径均未取得正文。对课堂文件号另从连接的 Drive 查元数据，返回 404 notFound。不能据此断言文件已被删除。本周的[生成小节](greedy-rounding-20261229.md)与[仓库内 20 幅 WebP](llms-chapter-figures-20261229.md)另记范围，不抵作此处原件。

2026-12-27 再从网络入口检查课表中的六个 Hydro 作业、[调试文章](https://blog.csdn.net/limafang/article/details/133146469)和[课堂 Colab](https://colab.research.google.com/drive/1BcYS4bAInDCTo4Ilsc6w4o_SEoFTuHSO)，未取得可供逐项核对的正文。另按同一文件号从已连接的 Google Drive 查元数据，返回 404。这个结果限于当前访问途径，不能据此断定文件已删除。原有[两份学习记录](p2s-assignment-witnesses-20261212.md)、[讲者博客](p2s-talk2-20261213.md)和[同题的三个 Notebook](leedl-axis-20261227.md)保留各自范围，未改记为这些课表原件。

2026-12-27 从课程源码的提交差异追查课后题。查了[开放课后练习](https://github.com/datawhalechina/learn-python-the-smart-way-v2/commit/1b271da8d2cd226200a584cd08517a135071b796)的首页入口、[加入作业系统](https://github.com/datawhalechina/learn-python-the-smart-way-v2/commit/3082cc62977778db95636f05373280743a7ae824)的课表和入门 Notebook 改行，以及[学习规则调整](https://github.com/datawhalechina/learn-python-the-smart-way-v2/commit/2ab12f08d6e23719fe3134db14c4f2521c24040a)的相关措辞。能确认入口和参与说明的变化，未找到六个作业编号逐一对应的题面。只核相关差异，未将学员笔记等同于指定作业。

2026-12-27 补核[第十份作业的三个 Notebook、一个导出脚本与两处课表](leedl-axis-20261227.md)。课表和脚本中都有课堂编号。两份英文 Notebook 保存的三张 PNG 逐一相同，第 32 格却对图像变量作了不同处理。另从固定中文版保存的形状警告出发，用[本书小图实测](../first-edition-review/axis-inputs-20261227.md)单张与批量调用。课堂 Drive 原件仍缺，未增加 Datawhale 教程全文计数。

2026-12-27 [LeeDL 入门 Notebook 与六个图床页面](leedl-linked-figures-20261227.md)对照了文件编号、相对位置及两个保存目标。第 12 格原链进入单图页，另五个由标识相近的公开页面找到，未证实原图字节相同。固定文件的挂载失败仍按实际输出记录。

2026-12-27 [笔记中的十三个空图位](p2s-note-images-20261227.md)已在公开网页逐张查看，对回五个章节和课件中的 23 个位置。另有两张通过 nbviewer 嵌入的外链图仍按固定课件读取，本次网页未正常显示。看图记录和作业原文的取得情况分开统计。

2026-12-27 已补读[六篇笔记返回的正文与代码](p2s-expressions-20261227.md)。对照 6 份固定课件中的 24 个指定单元，编译检查 284 个笔记代码块。14 块有诊断，逐处区分演示错误、输入样例、返回内容中的排版与拼写等情形。没有执行笔记代码，图像占位和外站原题不在这次的范围内。

2026-12-27 从官方笔记页核对六个章节入口，另把[第四章随堂练习](p2s-conditions-20261227.md)的样例与三处条件逐个比较。收到的六篇正文没有找到课表中的六组作业标识。学员例题和官方随堂题不能作外站题面的替代。LeeDL 作业十的课堂原件按原 ID 通过 Drive 核文件信息，返回 notFound，未取得新增内容。

2026-12-26 [官方另一分支的三份新版 Notebook](p2s-cell-order-20261226.md)已逐篇核读，按格重放了 126 个非空代码单元。该分支更新的是第 7 至 11 章，六次外部作业入口所在课表和四个仓库内作业文件与冻结主线相同。另查原课程资料仓库公开文件，以课堂作业十的 Colab 标识作精确 GitHub 代码搜索，本轮无命中。不能据此否定其他位置存有原件。

2026-12-26 [逐项核对六条作业地址与第十份作业的原始上传](source-links-20261226.md)。两次历史记录的六个地址分别对应拒绝提示和验证页。9 月旧文件统一换行后与清单相符。LeeDL 的 Notebook 和讲义均与仓库首次上传同版，已删除的说明文件只有换行，课堂链接仍缺原件。新增通读数为零。

2026-12-26 又从[固定课表](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/docs/Schedule/schedule.md)提取六组作业和调试文章，用未登录浏览器按原地址访问。首、末两组作业和调试页显示 403。工具返回列表，外层程序按对象解析失败，保留下来的屏幕输出省略了中间几项。没有把这次当成七项均具独立回执的完整探测，也没有重复尝试绕过访问限制。[第十份作业的 Colab 原件](leedl-vision-20261213.md)再用 Drive 文件元数据核对，原 ID 返回 404。这些结果没有增加通读数。

2026-12-26 另在 GitHub 可搜索到的默认分支逐一核下面六个作业 ID，单次最多取 40 项。六次都只返回[同一版课表](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/docs/Schedule/schedule.md)。组合查 133146469 和讲者名也只返回该页。查 datawhale_p2s 共 13 个文件，课程仓库五个入口或说明，另外八个属于[已核过的两处学习记录](p2s-assignment-witnesses-20261212.md)。没有新增原题或文章正文。此结果限定于本次检索覆盖的公开文件，不能断定其他位置不存在原件。

2026-12-26 [课表的 29 个版本](p2s-schedule-20261226.md)有 24 份列出相同的六组作业地址。第三章录像链接与第二章重复，课后公告可以按作业号分开。另核第五、六章和调试课的编号变化。未取得作业原文、调试文章或录像内容。

2026-12-14 [入门作业和课程起始文件](p2s-f22-checks-20261214.md)已对照。固定文件的统一入口实际走到 55 条断言。六组 Hydro 原题、调试文章及录播未取得，外部缺口仍保留。

2026-12-14 [公开文件检索与十三个原件](../first-edition-review/source-labels-roundtrip-20261214.md)核六个作业编号和调试文章入口。仍无法将笔记对应为原题，未增加通读记录。

2026-12-13 [三份入门讲义和 Colab 课堂原件](leedl-warmup-20261213.md)已核。短链接的 HTML 给出原件地址。课堂与固定版仅第 0 格源码不同。示例 Drive 文件元数据返回 404，六个 Imgur 原图和链接视频未核到，未实际挂载。

2026-12-13 [第六、十份作业](leedl-vision-20261213.md)两套课程讲义都已核。第六份 Colab 已取得，数据只核中央目录。第十份 Colab 元数据和正文请求都返回 404，两条数据入口均有文件，不能代替缺失的课堂代码。未向教学平台提交。

2026-12-13 [第八份作业](leedl-hw8-20261213.md)两版讲义和课表指向同一份 Colab，原件已读。旧数据地址、仓库和版本 API 均返回 404，Kaggle 未登录文件表返回 401。保留数据缺口，课堂报告题和固定版第 15 页附加说明已核。

2026-12-13 [第十一份作业](leedl-hw11-20261213.md)的课表与 PDF 第 2 页各指向一个不同的 Notebook，均已核原件。旧数据链接的 Drive 元数据返回 404，课表所链的公开包已按成员核对。英文五个外链配图未直接取得，同版中文目录的五幅图已逐张看过。报告题按 PDF 第 16–20 页记录，未进登录区。

2026-12-13 补读[翻译课 111 格原件与两套留存数据](leedl-hw5-split-20261213.md)，核对两次清洗、划分和 4,000 行测试输入的次序。两套输入的句子和频数相同，逐行匹配却为零。另用未登录的浏览器逐一打开[六组 Hydro 作业、题库、P1013 和课程域首页](foundations-hydro-20261213.json)。九处最终均显示登录标题，返回目标与所请求路径逐条一致。与[课表第 14–18 行](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/docs/Schedule/schedule.md#L14-L18)对照，未登录、加入或认领，没有取得题面。

2026-12-13 另对回[第一版八张配图、两份曲线输出与六个 Notebook 版本](p2s-first-edition-20261213.md)。按不同位置的约定比较 605 组求和输入，另核 399 对列表和成绩记录的对应关系、文件游标与两种导入。讲者保留的六份材料没有出现六个作业 ID，未补记为原站题面。

2026-12-13 沿原课表的讲者账号找到作者本人留存的 [Talk 2 调试讲义](p2s-talk2-20261213.md)。9 月 21 日课前版本与 10 月稿的正文逐字节相同，已读正文和 16 张原图。另用两版 Python 各跑 21 次。尚未取得课表所列 CSDN 页的同版证明和六组原站作业，保留以下历史范围。

核查日期：2026-09-19。这里只记录能否取得内容，HTTP 200、首页、登录页都不算教程全文阅读。

## Python v2 的六组习题与调试文章

来源：固定提交 `9c683d7209e03a55fe6fba55a713c4cbfbd855f3` 的 `docs/Schedule/schedule.md`。

六个 Hydro 习题 URL 均由 web 工具与只读 HTTP 核查，HTTP 返回 403，正文为 `IP Address Blocked`。没有取得题干，也没有登录、加入课程域或改变访问方式绕过站点限制：

- https://hydro.ac/d/datawhale_p2s/homework/64251a5a81e8c152e1c0f86a
- https://hydro.ac/d/datawhale_p2s/homework/64251afb81e8c152e1c0f921
- https://hydro.ac/d/datawhale_p2s/homework/642a601cfeeeeb99c66fd60f
- https://hydro.ac/d/datawhale_p2s/homework/6434025d231bd2ef6708fb78
- https://hydro.ac/d/datawhale_p2s/homework/6462d7fa01057ac9dc5be8a5
- https://hydro.ac/d/datawhale_p2s/homework/64355bd1231bd2ef670b6b31

调试文章 https://blog.csdn.net/limafang/article/details/133146469 返回 HTTP 521 和 JavaScript 挑战。未取得文章正文，未计入通读。

响应快照及 SHA-256：`.references/datawhalechina/learn-python-the-smart-way-v2/external/fetch-manifest.json`。这些未读题目不阻止编写原创练习，但不能在总验收中说外部习题已全部读完。

## LeeDL 作业补充

源仓库提交：`42006a081f7bd9b977bd830cc6baa9c83b1dfa07`。链接从 PDF 的链接注释提取，来源页同时记录：

| 入口 | 来源 | 实际结果 |
|---|---|---|
| https://www.gradescope.com/ | HW09.pdf 第 19 页 | 首页可访问，显示账号/学校登录。原页没有该作业题目深链；未取得 HW9/HW14 线上测验，不填写或提交 |
| https://colab.research.google.com/drive/1S7J12rzL4m5BjSk0QqYw2cnrcqP46VuV | HW13.pdf 第 2 页 | HTTP 200，取得 Google Colab 客户端 HTML 外壳；不据此认定 Notebook 已读 |
| https://colab.research.google.com/drive/1Wy4EemeVnP7xUD8bMn-725j0qeJ3AplB | HW13.pdf 第 2/18 页 | 同上；本地 HW13 已读材料独立留记录，未断言与线上当前内容完全相同 |
| https://colab.research.google.com/drive/11XAhRjXoiQhGfs0LMw6qD2eqPVsPQUxn | HW14.pdf 第 10/34 页 | 同上 |
| https://colab.research.google.com/github/pytorch/tutorials/blob/gh-pages/_downloads/f40ae04715cdb214ecba048c12f8dddf/pruning_tutorial.ipynb | HW13.pdf 第 2/18 页 | 链接明确指向公开 GitHub 文件；由对应 raw URL 取得完整 Notebook，51 cells 文字与代码全文读完，见 foundations-010.jsonl |

访问记录：`.references/datawhalechina/leedl-tutorial/external/access-check.json`。外部剪枝材料按快照 SHA 锁定，未混入 Datawhale 原提交文件。

## 图像及材料边界

两个整书 PDF 和选定作业 PDF 的文字逐页读完；视觉核对页号分别列在 007—009 阅读记录中。没有声称所有 PDF 页面和 Notebook 图片输出均已逐张看过。Notebook 的 full_text_read 指全部教学文字与源代码，不意味着执行或测量。

easy-grokking-deep-learning 的档案目录没有提供可读完整书稿，记录为目录/非教程，不能据该仓库名认定原书已读。外部引用的所有论文、视频、书籍也不自动算入已读。

## 2026-12-11 回到课程原件

HW13 主作业、剪枝例子与 HW14 主作业三个 Drive ID 均已下载到有效 Notebook，分别逐格阅读 32、4、45 格。两份中文实现与原作业的差异已用 CPU 小例核对，四个外链配图单独记范围。[三份作业、原图与实跑](leedl-hw13-14-public-20261211.md)

同日直接打开上列六个 Hydro 习题地址，六个都返回 HTTP 200，页面标题均为 Cerberus Challenge。本次取得的是访问验证页，未取得题干。保留 9 月的旧响应与本次时间、响应前缀散列。[六个入口的复查](foundations-hydro-20261211.json)

2026-12-11 又对回第二版课表的 Talk 2 调试课件。原 CSDN 地址在普通 HTTP 请求中返回 521，浏览器直接打开后显示 403 Forbidden 和 WAF。保留未读状态。课表另列视频，视频内容未核。补读第一版历史子模块时，启航章中的洛谷 P1000 已从公开题面核对 22 行输出，另有[原题入口及执行记录](python-textbook-submodule-20261211.md)。[原始课表](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/docs/Schedule/schedule.md)

## 2026-12-11 迁移前的公开作业

从同一固定版本的作业贡献指南找到旧站。已逐页阅读 [Vijos 的 13 个题库入口和两个作业题面](python-vijos-20261211.md)，对回一份测试附件、十一组函数题和仓库文件里的断言。旧站两份作业标注 2022 年 10 月。仍分开记录次年课表中的六组 Hydro 题。

## 2026-12-11 首期课程公告与调试复查

[公告、十八个评论正文和两份课表](p2s-announcement-20261211.md)已核六个作业 ID 与章节。首章通知说明当时的入课要求，第四章另指向题库。另用错误距离函数和两种解释器模式核过断言调用，并实际重放本书的断点练习。学员笔记只核文字及来源指向，仍缺六组 Hydro 题干和调试课件原文。

## 2026-12-12 两次学习记录里的题目和调试现场

已看完[两份记录的正文、七篇中的 35 道题和 14 张同仓库图片](p2s-assignment-witnesses-20261212.md)。其中 2023 年记录列出两章题名，另有 14 张站外图未取到。2025 年记录有六章作业和另五道结业题，所引六个 Notebook 路径与课表一致，均未给出各自的原作业页链接。仍未确认原六组 Hydro 和调试文章的完整正文，未据此改原台账。

补核[组队规则与五幅教学图](p2s-assignment-figures-20261212.md)。其中三幅沿用先前固定的批改图，另补两幅入口图。2024 年活动图内的 P31 至 P35 与 2025 年字符串作业的题名和顺序一致，无法据此补齐首期原题。
