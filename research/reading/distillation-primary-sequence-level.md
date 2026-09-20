# Kim / Rush：Sequence-Level Knowledge Distillation 全文研究

固定 ACL EMNLP 2016 正式 PDF D16-1139，印刷页1317—1327，共11物理页；SHA256 `026fe1dfd254388a4fcf8113a5c0c15ff58bdaa0b0507c55184877fdd33226a8`。本轮实际读11页全部正文、注脚、参考文献；完整看PNG p1、p3—8，覆盖全部2图3表及核心公式。没有另行通读arXiv版。

首次layout提取只留下页脚（原PDF正文有旋转变换），**不能把那个TXT当读完**。保留原始导出，另用pypdf plain提取为 `page-NNN-plain.txt`，阅读记录指这11个修正文件；图表与分栏/公式另按PNG核查。生成与失败原因有独立manifest。

## 逐页阅读

| 物理页/印刷页 | 教学观察与技术条件 |
|---|---|
| 1/1317 | 全文及PNG。问题是2016年的大LSTM翻译模型部署，参数、运行速度与搜索策略关联。摘要10×不能脱离teacher/student及beam条件搬到现代LLM。 |
| 2/1318 | 全文。区分pruning与distillation，提出完整序列分布而非只看固定真值前缀的下一个词。脚注官方代码为harvardnlp/seq2seq-attn，另有nmt-android；本轮只核纸中入口，不计这些仓库全文。NLL及teacher固定参数定义。 |
| 3/1319 | 全文及PNG，图1三栏：Word-KD以真值ECD的各前缀匹配分布；Seq-KD用beam最高分ACF作硬序列；Seq-Inter用beam内最接近gold的ECE。temperature候选1/1.5/2最佳1；不能沿用Hinton最佳20。Word-KD按每位置共享目标词表求全分布CE，可混hardNLL。 |
| 4/1320 | 全文及PNG。严格链式概率使同一硬序列NLL等于逐token NLL；soft序列期望则要覆盖老师自身前缀分布，不能与固定gold前缀的Word-KD混同。Seq-KD先以众数点质量替代老师联合分布，再用beam近似众数；不是无偏Monte Carlo。脚注提出K-best重归一化与真采样备选，但主实验使用mode近似。 |
| 5/1321 | 全文及PNG。Seq-Inter先写sim(t,y)q(t|s)目标，再在老师beam中挑最高smoothed sentence BLEU；这是另一近似，不等同精确混合分布mode。其noisy-reference生成故事是动机。WMT14英→德4m训练句，2012/2013dev、2014test、50k词表；teacher4×1000，student2×300/2×500。 |
| 6/1322 | 全文及PNG，图2。t-SNE隐藏向量与平滑概率轮廓只是示意，不是对所有语言序列精确可视化。泰→英90k、25k词表、teacher2×500与student2×100。tokenized multi-bleu.perl；Word-KD alpha0.5优于0.9，Seq-KD beam5，Seq-Inter beam35且lr0.1微调，英德只生成约50%训练集Seq-Inter资料。 |
| 7/1323 | 全文及PNG，表1所有行/列。greedy、beam5、gold测试PPL、greedy输出序列概率是四类不同量。2×500 Seq-KD greedy18.9 vsbaseline14.7，beam19.0 vs17.6，同时PPL22.7 vs8.2；训练目标变了，PPL变大不阻止该翻译BLEU变好。概率集中是观察，不是“beam永远无用”的证明。 |
| 8/1324 | 全文及PNG，表2/3。GPU是GTX Titan X，手机Samsung Galaxy6，速度计source words/s。10×来自小学生greedy1051.3比大老师beam5的101.9。稀疏pruning后重训Seq-KD lr0.2再Seq-Inter lr0.1；13×参数与0.4BLEU下降涉及80%prune，不是蒸馏单独结果。 |
| 9/1325 | 全文。隐藏层回归预训练仅得到相近结果，没有声称一定优于logits蒸馏；字符表示结合蒸馏是后续方向。相关工作中各算法只计此页介绍，未冒充阅读其原文。 |
| 10/1326 | 参考文献全页。Hinton书目ID少一位，但本任务已直接固定正确1503.02531v1，未照抄。 |
| 11/1327 | 参考文献全页。包括DAgger、局部更新、minimum risk、pruning等联系；没有据此新增这些材料的全文状态。 |

