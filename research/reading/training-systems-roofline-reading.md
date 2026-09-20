# Roofline 实际阅读台账

2026-09-20。任务仅为第十二编采用概念的一手研究；不写课程、不测试硬件、不装CUDA、不运行模型。当前先记录正文完成，附录与现代文档补核中。

## 固定正文版本

Williams、Waterman、Patterson，Communications of the ACM 52(4)，2009年4月，印刷页65—76，DOI `10.1145/1498765.1498785`。从Auburn大学课程存档取得正式排版PDF：`https://www.eng.auburn.edu/~vagrawal/COURSE/READING/ARCH/roofline%20An%20insightful%20performance%20model%20for%20Multicore.pdf`。

缓存`.references/training-systems-roofline/roofline-cacm-2009.pdf`，651532字节，SHA256 `dd65155bb67e0d2102393e12b13839a2c553ccd851b12c5aaa18883907cd70f0`，物理12页。出版社正文入口返回403，大学保存稿的DOI、作者、刊期、印刷页已逐项核对。缓存不提交。

全文提取使用已提供runtime中的pypdf，图像使用Poppler 110dpi。layout文本空格异常，旋转图中文字有提取警告；因此同时生成plain文本，并实际查看所有12张全页PNG，不能只靠抽取文本判定图轴或表格。

## 正文逐页记录：已全部完成

|物理/印刷页|本次实际阅读|知识点或教学观察|
|---|---|---|
|1/65|全文文字+全页图|多核多样化是问题背景；模型目的是帮助决定优化方向，不是宣传高峰值。|
|2/66|全文文字+图1a/b|OI按cache过滤后DRAM流量计算；图1的log-log横纵轴和两种处理器上限。工作集超片上cache是本批实验条件。|
|3/67|全文文字+公式/脚注|`min(P,B*I)`；17.6 GFLOP/s与15 GB/s为示例条件，可持续带宽区别于引脚峰值；ridge只是达到计算顶的必要强度。|
|4/68|全文文字+图2a/b/c|计算和带宽ceiling分开；ILP、SIMD、运算混合、亲和性等可以限制到远低于硬件顶，不能把空隙都叫“显卡没用满”。|
|5/69|全文文字+表1|四台双socket历史机器，规格带宽、STREAM值与特定优化带宽不能混用；不同强度指导不同优化区域。|
|6/70|全文文字+表2|改善cache命中可能降低DRAM字节；四类kernel的强度范围不同，强度不是只有算法名字就确定的常数。|
|7/71|全文文字+图3a/b/c|足够并行且负载平衡是这里的前提；带宽限制可来自FSB/coherence。图3左右列运算混合ceiling位置不同。|
|8/72|全文文字+图3d/e/f|SpMV索引与分块、LBMHD非分配写、Stencil compulsory traffic；不能只按张量元素数猜物理读写字节。|
|9/73|全文文字+图4/5|Cell的512^3 FFT为估计，不能泛称所有图点实测；transpose无需FLOP但可换成exchanges/s单位。生产力讨论是该组历史经验。|
|10/74|全文文字+表3|逐项读完误解讨论：cache变大不必改善OI、预取/concurrency影响可持续带宽；高cache命中也不排除DRAM限制。|
|11/75|全文文字+表4全部16行|层次可换L2但横轴必须同换L2字节。表4Sun FFT行`9.2/10.0`不等于所列1.09，且9.2略低于其9.3“lower ceiling”；保留原值，不替作者猜改，教学算例另造一致数字。|
|12/76|全文文字、致谢和30条参考目录+全页图|结论范围是四架构四kernel；作者邀请拓展GPU和其他指标，不是2009已验证今日Tensor Core训练。参考目录已读不表示30篇参考论文已读。|

## 附录状态与访问范围

正式12页PDF本身不含附录，p67脚注指向DOI的supplement。出版社/存储入口、OSTI 963540与UNT/eScholarship目录已尝试定位，出现403、超时或TLS报错，不以这些下载尝试登记已读。另取得Berkeley课程上的10页作者稿`RooflineVyNoYellow.pdf`，尚未全文读；其PDF元数据是2008-12-18，不能因引用CACM就默认与2009正式补充字节相同。后续只补方法所需附录，最终记录版本边界。

