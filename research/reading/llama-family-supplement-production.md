# Llama 制作阶段补核（不改已有冻结阅读包）

2026-09-20。沿用四份报告的既有完整阅读记录，不把本次选页回读另记全篇。

## GAtt 阶段核清

本次实际重读 Llama2 v2 PDF 物理 p15—16 全部提取文字。p16 明确：合成生成材料时把约束加到每个用户消息；构造 SFT 输入时只保留第一轮约束，并将此前各轮（含助手）的直接损失置零。原冻结 primary 的 p16 笔记已正确，但冻结实验设计早段含糊，并且初版 Lab45 的 `training_tokens` 实际对应生成材料。已修新 Lab45 为 `synthetic_generation_tokens`、`training_tokens`、`inference_prompt` 三个阶段，SFT 最后答案原序列位置10/11（从0起）。最新结果 `reference-v2.json`；旧 observed/reference 保留作真实开发记录，不用于正文预期。

## Llama4 博客嵌入图，实际浏览器逐图查看

页面 https://ai.meta.com/blog/llama-4-multimodal-intelligence/ ，页面日期2025-04-05，实际查看2026-09-20。通过 Chrome CUA 读取页面DOM实际图片地址，并逐一打开7张内嵌PNG看完整图像；不依据alt（均空）猜内容，未下载图像绕过显示。该页面当前含 DeepSeek v3.1，对照可能后续更新，不能称首发当天的精确图版。冻结HTML仍原样保留。CDN文件名是识别标记，不是SHA。

1. `489528324_1866126614188079_2353760794201377773_n.png`：首屏品牌背景兼型号统计。Behemoth明确Preview、288B active/16 experts/2T total；Maverick17B/128/400B/1M，Scout17B/16/109B/10M。不是纯装饰图，但“leading/best”是宣传措辞，正文不用其最高级作结论。
2. `488655517_650996354186993_1043942188415715102_n.png`：MoE教学结构图。输入同时送router和shared，routed专家与shared输出相加。图中画Expert0/1/15，不可用图示16断言所有型号都是16专家。图没有标明sigmoid门放在输入，实际精确算式来自固定moe.py。
3. `488688605_1406312723692874_1536535503366996614_n.png`：Maverick IT表全文/脚注。本系0-shot、T=0、不majority voting/并行测试计算；高方差项多次生成取平均。外部取最高可得自报或明示重评，只含non-thinking。LiveCodeBench日期10/01/2024—02/01/2025，Maverick43.4，DeepSeek v3.1 45.8/49.2，脚注后者日期未知，前者是Meta固定区间内部复评。价格3:1 input/output混合及单host/分布式估算不同，非现价或我们的测量。缺失框不是0。
4. `488955260_630849766606664_4970227915274398227_n.png`：三面板NIH，Maverick文字至1M有两白格；Scout文字至10M图面全蓝；Scout视频至20小时/10.4M两个白格（约12h深30%、16h深40%）。未给每格重复次数/原始样本，不能从格子数虚构统计成功率，也不能说视频全成功。
5. `488641575_1306808653730812_1227810128658266115_n.png`：标题 cumulative **average** NLL for code，横轴sequence position 10^1—10^7，对数；纵轴NLL对数刻度，显式标1。正文有cumulative NLL简写，本书按图写累计平均负对数似然，不能叫累计损失总和或PPL。只凭此图无法拆出每段NLL、样本数、精确数值或证明复杂跨文档推理。
6. `488658055_1347378876402143_3412007366291908454_n.png`：Scout IT表全文/脚注。LiveCodeBench32.8低于Llama3.3 70B33.3；MTOB halfbook一方向42.2低于Flash-Lite42.3，故“超过所有旧模型”不逐格成立。MMMU69.4/MathVista70.7/ChartQA88.8/DocVQA test94.4，不把不同任务数值平均成统一视觉正确率。协议同Maverick前三脚注。
7. `489511937_1627813884508038_4209289296588372348_n.png`：Behemoth预览，脚注明确current best internal runs；MATH50095.0、GPQA73.7等是内部最佳运行的公开报告，非可下载权重独立复验。外部数据最高自报、non-thinking、缺失横线非0。

未读：页面内视频实际内容、相关帖子/社媒图标与推荐缩略图所对应材料。视频不作为教学证据。没有把浏览器页面当前内容覆盖原HTML快照，也没有把图表阅读误记成不存在的Llama4完整技术报告。

## 本次用于写稿的既有笔记回读

实际重新阅读 Llama1 primary 前27页记录和历史代码节；Llama2 primary 前p1—37/附录记录（工具一次输出截断部分以既有完整阅读为基础，精确GAtt回原文）；Code Llama primary p1—35；Llama3 primary p1—40；Llama4 code primary全文。这属于作者核对而非新增上游通读数。后续引用具体页仍以固定PDF、commit与原冻结逐页记录为依据。
