# 1611：DrVideo原文、补读边界与长上下文预算

2026-10-17，从1ab9439b继续。已实际读CVPR2025正式正文11页和补充6页的全部文字及原页PNG；正文后三页、补充末尾为参考条目，不将它们所引论文算作通读。已读采用链路12文件1642行，另读时间编号辅助16行，共13文件1658行。未执行上游模型、API、视频下载、预处理或训练；只进行源码语法检查和本书原创资源算术。

## 固定资料与阅读证据

[正式论文](https://openaccess.thecvf.com/content/CVPR2025/papers/Ma_DrVideo_Document_Retrieval_Based_Long_Video_Understanding_CVPR_2025_paper.pdf)1734928B，SHA256 `4797236f04959d9b5a6ac85aad4200d2f5751f69867998ad0c5ef49eda217ec9`；[补充材料](https://openaccess.thecvf.com/content/CVPR2025/supplemental/Ma_DrVideo_Document_Retrieval_CVPR_2025_supplemental.pdf)1562343B，SHA256 `cadfbd8ca6be478de1b69c7fd33724f0b03c4a041be47458b53a6237212d9421`。链接由32e0d4实际CVF落地页取得，不把arXiv2406.12846另计一篇全文。

[Upper9527/DrVideo](https://github.com/Upper9527/DrVideo/tree/986d232133e9717a547905d32198f552ce202b5e)固定`986d232133e9717a547905d32198f552ce202b5e`（2025-08-11）。完整API树2021个blob，第一次打印过大被截断，1a7fc2改为只列根和采用链路；树文件已保存且未截断。仅缓存12源文件，没有下载2000余数据/第三方依赖文件。59a7ab另固定add_time.py；原主manifest仍列其当时未采集，新增manifest单独补身份，不回写旧采集事实。

510321启动采集，f1e0a3终态exit0，原56资产；加辅助文件为57。正文Poppler两条字体诊断留存，补充stderr空，17原页图全部实际看过。文字3a80e1/4a743b/8e35b5/f03840/da63e1；源码1a7fc2/53f268/3e3a21/c96af9/d861e8/00670b/59a7ab。40af67记录17逐页+13逐文件观察，manifest保持采集not_read。README只声明研究用途并要求注意各模型许可，不推定一套宽松再分发许可；上游快照全部留忽略目录。

## 方法在何处减少了输入，又在何处补回

主论文§3把采样帧或短片段转成带索引的短caption，再对每条caption嵌入与问题嵌入算相似度，取topK；这里retrieval指一段视频对应长文档的内部段落检索，不是跨视频库检索。关键帧再交VLM补详细caption或回答问题，更新文档；planning判断材料是否足够，interaction选择下一批需补读的帧及信息类型，最后作答。文档仍保留非关键帧的短描述，不是将除topK以外的内容全部删掉。

初步caption漏掉颜色、细字等属性时，重新访问原像素可能补回；初采样未覆盖的短事件，不能靠对既有caption反复改写恢复。论文提示与式4围绕既有编号帧选择，但发布代码还会根据数字seek原视频，二者真实对应关系须查索引。不能直接声称“所有遗漏都被检索回来了”。

planning的confidence是模型自报0/1，回答模块的1/2/3也不是经校准的正确概率。补充失败例展示描述失真沿规划传播到错误答案；生成解释可作为检查对象，不等于读取内部真实计算链。达到最大轮数后仍会回答，并非证明证据充分。

## 实验条件与不能外推的部分

主实验EgoSchema采用避免与EgoSchema来源重叠的重训LaViLa，MovieChat/Video-MME采用LLaVA-NeXT7B；采样分别.5/.5/.2fps。GPT4-1106-preview用于前两类，DeepSeekV2.5用于Video-MME，消融多用GPT3.5。正文方法段统一写GPT3.5，不能覆盖所有主实验配置。LaViLa处理4帧片段，LLaVA处理单帧，因此“一个caption”不固定等于“编码一张图”。

Video-MME长组报告无字幕51.7%、有字幕71.7%、只字幕68.5%；字幕按采样帧匹配。不同信息通道、视觉模型、LLM和帧预算的表格不能当严格等预算能力排名。MovieChat开放问答使用Gemini-Pro作裁判，不能同四选一准确率合并。所有数值都是作者报告，不是本书复测。

K5/10/20消融和采样.25/.5/1fps显示并非越多越好；只支持作者数据和模型设置，不能得出普适最优K=5或.5fps。正文图3的迭代数消融去掉planning并人工固定轮数，补充才说明这一条件；不能从图直接推断自动停止器的行为。补充另报最大2/5/10轮的结果，但没有逐题置信校准或多随机种子误差条。

正文案例图先insufficient后sufficient，邻近文字一处写反；式4要求新增N<K，案例初选/再补均5帧，描述边界不一致，未硬合成同一精确配置。补充示例实际33分钟，不能按泛称hour-long写成60分钟。表7把DeepSeek API使用和模型开放性质混在分类中，且若干引文不是精确型号；本书不据它制定家族许可结论。

资源部分只给作者单RTX4090、最低24GB及temperature0等声明，没有完整预处理时间、所有调用数、逐阶段token或费用账单。训练免费参数更新与运行免费不是同义词；本书不把此配置当任何环境均能运行的承诺，也未据它发起云消费。

## 发布代码与论文的差异：采用原理，不掩盖运行缺口

| 采用链路 | 固定代码行为 | 对讲解/后续复现的影响 |
|---|---|---|
| main.py51–69/126 | 每题构造Chroma，OpenAIEmbeddings无固定型号参数，topK=20 | 与论文默认K5不同；不能据辅助旧FAISS模块推断这条路径已做持久缓存 |
| main.py72–111 | `frame`整数解释为秒，按`(frame-.5)*avg_fps`索引seek | 没有使用原PTS；编号须通过明确映射解释，不能把采样序号当秒 |
| add_time.py | caption列表只加i+1序号 | 并未提供fps/时间映射；原数据库未下载，不能证明真实发布样本必然错位 |
| main.py123–180 | 初次VQA追加，后续dict.update覆盖；上下文对字符串key排序 | 旧描述可能被替换，1/10/2是字典序，不默认等于时间序 |
| prompts.py186–246 | judge/find写3分钟180帧，find最多3帧 | 补充提示写90帧；提示约束不是代码全部强制的边界检查 |
| main.py136–178 | 最多2轮；类型列表主要追加A；解析None后还调用.get | 最大轮数不能覆盖格式/工具失败处理；本书设计需保存实际终止原因 |
| model.py35–80 | 异常递归重试/BadRequest换模型，time未导入；usage只保留最后prompt | 不能用于精确整链费用和固定型号的比较，且没有实际运行这些路径 |
| eval.py10–27 | pred=-1不计valid/correct，但仍除len(data) | 与之前Video-MME有效分母不同；dataset已筛掉缺narration UID仍需独立全题清单 |

77f4ea对原12文件中的10个Python文件仅做ast.parse：9通过，`models/blip2_model.py`第23行孤立elif实际SyntaxError。记录在`research/video-drvideo-source-inspection-v1.json`，原件未修，未尝试导入或补依赖。README可下载不能当可直接运行的证据。其他静态疑点只记采用边界，没有扩张成修复整个上游/所有第三方代码的任务。

论文时间/模型/数据条件与发布实现分别保存。本书自己的实验设计将用明确的源时间映射、追加式证据记录和预算上限；这些是作者设计，不声称原DrVideo已具备。

## 长上下文算术与本批写作

77f4ea重读固定Qwen3-VL-2B配置（revision89644892，1505B/SHA256 `bec4b3d446efa05807365c9e1cec03ac590836879d02f3a6da879971154bdd3b`）。7dcf68只做标准库算术：固定处理后448²、patch16、时域2、空间合并2；7200帧得705600视觉token，2048帧得200704。没有运行处理器自动缩放/采样，不声称实际模型接收了这两种输入。

同配置28层、8个KV头、head_dim128，假设batch1、每标量2B、未压缩的全序列KV，得到每token114688B；32768/131072/262144长度分别3.5/14/28GiB。这里不含权重、视觉编码器、激活、临时张量、allocator或量化/卸载/共享；是设计核算，非显存实测。脚本与结果为`research/check-video-long-context-budget-v1.py`和`research/video-long-context-budget-v1.json`。

第6节将从这些有界事实展开：信息经过不同压缩环节后如何丢失，分段索引与回查为何要保留源映射，迭代自报充分为何不能代替验收，离线文档缓存/在线状态/KV为何不同，及预算如何分开计算。第7节和旧实验保持，剩余第5节审校、TimeSformer C、D完整设计、六解答/交互/全章和整书验收继续。