## 图表完整记录与可复算条件

- 图1 p3：三种蒸馏接受的训练前缀与监督不同；用此结构解释“都用了教师，不代表同一训练目标”。
- 图2 p6：德→英单句的beam候选隐藏态t-SNE，green最高教师分、redgold、purple最高sim候选；不可拿平面距离当原空间或概率空间中的精确距离。
- 表1 p7：英德teacher221m（greedy17.7/beam19.5/PPL6.7），student84m（14.7/17.6/8.2）与49m（14.1/16.9/10.3）；泰英teacher47m（14.3/15.7/22.9），student8m（10.6/12.7/37.0）。全部Word-KD、Seq-KD、Seq-Inter及组合行已看；本书仅采用有教学意义的对照，不把所有表数转换成能力排名。2×500 Seq-KD+Seq-Inter为18.9/19.3；greedy序列概率7.6%，而单Seq-KD16.9%、baseline0.9%。
- 表2 p8：GPU/CPU/Android greedy，teacher4×1000为425.5/15.0/不可加载；student2×500为1051.3/63.6/8.8，2×300为1267.8/104.3/15.8。beam5对应101.9/7.9/不可加载、181.9/22.1/1.9、189.1/38.4/3.4。CPU具体型号未在该页给出，不推测。这里词不是现代分词器token，也不是batch吞吐与延迟完整报告。
- 表3 p8：teacher221m/19.5；未prune学生84m/19.3；prune50%=42m/19.3、80%=17m/19.1、85%=13m/18.8、90%=8m/18.5，全部BLEU用beam5且剪枝后重训。显示参数与倍率经过舍入，不能用显示的整数去要求每个倍率精确相除；稀疏非零数下降也不自动等于稠密存储或推理速度同倍下降。

## 将方法讲准确的推导

令教师P、学生Q，完整有限长度或含EOS序列概率依链式相乘。对固定gold序列y，−logQ(y)=−ΣlogQ(y_t|y_<t)，两个NLL形式相同。

真正序列CE为E_{y~P}[−logQ(y)]。利用期望分解，它相当于在**教师的前缀分布**下匹配后续条件分布。只给gold前缀喂P(.|gold_<t)做Word-KD，没有自动把所有教师可走到的前缀平均进去。

Seq-KD用δ_{ŷ}替代P，损失变−logQ(ŷ)。ŷ由beam近似搜索获得；beam最高分既不是P的全部概率，也不保证是全局众数。近似省掉反复存储整词表软目标，并允许离线生成训练文本，但也丢弃低概率模式与teacher不确定性。采样教师序列可以对序列CE作Monte Carlo估计；确定性mode不具有那项无偏性。

Seq-Inter还利用gold参考在beam内挑相似序列，本质选择条件与“教师最喜欢”不同。实验中K5/K35、alpha、lr、reference可用性都要写清。跨不同tokenizer的师生可以把老师生成的文字重新按学生词表分词做硬序列SFT；若要逐token KL，必须另解决同前缀、同位置、同事件空间对齐，不能只让两个张量长度一样。

## 保留的具体边界

原文p4把表1的1.3%表述为德→英，而表1与实验节明确英→德；主线采用表1和实验节的方向，或不引用该概率。泰英dev/test年份文字都有2012，本文不足以推断它们是否同一子集；不据此宣称全复现无泄漏。p8“50m out of84m约63%”无法直接复算，若教学需要比例应按明确数算约59.5%，或仅说词表相关参数占大部分；不复制63%。这些保留项只限本章会涉及的协议/资源数字，不扩展为上游全面勘误。
