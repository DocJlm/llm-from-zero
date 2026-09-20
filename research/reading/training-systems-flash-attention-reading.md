# 1208 FlashAttention 原始资料阅读台账

状态：本轮采用范围阅读完成；阶段记录保留先后，未列范围不视为已读。2026-09-20。

## 盘点与范围

- 本次读已有 `attention-primary.md` 全文：原 Transformer 15 页和 PyTorch 2.8 SDPA 的完整阅读是此前项目记录，不冒称本次重读原文。采用既有点积、mask、自动后端不等于 Flash 后端等边界。
- 本次读 `attention-residuals-primary.md` 全文，以及 `kimi-k3-topic-validation.md` 在线合并段、Lab35 README 方法清单与 `k3_arithmetic.py` 96–109 行附近。已存在 m/ell/未归一化 value-sum 合并的真实检查，故不重做相同算例；深度轴来源混合与本次序列轴分块另讲。
- Lab25 README 全文读：标准库方形单头因果 Attention、全 mask 行拒绝、22 项既有检查，不重跑。
- 旧 Datawhale 阅读的 batch11/batch17/progress28/progress31，以及 systems batch07/19/197 中 FlashAttention 相关记录定点读。它们已指出遗漏缩放、split-Q/split-KV 混淆、host 仍分配 N² 参考矩阵等边界。本轮只复用这些提醒，不把读交接笔记说成再次通读所有教程。
- rg 未发现 FA/FA2 原论文完整阅读记录或 PDF；本轮新固定 2205.14135v2（34 页）、2307.08691v1（14 页）。提取有旋转文本警告，逐页 PNG 用于补图表/算法，不仅看文本。

## FlashAttention，2205.14135v2

缓存 `.references/training-systems-flash-attention/flashattention-v2/`。以下页码均为物理 PDF 页。PDF SHA `ca7f9fda10b90fc05dd291a3accc85e9c1a4a860b99b31928dab03ed3fcb14e4`。

| 页 | 本次实际阅读 | 具体记录 |
| --- | --- | --- |
| 1 | TXT 全文＋整页 PNG | 标题页内部 June 24 与 arXiv v2 June 23 为不同日期字段；摘要的训练速度和长上下文能力属于特定实验，不能写成精确算法本身改变固定模型能力。 |
| 2 | TXT 全文＋整页 PNG，图 1 | 原版算法外层 K/V、内层 Q；图右 7.6× 是注意力局部而非整模型训练。左图 SRAM 20MB 是汇总示意，不能当每个 block 可任用的一整块。 |
| 3 | TXT 全文＋整页 PNG | A100 40–80GB HBM、每 SM 192KB SRAM 的历史例子；访存/计算受限和融合条件，不能把所有算子固定归类为永远 memory-bound。 |
| 4 | TXT 全文＋整页 PNG，算法 0 | 标准路径物化 S/P；公式省略缩放只是论述简化，教学须明示 alpha=1/sqrt(d)。按行 softmax 耦合所有 key，不能把各块局部概率直接平均。 |
| 5 | TXT 全文＋整页 PNG，算法 1/定理 1 | 两块最大值换基与分母重标定；算法 1 保存的是已归一化 O，所以旧 O 项要乘旧 ell；额外 O(N) 不含输入/输出，也不是整个训练显存。 |
| 6 | TXT 全文＋整页 PNG，图 2/定理 2/命题 3 | d≤M≤Nd；IO 数以元素计，后续教学须区别字节。下界是不能对所有 M 同时渐近改进，不能强化为每个 M 的匹配下界。图 2 标注 N1024/d64/H16/B64/A100，F+B 66.6→75.2 GFLOP，HBM40.3→4.4GB、41.7→7.3ms；不与图1前向口径混用。固定 M,d 时 N²d²/M 仍是关于 N 的二次式。 |

