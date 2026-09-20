# 905/906 与 Lab44：固定实验设计

2026-09-20。903/904+Lab43已冻结交回root，本批只写latent-hybrid研究/草稿与Lab44，不改旧包/docs/共享环境。此设计先于新程序和新数值输出落盘；只做CPU机制与梯度检查，不训练、不加载权重、不调用API/GPU。

## 来源范围先核对

完整读 `research/curriculum-modern-architectures.md` 的主线依赖与905/906要求。本代理以前做过DeepSeek-V3独立审校，亲自原页范围见 `deepseek-v3-independent-review.md`（27页，不是全53页）；root的全报告记录作为协作依据，不转记成本代理全文。gpt-oss全35页/固定实现是本代理既有阅读，本轮复用不增加全文计数。MiMo-V2与Gemma1–3完整报告已有其他作者/root记录，本轮只为采用的公式/实现回读必要位置。Gemma3n跨层KV是本代理既有完整网页/选定代码研究，可复用确切范围。

本轮已回读 Lab14 README全文与mechanisms.py的Dimensions/RMSNorm/RoPE/causal_softmax/TinyMLA全部（1–149行）；Lab19标准库窗口/sink/cache段（1–103行）；Lab26 sink/visible_positions/cache_ledger各完整函数；Lab36 README全文与RMS/RoPE/mask/GQA/cache_budget函数。旧包只读，其接口不同：Lab14为NumPy[T,d]，Lab36为Torch[H,T,D]；新Lab44需要batch、参数梯度和多层缓存，独立实现明确的Torch[B,H,T,D]，不复制后悄悄修改旧实验。

原始证据已回读DeepSeek-V3 v2 p7–8、固定model.py RMSNorm及MLA类；MiMo-V2-Flash v2 p6–7；Gemma历史固定model.py Attention.forward与gemma3_model.py缓存创建段。后续补实际原图核对及gpt-oss缓存/sink所选源码复查，逐来源SHA与范围落新记录，不把搜索命中/截断输出算全文。不新增V2历史叙述、StreamingLLM机制或未读论文的广泛性能结论。

## 905：三条MLA路径与不可移动的归一化

固定seed20260920、B2/T7/d6、H2、潜维r3、内容键dk2、位置维dr2、值dv2，CPU float64；七个中文位置标签继续使用学习记录，只为认位置。X及投影为局部RNG固定小值；不追选种子。额外可学习RMS gain初值[1.1,.8,1.2]，epsilon1e-6。没有query低秩、YaRN、低精度或完整FFN/Transformer。

列向量定义与权重形状：

- D[r,d]；c=RMSNorm(Dx,gain)，共享缓存存归一化后的c。
- U_K[H,dk,r]、U_V[H,dv,r]；每头展开kC=U_K c、v=U_V c。
- Q_C[H*dk,d]、Q_R[H*dr,d]、K_R[dr,d]；位置分支按绝对位置做相邻配对RoPE。
- O[d,H*dv]；总独立参数18+3+12+12+24+24+12+24=129。组合出来的矩阵不是新增独立参数。

路径A显式展开所有头的K/V；路径B将U_K移到查询侧，在r维缓存上算内容项，再加位置项，概率加权c后做U_V/O；路径C另把O的各头块与U_V相乘，直接将每头加权潜向量映射到d维后求和。三路使用同一输入、权重、norm、mask、sqrt(dk+dr)尺度，比较输出/概率、全部参数梯度与输入梯度。路径C的组合矩阵需在权重改变后重算，训练不当作常量detach。

同时做全序列、3+2+1+1、逐token的潜缓存，绝对位置可见性，未来干预/梯度。保留计算图供梯度验证；推理缓存存储量另在no_grad下检查，不把保留历史图的训练内存算成仅缓存。

归一化反例固定c=[3,4]、U=diag(2,1)：比较 U·RMSNorm(c) 与 RMSNorm(Uc)，两者数值及梯度不同。它针对输入相关norm，不能用矩阵结合律移过。RoPE若作用于全部展开内容键，一般把U_K吸收后会出现依赖历史位置n的查询变换，不能对所有键只算一次同样的潜查询；本章解耦位置分支单独存共享旋转键，证明为何可以重排。保留特殊结构可能例外的边界。

