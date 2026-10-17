# 1611：Video-MME原始评测协议与有限评分观察

2026-10-17。本批从365b2bff继续；本文件是制作研究记录，未接入正式1611。已读CVPR2025正文11页（含3页参考文献）及补充2页，逐页文字和原页PNG均实际看过。按一篇论文加配套补充记录，不把参考文献73个条目记成73篇通读。另全文读6个源码/说明/模板文件，共812行。没有下载基准视频、完整题库或模型权重，没有跑模型榜单。

## 来源、版本与实际范围

主论文来自[CVF正式录用稿](https://openaccess.thecvf.com/content/CVPR2025/papers/Fu_Video-MME_The_First-Ever_Comprehensive_Evaluation_Benchmark_of_Multi-modal_LLMs_in_CVPR_2025_paper.pdf)，3966885B，SHA256 `33cb0634be2fc08b7fa53689e3bea6f4ff2b6bb8538a32caf445e292900de03b`；[补充材料](https://openaccess.thecvf.com/content/CVPR2025/supplemental/Fu_Video-MME_The_First-Ever_CVPR_2025_supplemental.pdf)1025194B，SHA256 `267f0823fd1a52909c96ed6da7d7f734f901e7e7e302410ccf71a0c0f5c30a68`。arXiv元数据另核2405.21075：v1为2024-05-31、v2为2024-06-16、v3为2025-05-30；本次读的是CVF两PDF，未把arXiv v3当已下载的同字节文件。

web工具访问CVF落地页两次403；普通公开HTTP读取成功，efb23f从实际HTML发现正文和补充链接，未猜路径。采集脚本`research/acquire-video-videomme-primary-v1.py`由ee864c启动、461de9确认exit0，45项缓存资产，13页文本及13PNG；正文Poppler有Symbol/ArialUnicode两条字体诊断，补充无诊断，所有原页实际查看。manifest保留采集时not_read；实际阅读状态单列JSONL。

| 仓库 | 固定revision | 实际读过 |
|---|---|---|
| MME-Benchmarks/Video-MME | `06c2315b892f88578f81d73205d07cf576f292b9` | README225行、格式示例143行 |
| thanku-all/parse_answer | `afd52cfe3dde5b3685e0d4f760c10c756860c758` | README1行、评分器282行 |
| look4u-ok/video-slicer | `aff7000a2abd9e8a4fe2d345f0595c80cb236fde` | README41行、抽帧脚本120行 |

后两者是主仓库明确链接的外部辅助仓库，不冒称主仓库内实现。全部6文件核Git blob SHA1、长度和SHA256；完整树信息已存，未抓取示例视频、图片和字幕。三个树没有独立LICENSE文件；主README明确限制数据用途和未经许可再分发。因此上游材料仅留忽略缓存；本书使用原创教学例子，不附带原视频/题目，也不推定辅助代码可宽松再许可。

逐页记录：`multimodal-video-videomme-paper-v1.jsonl`；逐文件：`multimodal-video-videomme-code-v1.jsonl`；资产：`research/manifests/multimodal-video-videomme-primary-v1.json`。文本证据79e751/c01480/dfef18/98be5a；README774600；评分器81a429；抽帧与模板aabc9a。PNG随相应文字批次逐页查看。02fdba写入实际19条阅读观察。

## 题目与输入并非一个不变的“Video-MME分数”

论文§3和表1：900视频、每视频3道四选一，共2700题；短/中/长各300视频与900题。短低于2分钟、中4–15分钟、长30–60分钟，是三个区间，不能写成均匀覆盖任意时长。六域30子类、12题型；744视频有字幕、900有音轨。主README补充所有长视频有字幕。时长组的题型分布不同，长组推理题更多；§4.3明确同时讨论任务变难、抽帧稀疏、上下文理解困难，不能用跨组差异单独归因其中一项。

标注者完整看视频，异人检查语义与答案，再用Gemini1.5Pro纯文本作过滤。过滤后同模型低于15%是该筛选流程的观察，不是对所有未来模型“不可能只靠文字猜中”的证明。选项比例接近均匀也不能证明不存在别的偏差。

表3的certificate length是能说服人类验证者的必要且充分子片段的总时长，论文只对每class抽3视频作此分析。没有据此获得全2700题可机器打分的证据区间；也不能拿表3样本平均视频时长替代表1全体平均。

补充§7给出的帧预算差别很大：Gemini1.5Pro短中1fps、长0.5fps；GPT4V10帧、GPT4o384、Qwen-VL两型号4、VILA1.5与Video-LLaVA8、InternVL10、VideoChat2/ShareGPT4Video/VITA1.5各16、VITA1.0/LLaVA-NeXT32、ST-LLM/Chat-UniVi64。补充列了GeminiFlash但未给其独立采样数；不自行套用Pro设置。不同模型使用各自默认选择题prompt，无默认才用公共prompt，故也不是严格同提示对照。这里只记录作者历史实验，不作2026模型推荐或排名。

正文表4、补充Subtitle Utilization及README都要求取抽帧时刻对应字幕，不能给少量图片再默默接整片转写。补充同页Evaluation又写complete subtitles/audios，措辞与前述不一致：课程采用明确字幕选择规则，保留此差异；精确复现还需具体模型提交日志。帧数不同意味着可见字幕也可能不同，模型能力与输入信息量不可混为同一变量。

README记录2024-06-15替换失效/潜在失效链接并重标，GPT4o由网站10帧改384帧512×512。题库快照、视频身份、处理器、帧预算和字幕规则都需记录，仅“模型名+Video-MME”不足以复核。

## 评分器真正统计的分母

固定评分器L65–89逐个删除部分前缀，再取第一个大写A/B/C/D；没有词边界、大小写归一或多答案消歧。L72–75相邻字串之间漏逗号，导致两个前缀拼接，`Best answer: D`仍留下开头B。这并不是“理解完整回答后判断选项”。

L148–150默认只assert每时长300个视频条目。L173–181仅在解析结果非空时增加answered，L212–214及257–259以correct/answered打印。没有按官方独立题目清单核对900道问题、唯一ID、题目/标签身份；真值直接读结果文件。这里只记录影响本书计分采用的边界，没有扩大成对外部工具的全面审计，也没有改动原脚本。

原创有限运行材料`research/video-videomme-parser-cases-v1.json`在e4fc54先记1701B/SHA256 `787d52b6031da2f1ff24081e18b8e1b80b27bc00edbed80c440fadbfe1f55e17`且输出目录不存在。随后fac7be首轮exit0：9项字符串解析、3组900题计分和1项模板严格JSON解析观察均符合事先写出的预期。原脚本、原模板和固定材料身份不变；不是基准模型结果，也不是训练日志。

三组均为300个原创占位视频ID、各3题、标签A，类别合法且skip_missing=False。这些是评分器输入夹具，没有相应视频内容或模型回答；不能计入视频理解成绩。

| 每个原创视频的三条响应 | 可解析/总题 | 正确数 | 上游打印 | 全题分母 |
|---|---:|---:|---:|---:|
| A、B、B | 900/900 | 300 | 33.3% | 300/900 |
| A、unknown、unknown | 300/900 | 300 | 100.0% | 300/900 |
| unknown、unknown、unknown | 0/900 | 0 | 0.0% | 0/900 |

上游脚本全不可解析时打印0，不应把它解释为有定义的“成功解析子集准确率”；该子集为空。字符串实际`Best answer: D`→B，`After reviewing, I choose D.`→A，`a`→空，`Answer: B or D`→B。格式模板实际报JSONDecodeError，line19 column42：尾随逗号；原件保留，没有修成合法JSON后声称原件通过。

完整输入、三份stdout及report共7文件在`research/results/video-videomme-parser-first-v1/`。没有真实逐题输出，无法确定论文历史成绩是否受这些行为影响。课程可说明该具体版本边界，不能据此改写论文成绩或指控作者。

## 抽帧辅助脚本的采用边界

该脚本实际按帧序号分段中点选帧，用count/fps生成时间；字幕取strict start<t<end的第一条，重复命中保留重复文本，未命中不保留空位。不携带逐帧PTS/完整证据映射，不能代替本章A/B时间管道。文件名只到秒，同秒会同名，而且含冒号，不适用于Windows文件名。函数还会删除既有frames目录；本项目未运行它，未安装cv2/pysubs2，也未借它动现有输出。README示例有output_paht拼写差异，这里仅在采用边界留档。

## 原文细节与尚未得出的结论

正文§3.1称六域却在枚举时漏艺术域，图2和评分器列全；正文表1字幕计量标题为token、表2相同数值称word，不能拿它作本模型token预算。表5显示舍入值的差与括号增益不总相等，可能涉及未显示精度，原始计数未给；本书不反推计数。正文p7有一次将长Multilingual的16.7增益说成音频；表5及p8分别给字幕16.7、音频12.5，采用表和后页一致部分。图4存在某些模态下降，且无逐柱精确值/误差条；不写“加字幕必然更好”。这些只处理本书采用的结论，未把所有历史榜单数字逐项重算。

## 新版与下一步

[Video-MME-v2 2604.05015v1](https://arxiv.org/abs/2604.05015v1)于2026-04-06提交，turn776view0只读标题、摘要和版本史；9407ad缓存落地页，独立manifest与1条partial阅读记录。摘要提出分组非线性计分，已足以要求与旧版分开标识；正文、公式、代码和题库未读，不计通读，不将旧版准确率套到新版。

本批另写`multimodal-video-evaluation-candidate-v1.md`，是第7节中有关选择题协议、证据边界和分母的分段候选，尚未并入主候选。时间定位/顺序控制原始协议仍需读；第6节完整长视频方法、C其余有限检查、D完整实验设计、六解答、交互/全章审校/正式1611与整书余项保持待做。A/B/C1/C2均不为本批重跑。
