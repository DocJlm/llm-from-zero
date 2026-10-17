# 1611：TALL/CTRL时间定位原文与指标边界

2026-10-17，从2fed57ad继续。目标是为第7节时间定位、区间重叠、排序与数据版本建立原始依据。CVF正文9页（含1页参考文献）、补充1页已实际逐页读文字并查看原页PNG；源码6个非空文件923行全文已读，另核1个空模块。一次小规模运行只执行3个独立指标函数体和本项目有理数参考计算，没有运行完整CTRL、TensorFlow、视频编码器或数据集。

## 版本和证据

[TALL ICCV2017正文](https://openaccess.thecvf.com/content_ICCV_2017/papers/Gao_TALL_Temporal_Activity_ICCV_2017_paper.pdf)763514B，SHA256 `20eb5510cd4aab518fa314e5780323d764eaff5ab5c355804a71eb4fe8175d84`；[补充](https://openaccess.thecvf.com/content_ICCV_2017/supplemental/Gao_TALL_Temporal_Activity_ICCV_2017_supplemental.pdf)67366B，SHA256 `bf0202c3213670acd3eba223c85693ea11e10fecdb22d0530bce07243de86810`。9b4ee5从正式落地HTML发现PDF链接和arXiv1705.02101v2链接；本次实际读CVF稿，不声称读取另一个arXiv PDF。

[jiyanggao/TALL](https://github.com/jiyanggao/TALL/tree/3df6794af1482f5b3d48022bc05e5a4ecfae0e5d)固定revision `3df6794af1482f5b3d48022bc05e5a4ecfae0e5d`，提交时间2018-03-15。完整tree未截断，7个缓存文件逐一对Git blob SHA1/字节数/SHA256；未下载pyc、pickle、外部特征、标注或权重。树中没有LICENSE文件，不假定可重新分发实现；原件只放忽略的.references。读者实现和例子为本书原创。

7b752a启动采集，32c5f7终态exit0，共36资产；正文Poppler两条Symbol/ArialUnicode字体诊断保留，补充stderr空，10PNG均实际看过。逐页文字9b7dfa/7d0e1f/822be0；代码ff24ee/dbc172/1df246；dae049记录10条逐页、6全文+1空模块状态。manifest保存采集not_read，真实阅读另存paper/code JSONL。被引36篇只读参考条目，不增加全文数量。

## 从查询到区间：不是四选一答案

TALL是任务名：给定未剪辑视频与自然语言描述，返回一个或多个起止区间。CTRL是论文的方法：先对候选片段及其前后上下文取视觉表示，再把句向量与视觉向量结合，输出匹配分和边界修正量。上下文分别前、中心、后编码，不能将其描述成整个长视频一个向量。图2及§3说明了历史路线，不把它称为现代LLM直接生成时间token的架构。

原论文Charades-STA标注由视频描述拆句、活动关键词匹配对应时间，再两位作者检查；旧版训练13898、测试4233对，复杂查询1378条仅测试。复杂查询由相邻子句连接，限制总跨度小于视频一半；fusion采用子句平均匹配分、最小起点/最大终点，所得单区间是包络，不提供逐事件顺序判断的独立证据。

§4.2.1以查询为单位统计R@n,IoU=m，前n候选至少一项命中即该查询计1。TACoS与Charades-STA测试窗口及报告门槛不同：TACoS128帧，Charades128/256帧，均有80%窗口重叠；报告分别含.1/.3/.5与.5/.7，不能合成通用默认。补充THUMOS14移除跨模态部分，改做动作类别检测，用mAP而非查询命中率，NMS.3不能当正文代码设置。

README明确发布入口是TACoS，Charades需另算特征/句嵌入并修改代码。README还说清洗过Charades标注，更新reg-np结果为21.42/7.15/59.11/26.91，与论文旧表23.63/8.89/58.92/29.52不是同一数据版本。没有下载Drive标注，故不核定清洗后的题数；不从二手常见数字替代源文件计数，也不把本次函数运行写成Charades-STA评测复现。

## 采用实现时需要留下的差异

| 位置 | 实际内容 | 对本书的影响 |
|---|---|---|
| main.py30–34 | 交集长度不截零，以最外端点跨度作分母 | 不相交时可能为负；适用于正阈值命中判断的历史函数不能直接充当通用非负tIoU |
| main.py36–87 | 分数排序后NMS，阈值为评价门槛减.05，再截topK；命中用`>=` | 与正文文字“larger than”边界不同；随评价门槛改变候选集合，会影响曲线单调性 |
| main.py92–149 | 汇总命中数除以所有加载查询数 | 是查询微平均，不是视频宏平均，不是候选命中数比例；题库完整性还需另核 |
| main.py125–131 | 实际区间为窗口起止加两个偏移；前两行计算的中心/长度临时量未用于区间 | 不把变量名或死临时计算当参数化路线已执行证据 |
| dataset.py61–82 | IoU>.5，nIoL<.15；可收同一窗口匹配的多个句子 | 与论文nIoL<.2及单窗口单句文字有差异，不能声称发布训练配置逐字复现论文 |
| ctrl_model.py55–89 | 1024维归一化向量，加/乘/原拼接成为4d；再两层1×1网络 | 论文先拼接经FC再合成3d的图文不能照搬为发布实现 |
| ctrl_model.py97–126 | 回归对角项取mean(abs)，系数.01 | 不是论文Smooth L1；只记录差异，没有运行训练或重算作者结果 |

main训练batch56与论文64不同。dataset的左右128上下文缺文件时沿用最近可用特征（初值中心），load_movie_slidingclip使用预计算npy；函数参数sample_num=16不表示本次实际解码了16帧。代码由文件名解析坐标，不提供普适PTS/秒换算；原数据未取，单位不能仅凭数字猜。训练和其他未采用helper只阅读，不进行无关全面修复。

## 有限运行：保留函数体并说明兼容范围

固定主源码8783B/SHA256 `2607cdf2309acaf84df2ed8d6d2b35445de3d79b6ae9c334a8cbae6ebf7b93f1`。仅选main.py30–87的58行，范围SHA256 `44853093261d06819ccc79878d45fbeea3de2d0bb33db319a72e254f98b8c44e`，解析后执行三函数定义：IoU30–34、NMS36–62、recall67–87，不导入main.py，不载TF或pickle。

旧代码使用Python2的list型map。本次在Python3下明确提供`map(fn,...)=list(builtins.map(fn,...))`和operator，保留函数体；不是原Python2环境的完整复现。使用已有NumPy数组给recall传输入，没有安装依赖。运行器`research/check-video-tall-metrics-v1.py`记录解释器、NumPy、源码和材料身份。

5b7ded在运行前固定`research/video-tall-metric-cases-v1.json`2393B/SHA256 `d1824d7b5277844c2e00c4977f7f5a7e7a63df5bc088e5d7307405160be04ca6`，输出目录尚无。068eaf首轮exit0，6 IoU/4本项目拒绝/2查询排序/1均值/2耦合NMS/1零长观察共16项符合预期。原件和expected不变，actual_results保持null，真实结果仅在`research/results/video-tall-metrics-first-v1/report.json`。这些坐标是作者指定值，无视频和模型语义成绩。

正常区间[2,6]与[3,7]为3/5、[2,6]与[0,10]为2/5。分离[0,1]/[3,4]在原函数得到-1/2，本项目集合定义得到0；接触端点为0。零长重合在原函数实际ZeroDivisionError，本项目对零长、倒序、越界、非有限端点分别拒绝。项目拒绝不是原实现具有的防护。

三查询例：q1第一候选IoU0、第二.6；q2第一.5；q3无候选。门槛.5下，原函数（含NMS）top1命中1/3、top2命中2/3；严格`>`解释则0/3与1/3。第一候选均值（缺失记0的本项目协议）为1/6，说明平均重叠与阈值命中是不同统计。

NMS反例：真值[10,21]，高分.9候选[5,16]，次高.8候选[10,21]；候选间重叠3/8。评价.4时NMS阈值约.35，第二候选被删，高分候选.375不达.4，top2失败；评价.5时NMS.45，两个保留，第二精确命中，top2成功。0762ab实际返回picks[0]与[0,1]、correct0与1。是后处理条件随门槛变化，不是IoU本身违反单调性；没有据此断言论文历史曲线有同样异常。

## 写作采用与剩余工作

将时间区间/误差、查询命中、NMS条件、历史定位路线、版本和原创顺序干预接入第7节分段候选。既有Video-MME7.1—7.6保留，C2和其他实验不重跑。第6节长视频方法、其余TimeSformer有限C、第5节总审校、完整D、六解答与交互/正式页/全书验收仍待；本批不更改Goal完成条件。