| 7 | TXT 全文＋整页 PNG，表1/命题4 | 稀疏 s 是非零块比例，IO 式仍有 Nd 下限；BERT 20.0±1.5→17.4±1.4 min，8A100/10runs/同起点/72%目标。速度比约1.15，时长下降13%，分母要说清。 |
| 8 | TXT 全文＋整页 PNG，表2–4 | GPT2 small表里3.5×而概述说up to3×；课程按具体单元格/分母。长序列4K训练17.5PPL与1K18.2涉及改变context，不是同一计算公式自动提高精度；LRA脚注承认调参敏感。 |
| 9 | TXT 全文＋整页 PNG，图3/表5–6 | 文档任务F1不随长度单调：ECtHR8K80.7、16K79.2；Path256较高准确率不等于更难。图3注意力运行/内存另有p30–31测试条件。 |
| 10 | TXT 全文＋整页 PNG | 明说dense runtime仍随N平方增长；较长序列approximate方法可以更快。平台移植/低层实现成本与多GPU未解决边界。 |
| 11 | TXT 全文＋整页 PNG | 致谢末尾和参考1–14：重计算原论文、近似注意力、Transformer-XL仅作为引用入口；不算其全文。 |
| 12 | TXT 全文＋整页 PNG | 参考15–32：butterfly、结构矩阵、pruning与OpenWebText入口；不把这些文献列入本轮课程扩读。 |
| 13 | TXT 全文＋整页 PNG | 参考33–50：代数聚合、内存层级、硬件microbenchmark和线性注意力入口；SRAM带宽作者引用不能作新设备实测。 |
| 14 | TXT 全文＋整页 PNG | 参考51–69：Milakov/Gimelshein在线normalizer与Rabe/Staats低内存注意力入口。本轮FA公式足以支撑采用范围，不额外追全引文。 |
| 15 | TXT 全文＋整页 PNG | 参考70–86含Roofline，复用已通读的独立Roofline包，不重复该论文。 |
| 16 | TXT 全文＋整页 PNG | 参考87–94，包括Nyström/BigBird/AFT等，读目录不意味着读被引论文。 |
| 17 | TXT 全文＋整页 PNG | 附录A完整；区分低秩/稀疏改变模型与dense算子调度；附录B开头区分内存占用和总搬运量。 |
| 18 | TXT 全文＋整页 PNG，式1–3 | 简化式L是未移位指数和，后续要与logsumexp分开；Q/K实际token为行，原文称column有维度措辞问题。dV=PᵀdO，dP=dOVᵀ。 |
| 19 | TXT 全文＋整页 PNG，式4–6 | D_i=dO_i·O_i把对N的归约改成对d；补缩放tau时dQ/dK也要乘tau。B.3明确dropout只作用概率分子、分母不按被丢元素重归一。 |
| 20 | TXT 全文＋整页 PNG，算法2–3 | 保存O、m、ell、RNG供反向。伪码直接masked−rowmax未单独规定全mask行/空块的−inf−(−inf)，实际教学必须补边界合同。 |
| 21 | TXT 全文＋整页 PNG，算法4/定理5 | 反向重新生成同一dropout掩码，dV用dropped P、dS用原P及带dropout的dP；D依然来自最终O。dQ跨K块累加，dK/dV跨Q块累加。 |
| 22 | TXT 全文＋整页 PNG | 与Rabe/Staats区别是IO/递增单份输出/解析反向；归纳证明的空前缀仅初始化约定，不可实际计算空softmax再宣称归一。 |
| 23 | TXT 全文＋整页 PNG | 归纳换基与块驻留条件Bc·d、Br·d、BrBc均受M约束；教学用未归一化o推导可避免原长式符号拥挤。 |
| 24 | TXT 全文＋整页 PNG | 下界证明只取M=Theta(Nd)借输入/输出必须访问；不支持每个固定M均最优。反向IO包含反复读写dQ。 |
| 25 | TXT 全文＋整页 PNG，算法5 | 块稀疏跳过零块改变许可关系；必须与因果合法关系一致后才能称同一个attention。多GPU段是未来方向，不是已实现分布式保证。 |
| 26 | TXT 全文＋整页 PNG | BERT Apex O2/LAMB/lr.00375/batch448/7100max/1万valid/8A10080；GPT2 AdamW/batch512/400k/AMP/一次随机0.5%valid/8A10040。不把这些历史训练配方当本书默认。 |
| 27 | TXT 全文＋整页 PNG，图4 | 验证曲线接近支持此实验数值稳定，非任何seed轨迹逐位相同；LRA速度几何均值，若复现差则取外部较好精度；PathX预训200+微调200+另200，非只改一次attention即得结果。 |
| 28 | TXT 全文＋整页 PNG，表7/图5 | ApexFMHA短序列比较出现FA F+B128稍慢0.28vs0.27ms；FA反向三档均稍慢，不能称重算必快。图5B8/H12/d64与表7B64/H16/d64分开。 |
| 29 | TXT 全文＋整页 PNG，图6–7 | d128使块更小、收益变化；causal可跳上三角。RTX3090和A100配置/带宽不同，图中速度比例不能当硬件的绝对性能排行。 |
| 30 | TXT 全文＋整页 PNG，图8 | T4 F+B与仅F分开；全面表格采用单A10040GB、B16/H8/d64随机QKV、不含投影、dropout.1、随机padding长度N−20到N、100次平均。 |
| 31 | TXT 全文＋整页 PNG，表8–9 | 表8导航明确组合条件；表9F含dropout+mask。部分库mask反向失败后按无mask测，Local用FP32，其余FP16；横杠有不支持长度和OOM两类，不可统一解释。内存另按无dropout/mask测。 |
| 32 | TXT 全文＋整页 PNG，表10–13 | B、F+B、mask-only F/B分开读；每表都不能假定组合时间等于独立两个均值之和。例FA含两项N1024的B2.02、combined2.55，与单F.82不是简单相加记录。 |
| 33 | TXT 全文＋整页 PNG，表14–17 | mask-only combined与dropout-only F/B/combined；短序列稀疏版不总更快，N128dropout-only F .54对dense .10，说明稀疏渐近优势不等于每个shape占优。 |
| 34 | TXT 全文＋整页 PNG，表18–21 | 无mask/dropout三时间表＋内存表；N4096 PyTorch17024MB对FA836MB，N65536 FA13376MB；是特定测试的测量，不拿理论O(N)当整个程序只存m/ell。 |