## 已发生的工具问题

Python urllib初取Auburn遇本地证书链错误；PowerShell正常校验下载成功。最初提取调用查找不到pdftotext而停止，之后改为已有pypdf+Poppler；没有安装依赖。OSTI的PowerShell及curl客户端都遇TLS协议错误，无有效PDF产物。未绕过权限验证、未使用账号或付费服务。

## 第二阶段：已读早期作者附录，保留版本差别

另从Berkeley官方报告归档取得`https://www2.eecs.berkeley.edu/Pubs/TechRpts/2008/Archive/EECS-2008-134.pdf`。缓存`roofline-ucb-eecs-2008-134.pdf`，2430563字节，SHA256 `c92f852eed1070b140302114339271dc1a4d6d665814ac9000be6ce06a7d6bcb`，物理16页。封面日期2008-10-17；前两页为封面/许可，其后正文页码1—14。这是正式刊文的早期作者技术报告，**不能登记为2009在线附录的同版替代**。2009补充文件仍未取得，后续引用须写明2008版本。

|物理/作者页|实际范围|知识点与采用边界|
|---|---|---|
|1、2/封面许可|完整TXT；只用于版本和许可定位|报告号、作者、日期明确。许可不转化为把上游缓存提交本仓库的授权。|
|12/10|整页TXT和PNG，重点Appendix A至A.1.1|实测强度依赖kernel与architecture；仅手算最小流量只能给强度界，不是实测OI。页上参考条目读过，不新增参考论文通读。|
|13/11|整页TXT和PNG，图A1a/b/c，A.1.2/A.1.3|STREAM报告按假定流量换算时可能漏write-allocate；三类优化方向：提升计算吞吐、提高可持续带宽、减少流量。依赖链公式存在明显疑点，见notes，不采用为教学公式。|
|14/12|整页TXT和PNG，图A2/A3，A.1.3续/A.1.4/A.2|SIMD、FMA、整数指令占发射槽影响计算顶；负载均衡可先于/后于核内优化，图中优先顺序不是跨机器定律。|
|15/13|整页TXT和PNG，图A4/A5，A.2.2续/A.3|控制器负载不均与在途请求不足是两种带宽原因；runtime-oriented图是作者提出的扩展方向，假想比例不是实测。|
|16/14|整页TXT和PNG，图A6|hypothetical kernel的运行时ceiling示意，不能用作2009实验额外成绩。|

早期报告物理3—11页未在本轮完整重读；只曾程序枚举每页开头定位附录。已取得的另一本10页Berkeley课程作者稿仅读pdfinfo元数据，没有全文阅读。所有范围保持区分。

## 第三阶段：两份官方现代文档的有界补核

1. CUDA C++ Best Practices Guide **13.4**，页面标记更新2026-09-13，访问2026-09-20。只完整读`9.2 Bandwidth`及9.2.1—9.2.3、其中ECC脚注2。范围含理论带宽、有效字节/时间、requested与actual吞吐区别；没有图。正文仍含旧Visual Profiler术语，采用计量区别，不把它写成当前工具安装/指标CLI教程。
2. Nsight Compute Profiling Guide **v2026.3.1**，页面标记更新2026-08-27。只完整读`2.9 Roofline Charts`、2.9.1、2.9.2，并实际查看该节两张`roofline-overview.png`/`roofline-analysis.png`；核双轴、ridge、两个不同计算顶和achieved点。这是文档截图，不是本项目profile。采用section必须匹配指令路径、Tensor Core及频率/计数器核查建议；不采用一句话把固定横轴的cache overlay读成所有层级共有相同OI。

两份完整HTML作为获取快照保存，但获取全HTML不等于读整份CUDA或Nsight手册。采用小节由标准库HTMLParser按`section id`完整取出，另存`.adopted.txt`；第一次尝试bs4因现有runtime不含该库而停止，没有安装。没有执行上游程序、CUDA、profiler或硬件微基准。

当前有限任务研究完成：正文12页全文；早期附录A1—A3及六图全读；现代两节及两图全读。唯一来源缺口是未取得2009在线补充的精确版本，不对其身份或全文阅读作虚假声明。
