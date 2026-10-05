# BGE历史wrapper源码核查与Lab89编码路线决定

2026-10-05，root。模型保存元数据记录ST2.2.2，因此定点读取该历史版本，不把它当当前推荐安装版本。上游UKPLab链接重定向至huggingface/sentence-transformers；v2.2.2解析为commit `f38e91e1e505fb338f03ad80a2f2b473569c7591`。32b78e获取三个源码文件，未安装/导入此库。

实际阅读：

- `sentence_transformers/models/Transformer.py`：全部143行，ae738c；6448B SHA `d0f53e821afbc4de0e9fda86c98a607db03dd1215693a578c141a01592f94800`。
- `sentence_transformers/models/Normalize.py`：全部文件，ae738c；566B SHA `78f20d12fdf49e6ac1242902de68fc7c135ba76b80268496d8bb3bcda3c77c90`。
- `sentence_transformers/SentenceTransformer.py`：**只读20–211、315–326、810–843行**，5b6ab2；43904B SHA `0a182bdeb6f6567d07339c674fb312d5767f0388fc05ab3186143b4fd1347293`。范围包含完整constructor、encode、tokenize、_load_sbert_model及少量邻接文字；不声称整文件或整个包通读，未读_pooling实现。

## 两处配置疑问已由静态源码解释

1. `_load_sbert_model`依据modules.json按序调用各module.load；Transformer.load找到sentence_bert_config.json并将其作为constructor参数。因此此模型的wrapper会取得do_lower_case=true。
2. Transformer.tokenize先对字符串执行 `str(s).strip()`，然后在wrapper旗标为true时执行 `s.lower()`，最后才传给AutoTokenizer。小写处理发生在tokenizer外面，故不与tokenizer_config的false互相抵消。它们控制两个阶段；相同模型名下，直接AutoTokenizer与历史ST入口可能得到不同的输入/token IDs。
3. Normalize.save为空操作，Normalize.load直接返回Normalize()，不打开input_path。因此缺少2_Normalize/config.json在这个版本下有明确合理解释，不需要虚构或补下载该文件。
4. modules.json含Normalize，故模型forward本身包含归一化；encode的normalize_embeddings=false只关闭**encode末尾那次可选归一**，不能据此声称最终向量未归一。
5. encode先eval，按长度排序组batch，tokenize后no_grad前向，再恢复原序。这个排序与padding流程影响运行组织；本书只据已读代码记录，尚未做数值等价比较。

边界：这是对**固定历史版本和固定模型配置的静态推论**，没有执行ST、没有核所有当前版本；没有断言两条路径在纯中文输入上必然不同，亦没有给出未经运行的token ID差异。

## Lab89路线决定：显式直接Transformers编码

第一份真实模型路线采用AutoTokenizer+AutoModel的直接入口，固定模型commit及权重身份；不依赖隐式ST模块加载。下列是设计决定，后续完整fixtures/依赖版本冻结前不实现，不算已运行：

- 原始query、Lab87 search_text原文逐字保存；应用只以strip结果判断是否全空白，**传给tokenizer的正文不主动trim、不lower、不NFKC**。tokenizer内部规范化属于固定tokenizer身份，需保存实际token IDs和offsets。
- query输入为中文检索指令“为这个句子生成表示以用于检索相关文章：”+原问题；资料端为原search_text，不加检索指令。前缀作为应用文本组成，保存前缀长度及来源正文边界。
- do_lower_case=false明确沿用该tokenizer配置；后续若增加lowercase对照，使用独立profile与输入身份，不能与主索引混用。ASCII大小写和Unicode长度变化要有fixture，不能只靠纯中文例子掩盖差异。
- tokenizer优先固定可输出offsets的BertTokenizerFast，版本和vocab/tokenizer文件SHA待选；特殊token加入规则、pad方向、truncation方向需在冻结前具体核实。最大长度512包含CLS/SEP及前缀。保存截断前token数、被保留token/offsets及原文未覆盖范围，不能用tokenizer.decode重建原文代替索引。
- encoder用CPU float32、eval+inference_mode、禁远程自定义代码、加载已校验safetensors；只做前向，不训练、不调用API。软件版本与支持当前Python的wheel必须先核实再安装，不能把模型保存时torch1.13/CUDA版本当本地版本。
- pooling明确取最后一层CLS位置 `last_hidden_state[:,0,:]`，不取pooler_output、不换成mean；归一同时适用于query与资料。保存原始CLS、归一向量及范数；非有限/不合维度/零或近零范数拒绝规则由fixture固定。
- 最初用允许集合精确点积扫描；稳定同分按chunk_id；结果显示实际分数及来源定位。单位向量点积用作cosine的数值实现，浮点误差范围需声明，不能静默截断掩盖错误。
- 完整空间身份至少包括模型revision与权重/词表SHA、库版本、query/doc输入规则、case/prefix、max_length、pooling、normalization、dtype。query与doc的不同前缀本来就是一个成对合同，不要求两个输入recipe的哈希相同；要验证兼容的profile对。

这是书中选定的一条可审查路径，**不声称复现了模型卡所有SDK示例或与历史ST逐位等价**。若实际tokenizer/权重加载暴露问题，先记录与修订冻结合同，再实现，不靠改期待答案掩盖。

## 下一步尚需固定

从模型树取得vocab/tokenizer实际文件与revision身份；选CPU推理依赖并核分词输出；保存原创完整query/文档fixture、长输入和异常矩阵；明确CPU/单卡/多卡路线各自仅设计还是实跑。几何例子可以独立先做，不需要模型包；真实检索效果只能来自后续真实向量，不能手填。
