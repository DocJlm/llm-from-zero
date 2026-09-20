# 905/906 采用资料的复用与实际回读

2026-09-20。本轮不新增“整个模型家族已读”的结论，既有PDF和官方源码只读。课程方法依据与本轮原创机制实验分开；不下载权重或运行上游GPU模型。

## 既有范围与本次实际范围

DeepSeek-V3的root记录覆盖53页；本代理以前独立审校实际读27页，见`deepseek-v3-independent-review.md`，不把root范围转成个人记录。本轮再次全文读物理p7–8并查看原图两页（MLA图2及式1–11）；固定源码9b4e9788…的RMSNorm与MLA类完整回读，含naive/absorb路径、norm、scale、缓存创建及输出。

MiMo-V2-Flash v2的31页完整阅读已有协作记录。本轮亲自读p6–8全文、看p6–7图表：表1配置、sink式1–4、32B消融表2–4与分阶段评测/假说范围；不称本代理重读31页。原始公开配置承接此前固定证据，39SWA/9GA、SWA8KV/GA4KV是具体模型条件。

gpt-oss v1与固定7b583341…实现是本代理先前全文/选定代码研究；本轮回读Triton attention.py `attention_ref`完整函数（165–202附近），model.py Cache初始化/重置/重复、局全层和sink定义、TokenGenerator初始化与缓存创建部分。所有层按同一context预分配缓存，局部mask不自动减分配量；未运行CUDA/Triton。

Gemma1–3采用root和历史专题作者的既有阅读。本轮回读官方历史提交014acb7…中model.py Attention.forward（263–341）、gemma3_model.py创建全部缓存（231–249）；全文阅读Lab36 README和所用函数。没有把这些代码片段扩大成三个报告全文。Gemma3n为本代理旧研究；本轮回读当前固定Transformers c587bc88…的modeling_gemma3n.py旋转/分组辅助和TextAttention构造、forward（1074–1274），cache_utils.py滑窗更新/get_mask_sizes等（219–312），采用已有3n阅读笔记对应段落。

本轮直接读旧Lab14 README全文、mechanisms.py 1–149；Lab19主程序1–103；Lab26 sink/visible_positions/cache_ledger；Lab36 README全文、gemma_arithmetic.py 1–80与kv_budget。后续新Lab使用Torch批维和可求导参数以新增测试，旧接口保持不变。

## 写作中应保留的数学与实现条件

1. MLA报告将潜变量写成线性下投影，固定参考实现还在潜变量进入缓存/上投影前做可学gain的RMSNorm。新Lab三条路径都保留同一个非单位gain，不能省到某条路径里去。每头U_K/U_V与O分块的组合只是线性结合律，训练时仍对组合矩阵的来源参数求导。
2. 内容键不旋转、共享位置键单独旋转，内容分数和位置分数相加，尺度sqrt(content+rotary)。若对全部展开内容键旋转，吸收后的查询一般会依赖每个历史键的位置，不能再用一个与键位置无关的潜查询同时读取全历史；这不是证明所有更复杂变换都不可能。
3. 真实V3 query压缩rank1536与KV rank512用途不同；潜维512也大于单头内容128，缩小的是全头展开状态。naive逐头复制位置部分与共享位置展开布局的预算不同。TP下潜缓存复制、FP8/FP32softmax/YaRN尺度都属于原实现条件，不用float64小例宣布通用倍数或性能。
4. MiMo sink是每头标量参与归一化分母，真实V加权不含新非零值；可解释成value0虚拟槽。它不同于真实前缀token的K/V，也不单独证明有益稀疏能力。32B探索模型、不同训练阶段与最终309B模型不得混为同一个消融；p8正则化/分工是作者明确假说。
5. Gemma历史Attention先softcap后mask；这次906不加入softcap，以免把多个机制混进局全可见性对照。全层整长KV是该固定实现实际创建行为，和局部层数学可见性不同。
6. Gemma3n共享层找到共享开始之前最后一个同类型来源，E4后15层、E2后10层使用来源18/19；保留Q/O，不是跳过该层。`shared_kv_states`是本次forward所需完整K/V，不可用已裁剪尾部替代整个prefill。滑窗缓存通常留W−1，其切片可能是较大storage的view。Lab44选择计算当前块以后clone保留W槽，明确这是一种教学实现，不冒充同一接口或相同分配器行为。

## 版本、SHA与未读范围

逐来源文件SHA和实际范围将落`latent-hybrid-sources.json`。此回读不增加全篇完成数；被引原论文（例如DeepSeek-V2起源、StreamingLLM）和未读源码仍未自动覆盖。本文不新增这些历史细节，不复述跨模型榜单作为结构因果证据。物理缓存与结构可达性新实验均为原创小数组，不能当报告训练或速度复现。