本阶段 FA v2 的 34 页 TXT、34 张完整页 PNG、图1–8、表1–21和算法0–5均已实际阅读；被引文献不计已读。阶段结束时尚未完成 FA2 和源码。未执行模型/GPU/训练/benchmark，未安装依赖。

## 阶段二：FlashAttention-2 v1，14页实际全文与图像阅读

这轮沿用阶段一的提取和渲染方式。下面每行均实际读了该页完整 TXT 与完整 PNG；排印疑点另外按定义和形状核对，不把提取结果单独当证据。

| 物理页 | 实际范围 | 知识点、条件或疑点 |
|---|---|---|
| 1 | 全文＋整页 PNG | 三项改动是减少非矩阵乘计算、增加序列维度并行、调整 warp 工作划分；保持同一个稠密 attention，非用近似稀疏换速度。 |
| 2 | 全文＋整页 PNG | A100 的 312/19.5 TFLOP/s 是不同计算管线的理论峰值比，不能直接说某条标量指令延迟恰好是矩阵乘的16倍。 |
| 3 | 全文＋整页 PNG，标准反向公式 | 给定 Q 为 N×d、dS 为 N×N，印出的 Q dSᵀ 形状不成立，应为 dSᵀQ；脚注2的 1/d 与标准 1/√d 区分。不是省掉缩放后可随意改变算子。 |
| 4 | 全文＋整页 PNG，online 两块推导 | ell 的新旧最大值缩放写对；若 O 已归一化，其旧项须 ell_old·exp(m_old−m_new)·O_old。该页 O² 的逆比值和缺失指数需要按前文定义修正，PNG与TXT一致。 |
| 5 | 全文＋整页 PNG | 少做逐块除法的想法正确，然而重复的 O 公式不能直接照抄；需先声明存的是未归一化 u，再最后除 ell。 |
| 6 | 全文＋整页 PNG，算法1和因果段 | 算法1第10行指数外的逆使缩放方向反了，页上确有 −1；第9行 ell 更新和第12–13行最终归一化/LSE可用于交叉核对。因果可整块免 mask 的是合法侧，不是列位置大于行位置一侧。 |
| 7 | 全文＋整页 PNG，算法2 | D 是每查询行一个标量，应长 N；算法2的 dK←dSᵀQ方向正确。共享 K/V 头的梯度要汇总相应查询头，而不能把 MQA/GQA当免费消失。 |
| 8 | 全文＋整页 PNG | 前向让 Q 行块各有独立 CTA，内循环 K/V；反向以 K/V列块为拥有者并原子累加 dQ。这里的划分与推理 KV cache 的另一个 split-KV 语境分开。 |
| 9 | 全文＋整页 PNG，图3 | 旧 split-K 是 warp 分 K/V 的序列块，须跨 warp 汇总输出；新 split-Q 分查询行，少一次这类合并，不表示全 kernel 无同步。块更大可能寄存器溢出；四组手选尺寸非无限越大越好。 |
| 10 | 全文＋整页 PNG，图4 | A10080 SXM4，固定每batch16k token，长度512–16k，hidden2048，d64或128；4N²dH 是单序列 forward 名义计数，若用整个batch时间要补 B。因果约减半；F+B重算令反向不是固定2×F。 |
| 11 | 全文＋整页 PNG，图5 | E2E采用8卡、1.3/2.7B、2k/8k；MFU的名义公式为与旧文献比较没有因果减半，不把它等同有效指令的实际占用。正文比较对象“FA2”有疑点，可由表1明确应比较旧FA。 |
| 12 | 全文＋整页 PNG，图6/表1 | 8k的1.3B行72/170/220、2.7B行80/175/225，分别是标准/FA1/FA2；225/312约72.1%仅在其MFU约定下。不能把标题倍数推广到任意shape。 |
| 13 | 全文＋整页 PNG，图7，参考1–2 | H10080 SXM5四组F+B图采用指定head维度/因果条件；2023展望不能当2026仍未实现。CUTLASS等为依赖来源，不表示已阅读所有相关仓库。 |
| 14 | 全文＋整页 PNG，参考3–20 | 逐条读引用入口，未把被引论文计成已全文通读；没有另一个未读附录。 |

