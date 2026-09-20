# 第十三编1306/1307制作与接收

2026-09-21，root。上一轮eb66c84已同步1301–1305局部验收；本轮4a92b21已同步1306候选、Lab77唯一原始算例、固定PyTorch有限源读及LLM.int8/SmoothQuant一手阅读。本记录继续保存真实制作阶段，不改变完整首版后公开的条件。

## 1306已经完成的局部交付

正式路径 `docs/zh-cn/course/13-inference-deployment/affine-quantization.md`。内容12节、1项深入推导、6题详解，101公式。正文与实验各有独立审校；root采纳XXᵀ=cI充分条件和README“第二条输入下这一行”的措辞建议。Lab77只执行一次，实际范围和三个关键源身份见 `reading/inference-affine-quantization-course-author-check.md`，没有旧Lab机制重跑。

正式接入后1305新增related与结尾指向1306的链接，原有公式、练习、机制与结果不变。目录194文章+7导航。初次构建38.46s通过；手机实际发现7个显示公式较宽后，只对正式页分行，数值/意义不变。最终构建41.12s通过，两次仅既有chunk体积提示。

最终1306为31,483B，SHA `651cf7bb6a5cd663b2a599aabfec3af8b4310f485882ee5304e2d014f601977b`，静态检查见 `inference-affine-mobile-fix-static.json`。候选的保存身份与正式移动端排版身份不同，不能拿候选hash替代最终页。

独立浏览器在390×844/1440×1000完成101公式、7个原生summary展开、6答案、4复制按钮、实际表格横滑、1305→1306 pager和搜索命中。复制只确认copied反馈，不读系统剪贴板。root全文读 `inference-affine-browser-review.md`，实际看mobile-scale-formula、mobile-matrix、mobile-budget三张关键截图；没有冒称自己重复了代理全部操作。代理13张截图全部实际查看。

4282在重建后仍返回旧公式，原始失败保留；最终证据来自新4283。初查和文件名含final但实际旧缓存的截图不算最终通过。完整过程见browser-review及原始JSON。浏览器会话已关闭，未公开站点。以上构成1306限定内容与网站接收，不是整编或整书验收。

## 四种量化方法的一手材料

| 原文 | 实际阅读全文与视觉范围 | 主要采用点 |
|---|---|---|
| LLM.int8 2208.07339v2 | 20页全文，15页PNG覆盖4图10表，参考/checklist余页仅文字；附录A–F全读 | 按输入特征拆分、向量粒度、经验阈值、三种计时分母 |
| SmoothQuant 2211.10438v7 | 13页全文+PNG，10图11表、附录A | 缩放轴、量化前等价、误差三项、α/校准、历史与后补配方 |
| GPTQ 2210.17323v2 | 16页全文+PNG，4图22表、Algorithm1、附录A.1–A.4 | 局部Hessian、约束补偿、统一顺序、分块、U与逆矩阵、C4限定 |
| AWQ 2306.00978v6 | 15页全文+PNG，10图10表；该PDF没有附录 | FP16动机与最终低位区分、平均激活与输出目标、缩放/裁剪、TinyChat条件 |

原始读者分别是kl_independent_review与olmo_lab_review，真实逐页笔记、固定版本、原件和派生文件身份都在对应reading/manifest。参考条目不算被引论文全文；未访问源码仓库、运行算法或模型。AWQ通过作者官方入口核现有v6（2026-04-25），不凭旧记忆称2024稿最新版；非CC BY，原图未迁移入正文。

root全文读完四篇中文研究笔记。首次合并返回被截断的中段后续按指定范围补齐，没有把截断输出记成已读。root另亲读GPTQ物理3–6页提取文字并实际查看p5PNG含Algorithm1；这是局部原文阅读，不能写root亲读四篇全部PDF。正文所采用结论经原读者独立章审。

原文疑点只约束教材可用表述：LLM.int8零点式不用于一般affine定义；SmoothQuant图6/表8不补猜算子dtype/计时分母；GPTQ不使用PTB两处冲突数值，原伪码变量因子另命名U；AWQ不把保留FP16动机当最终方案，不把lossless概括当逐格无变化。正文讲核心知识，不变成无关论文排印审计。

## 1307已接入，局部内容与网站验收通过

`reading/inference-quantization-methods-course-candidate.md`现有完整10节、6题详解；155公式、3条正文跨链。统一W(o,h)、X(h,n)坐标；LLM分解、SQ缩放/误差、GPTQ拉格朗日及Schur/Cholesky、AWQ搜索均有条件与细节。带引用的原成绩和Lab77旧算例明确分开。没有新增算法运行；一个2×2逆矩阵练习为纸面推导，不另建机制实验。

两个独立章审分别核数学和原始证据。已采纳四个实质修订：F包含本步p再移除；原文导读去掉无依据的“激活排序”；R集合与round函数分开；补AWQ短提示/生成长度和LLM表1的32-bit基准。补GPTQ原主设同网格非对称、分组扩展及不同规模质量证据。修订候选39,883B SHA `cc0ee49408a4019867f25819ba532a31b14cfbf041d480791659535de5491e58`；静态通过记录 `inference-methods-candidate-revised-static.json`。

两个最终章审已交接；原文导读最后一项按建议把分组明确指向正文表5/7，候选最终为d7305b58…。正式页加入窄屏分行与中间符号，初次98197d22…40039B，155公式静态通过，构建38.72s通过；目录195文章+7导航。1306仅增加指向新章的related/末尾链接，原数学不变，身份因此更新为6604be5f…。具体边界见reading/inference-quantization-methods-course-author-check.md。

独立浏览器对初版98197d22…完成390×844/1440×1000检查：155公式、32显示公式、6题实际展开；表格横滑、复制反馈、1306→1307和全文搜索实际点击均通过。没有全页横溢出、超宽显示公式或KaTeX错误。复制只检查copied反馈，不读剪贴板；伪码未执行。

root在最终接收时发现窄屏重写的min下标省略了离散网格约束，正式页补短记号G并在正文定义。最终40,117B SHA `a474a52afda4991e3450f11ad9796a4d967d458724a91468e74756e8a33dc570`，156公式；`inference-methods-grid-static.json`通过，构建40.48s通过。代理在新4285只复核变更公式和定义，两种宽度均完整；不重做已通过交互。全部13张截图代理实际查看，浏览器已关闭。

root全文读取浏览器记录，并实际查看mobile-gptq、desktop-pseudocode、mobile-exercise与final-grid-mobile四张截图，接收本章限定网页证据；不声称root重复了全部操作。首次浏览器open包装器停顿、对应管道恢复及无法捕获初次open输出均如实保存在 `inference-methods-browser-review.md` 与原始JSON；页面已经打开的观察不伪装成一次正常返回事件。

1306目前仅导航追加后的SHA为6604be5f…；前述651cf7bb…仍是其数学排版验收身份，不覆盖历史记录。此批接收覆盖1306/1307局部内容、唯一Lab77与网页，不能代表整编或整书完成。

后续1308的复用范围和最小两篇待补原文已经列入 `reading/inference-speculation-intake.md`，root全文读取该记录。MTP/DeepSeek/MiMo已有资料不重读冒算，Lab49也不重跑；新随机接受／拒绝证明须补一手原文。1308–1311、14–17编、模型专题、精读、教程通读与全书时效/公开验收继续由总goal推进。所有成果持续私有push。
