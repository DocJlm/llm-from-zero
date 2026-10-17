# Qwen3-VL-2B输入合同与C2执行前材料

2026-10-17，从私有b4dc341beeb66155d98fa0f6c7a97d3c6e922001接续；517c8c/5967c4核本地洁净。上一批八小节及20页选读是真实进展。本批补实际型号与继承路径，冻结材料后才允许C2首次执行。没有新Qwen模型、处理器或分词器运行。

## 型号身份与文件范围

官方[Qwen3-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct/tree/89644892e4d85e24eaac8bacfd4f463576704203)固定89644892e4d85e24eaac8bacfd4f463576704203。1320db先保存API metadata与清单，f05aba采集脚本终态完成，10个白名单模型小文件与3个Transformers基类文件合计11669373字节；没有请求safetensors或任何权重。10个模型文件逐一匹配API给出的字节数及Git blob SHA1，另存SHA256。

该型号没有独立LICENSE文件；模型卡frontmatter与API cardData声明apache-2.0，不能写成已经读取了不存在的模型LICENSE。代码原许可头与此前Qwen/Transformers的LICENSE缓存保留；本批不分发上游小文件、模型卡或源码。

35f304读config、图像/视频预处理、generation全部JSON及展开的完整聊天模板；2d7b6d读tokenizer_config全部字段，内含模板与独立chat_template逐字相同，不重复计算模板。e12a60读README192行全文及示例，外链架构图/性能图未查看，不增加图表或报告全文计数。README中4.57.0未发布的注释是历史状态，不能据此覆盖已安装4.57.3；其中宣传性“全记住”不作本书结论。

实际2B配置与通用构造器不同：视觉深度24、宽1024，DeepStack索引5/11/17，输出宽2048；语言28层、2048宽、16Q/8KV头、每头128、MRoPE24/20/20、最大位置262144。图像size65536/16777216，视频4096/25165824；视频配置没有另写fps/min_frames/max_frames，继承类默认。实验必须保存合并后的有效配置，不能只保存某一份JSON。

## 基类与模板实际选读

Transformers固定47b0e478的video_utils、video_processing_utils、processing_utils以及补充的Fast基类/图像Fast类共5文件与安装文件逐字节相同。阅读为精确范围，详见同名JSONL；合计1372行，不称五文件全文。

VideoMetadata只是字段容器，timestamps由frames_indices/fps推算；没有在构造器里检查索引长度、顺序、fps正数或真实PTS。没有metadata时make_batched_metadata构造0起连续索引、fps=None。数组再次采样会替换metadata.frames_indices，原来保存的原片映射不自动合成；zip(videos,metadata)会按较短一侧结束。这些观察说明项目适配层需要明确数量与已抽帧状态，而不是用“API没报错”作为完整输入证据。

形状分组以T/H/W为键，处理后按原索引恢复。C2因此安排A形状/B形状/A形状三个视频，不能只测同形状的一对。RGB归一化的Fast路径融合缩放：mean/std先乘255，随后float32归一；与数学上的2*x/255-1一致，但运行时容差按float32设置。坐标编号路线明确关闭归一化，不把超出255的编号说成真实RGB。

ProcessorMixin的_merge_kwargs把flat/各模态参数与默认值合并；相同字段在两处传入会报错。apply_chat_template在tokenize=False时只渲染模板，不加载媒体；C2用这一入口后手动传作者数组。_check_special_mm_tokens只比较展开字符串与编码结果中的特殊token数量，可以发现截断丢token，但不证明数组/样本/时间与占位顺序一致。

之前在Qwen3辅助计数函数中定位了merge_size只在图片分支赋值的问题；本次进一步发现已固定视频处理器与所查Fast基类中没有get_number_of_video_patches，直接调用可能更早触发AttributeError。因此O01冻结这一具体预期，不注入假方法去触发后面的分支。它仍是静态分析的待运行假设，不记成已复现故障。

## 分词器数据核查及作者检查修正

tokenizer.json、vocab.json和merges.txt没有逐词语义通读。b65669只做标准库结构比较：151643个词表条目相同，151387个合并对相同，26个added token记录与配置相符；模板副本相同。读取了完整预分词器/规范化/解码器结构和C2用到的少量词表项。它不调用实际tokenizer，也不保证任意输入的分词结果。

这项作者检查经历两次失败，已保留在video-qwen3vl-tokenizer-structure-v1.json：9d8bcf错误地把所有#起始行当注释，丢掉合法合并对；b2830b随后错误地假定有版本标题行。实际第一行是合并对“Ġ Ġ”，文件没有该标题。修正为逐行保留全部合并对，包括96个#起始对后通过。源文件没有改变；这不是上游分词器运行失败，不能混入C2首轮结果。

C2所用Q、A、user、assistant、换行和秒数字符的ID从词表读取；生成器据模板写出完整预期序列。材料检查按词表拼回文字，尚未由真实BPE编码验证。若未来首轮tokenizer输出不同，须保留失败并调查，不能悄悄替换这份预期。

## C2冻结范围

四原件为labs/107-video-time-evidence下的C2_QWEN3VL_SPEC_V1.md、author_qwen3vl_c2_materials_v1.py、qwen3vl-c2-inputs-v1.json、qwen3vl-c2-expected-v1.json。

299caf只执行标准库材料生成器：17正常项、3上游限制观察、14项目拒绝项；expected有172032个完整坐标/RGB参照标量。9e2e80材料检查58项通过，使用与生成器正向坐标循环不同的扁平索引逆变换逐标量核对，并检查模板/token文字、位置、均值和显式错误合同。它们不是C2运行，也没有导入NumPy/Torch/Transformers。

C2覆盖真实视频处理、模板/分词/占位、缺fps、舍入碰撞、列表副作用、非方形位置与左右padding、交错频率标记、DeepStack仅视觉位置，以及指定小注意力组件的组隔离反例。只有注意力小组件使用宽4/单头/完全指定参数，明确与训练好的2B模型区别；其他方法按已固定真实实现调用。全部权重推理和完整训练仍归D实验设计，不在本批启动。

接下来先核四原件已在私有远端，再实现独立core/runner。首轮只能进入新results/qwen3vl-c2-first-v1，保存全部输出及失败；A/B/C1不重跑。报告剩余22页、评测原始协议、第6–8节、其余C/D、六解答与正式站点保持待办，全书Goal保持active。