截至阶段二，两论文共48页正文/参考/附录TXT和48张整页PNG已实际阅读。FA2图1–7、表1、算法1–2均在上述页范围内。数值是原文条件记录和纸面复核，没有运行论文程序。当时源码采用范围和当代后续版本尚待下一阶段。

## 阶段三：固定官方实现，限于本章采用的路径

固定提交 `edb5c76ee329b18ed95d1f7ea9aa522a1331ab7d`；小文本保存于 `.references/training-systems-flash-attention/official/<commit>/`。GitHub commits API返回403限流后，以只读`git ls-remote URL HEAD`核身份，没有操作本项目Git。原文/代码只是资料，没有执行它们的安装、测试或其它指令。

| 文件 | 全长/本次实际读行 | 采用证据与不作主张的部分 |
|---|---|---|
| README.md | 全589行文本 | 完整阅读功能/版本/环境/示例/变更/性能说明/测试/引用；其中远端图片未另看像素，不把读Markdown图片链接当图像阅读。FA2论文原图已单独读。2.1长方形causal右下对齐、空行零输出；当前FA3与FA4入口；安装文字未执行。 |
| csrc/flash_attn/src/softmax.h | 全189行 | 完整看thread/quad归约、exp2、row_max/row_sum/acc_o缩放和normalize；157行指数方向没有倒数，零sum的LSE哨兵分Split/nonSplit。外部CUTLASS/Allreduce等依赖没有追全，未做CUDA正确性复现。 |
| csrc/flash_attn/src/mask.h | 全214行 | padding、causal/local与主Mask模板；合法边界包含Nk−Nq偏移，不能把矩阵上三角图当所有长方形语义。读了ALiBi相关分支但本章实验不采用。 |
| csrc/flash_attn/src/flash_fwd_kernel.h | 全长1301行；实际50–135、274–445 | 早退空块O=0/LSE=+∞；倒序K/V块遍历、mask步数、Check_inf、P转低精度、P@V与最终normalize。其余行只rg定位命中，不计全文；未审其它splitKV、KVcache、全部搬运布局或backward CUDA。 |
| flash_attn/flash_attn_interface.py | 全长1627行；实际1156–1245，其中flash_attn_func完整至1230 | 接口/参数/右下mask/空行/scale/deterministic/返回注意力仅测试用途；1233–1245只是下一个函数签名，不算其完整实现。没有全文读autograd包装器和扩展分发。 |
| tests/test_flash_attn.py | 全长2688行；实际182–308、1460–1587 | construct_local_mask完整与attention_ref完整至304；test_flash_attn_causal完整1482–1560。参考先升FP32，再显式mask/softmax；全mask局部行置零；与改算序低精度基线的2×误差+1e−5判据。两端装饰器/相邻签名只是片段，不计其它测试已读/已跑。 |