缓存每token：展开且位置键逐头重复为H(dk+dr+dv)=12个数；展开但位置共享为H(dk+dv)+dr=10；潜缓存r+dr=5。B2/T7/float64对应1344/1120/560字节，只算有效KV内容。r3大于单头dk2，再次避免“每个单头都缩短”的误解。主要运算账另分投影/core/组合，不预设潜空间路线每项计算都更少。

## 906：局部路径能走多远，缓存究竟删没删

固定原创T7、B1、d4、单查询/键值头、dk=dv2、局部窗口w3（含当前位置）。使用同一套明确非退化小正值投影与小正值输入，不用训练改变它们；每层 `h_next=h+O attention(h)`，保留残差，不含FFN/Norm/dropout以隔离可见性。Q/K可用普通RoPE，绝对位置规则与缓存一致。两层主对照LL、GL、LG、GG，另以LLL验证逐层可达范围，不作谁“能力更好”的排名。

独立集合递推枚举每层允许的原始输入位置；LL末位6可达2…6，GL和LG末位可达0…6，LLL末位也可达0…6。真实固定权重下计算每输出位置对各输入位置的梯度矩阵，禁止路径必须为0；允许路径本次应观察实际值，但不把某次0梯度反推结构不可达。另用独立标量attention逐层复算。

文档IDs固定[0,0,0,1,1,1,1]，每文档位置重置[0,1,2,0,1,2,3]，掩码同时满足因果、窗口和同文档。正确GL后文输出不得依赖前三个位置；反例仅让全局层漏掉文档条件，局部层仍正确，检查泄漏沿层间路径到达后文。它不是新数据评测。

缓存实现有两个明示策略：保留全历史 vs 局部层处理完每块后保留最后min(t,w)个位置；全局层保留全历史。局部裁剪后clone成紧凑张量，分别记录numel与底层storage字节。按3+2+1+1和逐token真正执行多层缓存，同全长结果核对；一个块内部仍按各查询绝对位置mask，不能在该块所有查询算完前先丢掉必要旧键。保留w个槽是本Lab约定；只留下一步需要的w−1是另一种有效实现，不能混作一个数字。

在T7/B1/Hkv1/dk=dv2/float64条件，最终LL/GL/GG紧凑K+V分别192/320/448字节；相同层都保留全长则448。只屏蔽旧位置并不会使全长分配变成192。分配器/中间attention矩阵/训练图未计入；不存在GPU测量。

## sink独立小例

固定真实logits[0,ln2]、values[2,4]，额外sink logit ln3、value0：真实权重1/6、2/6，sink质量1/2，输出5/3；无sink时为10/3。先算分母，再说明它与保留开头token的不同概念。加入完整softmax所有槽的共同常数不变，单改真实槽则会改变sink相对质量。极值1000/-1000按稳定max计算，给sink导数 `dy/ds=-p_sink*y` 的自动/差分核对。若独立标量函数支持零真实槽，明确输出0、sink权重1；完整注意力层本身输入要求非空。

Gemma3n跨层共享只做一个已有来源支撑的深入段：减少独立KV来源不等于减少每层查询次数；借25层四局部一全局/后5层读取18/19来源做明确映射和缓存来源集合枚举，不额外复制MatFormer/PLE/AltUp专题。

## 验收与产物

两草稿latent-attention.md、hybrid-attention.md，id course-latent-attention/course-hybrid-attention，order905/906，各6题完整答案。Lab44拆MLA、hybrid与独立oracle以便审读，固定config.json、README、requirements；默认只输出，保存新目录拒覆盖。保存全部输入/权重/结果、原始梯度、缓存位置/storage与源码/配置SHA。独立验证器不导入主要张量实现，标量前向/集合枚举/有限差分交叉核算。

必要测试包括MLA三路与分块全参数梯度、norm反例、无法吸收的位置条件、未来隔离、局部窗口端点、全长/滚动多层缓存、跨文档全局泄漏、可达性与梯度、sink极值/分母/梯度、缓存真实storage、异cwd/RNG/拒覆盖。正文Python块独立运行、KaTeX静态检查，全部答案另行人工核算。root负责正式docs、图和浏览器，本批不建站不部署。
