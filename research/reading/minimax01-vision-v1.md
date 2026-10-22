# MiniMax‑VL‑01处理器与视觉合并核查（2026-10-23）

父94da8880cc6190e3a9cf6c5fa946b227d1d617c8。开始前HEAD=origin/main=实际远端且PRIVATE、工作树干净。上一Goal轮为44文件文本代码批的实际进展。本批继续完整目标，未完成家族、Lab136或全书验收。

## 实际阅读与版本

固定VL308b7993：image_processor616行、processing355行、modelingVL985行全读；CLIP采用850/1922行，保留精确区间，未把其他分类/文本代码计为通读。GitHub57cf223b推理VL124行全读，与HF main字节相同；旧配置类/Text模型沿已有阅读。本批15条文件记录还包含模板、配置重看、词表局部与两个依赖范围，详[台账](minimax01-vision-files-v1.jsonl)和[清单](../manifests/minimax01-vision-v1.json)。

新下载固定版本vocab4705413B、merges2414077B、added_tokens666B、tokenizer.json9724836B四项均200；tokenizer_config1656B从已取来源逐字复制。词表/merge/完整tokenizer载荷只运行，未标全文阅读；实际查看tokenizer.json全部26个added_tokens条目和7个基础词表键，added_tokens.json全文已看。0新Datawhale、0新论文通读或媒体阅读信用。

## 实际处理器与几何检查

[processor-check.json](../minimax01-vision-v1/processor-check.json)：实际完整图像/联合处理器模块在既有Transformers4.57.3运行，快慢分词器各加载一次，5种标记样例一致；模板运行一次，200025确为image标记。7个单图尺寸和1个多图批量成功，3个诊断调用另计；另1次直接图像处理检查固定RGB归一化。自定义to(float64)保留整数input_ids。

真实图像分别336×336、672×336、336×672、1000×673、673×1000、2016×1008、1008×2016，视觉标记数1176/1752/1776/4080/4104/11016/11088；图块数含全图缩略图2/3/3/10/10/19/19。多图两条消息共3图按顺序消费，计数与独立每图结果相加一致。

[geometry-check.json](../minimax01-vision-v1/geometry-check.json)：41尺寸（28网格＋13边界/比例），使用Fraction独立候选排名与显式逐位置参考，完整比较每个特征值的二维拼接、对称整数unpad、行尾newline和缩略图。每例均与处理器计数/模型pack一致。3个merge案例覆盖左pad、右pad、训练右pad，独立参考的嵌入/mask/位置/ignore标签一致。全部是坐标合成特征，不是识图质量成绩。

## 有界视觉链路与失败

[visual-chain.json](../minimax01-vision-v1/visual-chain.json)：6个AST视觉nn.Module类，仅去文档装饰器，函数体不改；9892参数随机单层视觉336/14、隐藏8，以及264参数真实投影。原Flash缺失时调用确有TypeError。随后仅将该底层函数换为按cu_seq_len分段的CPU SDPA参考，29段注意力；视觉入口9/完成8。2图块合算/分算差2.38e-7。

采用实际VL forward/投影/pack/merge函数，语言端是捕获输入的组件，不是完整MiniMax：其2400312参数只是随机词嵌入查表，返回部分嵌入作为占位logits以便走完接口；不评价语言/视觉质量。VL forward入口4次，捕获语言端3次；full策略多出CLS导致576约束错误，未到语言端。实际“先展开标记”与“后合并”两条路径的有效嵌入误差0。此脚本另外加载1次快分词器、调用2次配对处理器与1次直接文本分词批量。

失败/边界均保留：图片only的text[0]错误；多标记少图片IndexError；多图片少标记可返回，实际模型expanded masked_scatter只消费所需特征，额外图片被忽略；full视觉策略保留CLS后pack拒绝；prepare_inputs_for_generation传None触发len(None)。固定缓存回退中把首线性state当KV索引只是源码风险，未再执行，不混为实测。

本批0完整语言/图文模型、0真实Flash/GPU、0反向、0优化器/训练、0发布权重、0新依赖/代理或云费用。报告中的CPU SDPA替代有明确边界，不能写成原后端通过。numpy生成色块/坐标用于数值检查，未新增人工像素验收信用。

## 写作、许可和后续

[视觉伴读](../minimax01-vision-v1/vision-study.md)与[更新的模型候选](../minimax01-vision-v1/model-candidate.md)各8节6答案；前批候选保留原字节作为历史，当前新版本补视觉事实与边界。说明二维特征行数影响词元预算，向量宽度投影不改变数量，输入个数一致性需主动核对。正式docs/labs/tests未修改，仍294内容+7导航；不以研究稿冒充正式网页验收。

MiniMax处理/合并代码沿MIT代码许可，权重许可独立；CLIP文件头保留OpenAI/HuggingFace作者与Apache-2.0，不能一律称其MIT。上游完整源码、tokenizer和依赖仅留ignored缓存；本批脚本为原创参考与运行组织，未改上游文件。

下一步核MR-NIAH真实数据与响应适配，完成Lab136的原创CPU实验、CPU至多GPU训练/资源设计及包，再把MiniMax01模型/带读/实验接入正式导航与交互验收。VL原GPU/完整发布模型仍未执行，不默认产生费用；内置权重转换语义未评。M1/CISPO至各后续版本、多模态、其他家族、Datawhale逐篇阅读和全书最终公开范围继续，B音频沿用户确认。Goal active，全部命令终态后持续私有commit/push，不公开或启Pages。