第一次README+大量rg输出合并出现截断，随后另读400–589以覆盖被截尾的README。检索命中不计全文。源码SHA和字节数见获取清单。本轮没有import Torch、执行上游Python、编译CUDA或运行测试。

## 阶段四：当前后续发展入口

2026-09-20实际打开并读作者博客的网页文本：

- `https://tridao.me/blog/2024/flash3/`：正文从导语到Discussion，包含硬件、异步重叠、低精度、benchmark说明及内嵌脚注文字。只采用硬件依赖、矩阵乘/softmax/数据搬运重叠和量化精度边界。博客图像未查看像素；没有阅读其链接的完整FA3论文，也不在本轮使用图上成绩。
- `https://tridao.me/blog/2026/flash4/`：正文从导语到Acknowledgements，包含forward/backward/scheduling/CuTeDSL和benchmark说明，全文文本已读。仅采用FA4存在、目标硬件和不均衡资源增长的定性边界。未查看博客图像像素；没有完整阅读FA4论文/实现，未采用软件exp多项式、条件缩放、2-CTA具体公式或速度数字作课程证据。

两篇HTML原字节和标准库HTMLParser抽取TXT保存于followups；网页文本阅读而非网页像素验收，相关引用论文/推荐文章不计已读。当前官方README另独立证实FA4 CuTeDSL、Hopper/Blackwell入口。完整FA3/4论文不属于本轮采用范围，无须为课程只需的短延伸扩张研究。

## 完成边界

- 已完成：两核心论文48页全文＋48张完整PNG、全部图表算法；固定6文件按上表全文或片段；两个后续作者博客全文文本、限定采用。
- 再次视觉核查FA2物理p3/p4/p6，确认notes中的逆、转置和因果措辞确实出现在原PNG，非仅TXT丢符号。p5/p7等页也已在逐页阶段实际看图。
- 未做：FA3/4论文全文、博客图像像素、全CUDA仓库/所有测试、安装/运行上游、Torch/GPU/训练/benchmark。没有CPU机制程序新执行，notes算例是纸面代数；design仍是候选。
- 产出为研究依据与实验设计，不是1208已完成正文或实验成绩。缓存不提交；root可备份研究文件。
