# 博客图表实际阅读台账

2026-09-20。来源均为 `https://thinkingmachines.ai/blog/on-policy-distillation/` 当前固定 HTML，HTML SHA 与全部原图 SHA 见 `research/manifests/onpolicy-engineering-figures.json`。获取清单中的 `acquired_not_yet_visually_verified` 是获取当时状态，未改写历史；本台账记录后续实际查看。

15 个原始资产：14 个 SVG 与 1 个 PNG。14 幅正文图另加封面。使用本地 view_image 逐幅查看 PNG 或 SVG 的 sharp 预览；前几幅另在浏览器查看。预览采用字体回退，少量装饰和算式文字裁切，原 SVG text 字段已另提取并核对。没有改图、没有插值出新的实验点，没有将估读值当作精确数据。

| 原资产文件名 | 实际阅读观察及边界 |
|---|---|
| distillation-cover.svg | 词语替换的封面设计，强调自己的错误轨迹；无实验数据。字体回退裁切已用 SVG 原标签核查。 |
| prompt.svg | 题目5+(2×3)，正确答案11；先给问题再比较教学方法，适合借鉴解释顺序。原表达已用SVG标签核对。 |
| reinforcement-learning.svg | 学生先做5+2再乘3，得到21；整条错误轨迹只收到结果奖励0。此图是结果奖励RL示意，不能涵盖所有过程奖励RL。 |
| off-policy-distillation.svg | 教师先乘再加得到11；颜色和百分比是学生给教师轨迹的条件概率。不是教师置信度，也不是每步KL。 |
| chess.png | chess.com局面与Qe2评价，棋局画面显示0.00及brilliant标记；是逐步反馈的类比，不是该论文的训练数据/指标。 |
| on-policy-distillation.svg | 学生仍走向21，教师对它的实际token给条件概率；早期错误处分数低，后续在错前缀下仍可能很合理。补核全部13个token/概率标签。 |
| example-kl-illustration.svg | SimpleBench冰块例子：正确B=0，学生选C=20。Qwen3-4B-Instruct-2507学生、235B-A22B-Instruct-2507教师；红色突出not/melted/removed等分岔。图明确说明response前部截断；不能称完整原始轨迹。 |
| experiment-off-policy-distillation.svg | Qwen3-8B-Base在OpenThoughts3上的full/r128/r32三曲线，400K附近full约60%。延伸到2M的虚线是外推，不是完成训练后的点；横轴对数。 |
| experiment-on-policy-distillation-loras.svg | 三子图从各自SFT起点接OPD；full约60→70、r128约54→64、r32约47→64。13→6是百分点差。横轴是additional compute，不能当作从零总训练费用。 |
| experiment-personalization-midtrain.svg | 文档混合比例与私有QA、IF-eval的取舍；高文档比例改善知识但破坏指令行为。阈值是这个模型/数据/训练实验现象。 |
| experiment-midtrain-if-eval.svg | 0/20/40/60/80/100%文档比例，最多约500M混合token；不同混合均下降，LR衰减后略回升，没有恢复到原基线。 |
| experiment-midtrain-lora.svg | 80%文档设定比较full/r128/r32，不是正文表的70%条件；LoRA学得少、仍会忘。不能混用两个条件的数值。 |
| experiment-self-distillation.svg | 无额外SFT的Qwen3-8B-Base起点，RL教师r128约70步，蒸馏低于10步达约29%AIME；学生rank128/32/1。图不含训练教师的成本，KL near-zero不证明所有前缀都一致。 |
| experiment-self-distillation-multiepoch.svg | 单prompt共20步×256=5120样本，对照为64prompt×4或每batch一个prompt；右图明确training KL。反复同题使training KL更低不代表泛化更高。 |
| experiment-sft-on-policy.svg | Qwen3-32B对自身T=1采样做SFT，forward KL升高后随LR衰减下降，IF从约85降至约75.5、后回至约79.5。有限批次漂移是解释，不是全场景定理。 |

4 个 HTML 表已全文核：

1. 三方法按采样来源与信号密度分类：教学简化，sparse RL指当前结果奖励设置。
2. Qwen3技术报告表21的转引：SFT AIME55/GPQA55.6，+RL67.6/61.3/17920GPUh，+OPD74.4/63.3/1800GPUh。本轮核了博客转引，未重读Qwen3原报告，不把这条记成独立核原表。
3. 作者FLOPs表：400K初始化单列；2M~70%明确extrapolated；OPD成本/teacher实际型号及分母见notes.md与算术JSON。
4. 私有QA/IF表：18/85、43/45、36/79、41/83；蒸馏后83仍低于初始85。

Recipe 的唯一表有6条可用检查点链接，已阅读所有行；没有调用接口确认其可下载性、参数身份、状态或数字。Loss overview 的比较表与 IS 的输入/输出条目已读，不代表全文通读所有被链接的PPO/CISPO/DRO子页。
