# 真实分词检查：范围、失败修正与采用结果

2026-10-06，root。输入在dac329d先提交，SHA `aac50f2a17654885fa208be0b3fde2a3b5c7a2d3b85f82364d16b1728e6af4b1`。实际运行的是固定BGE tokenizer，不是人工词项分析器；**没有模型权重、模型前向、训练或检索质量评测**。

## 实际环境与来源

独立.venv-dense安装32项依赖于df1aa3完成exit0。pip check在690655返回No broken requirements found；同进程60115于1211bc确认torch2.9.1+cpu、CUDA版本null、transformers4.57.3、tokenizers0.22.1、BertTokenizerFast、vocab21128、right padding/truncation、lowercase=false。完整锁和实际选中wheel哈希在runtime-resolution与requirements锁中；不是跨平台通用锁。

分词加载使用绝对本地模型目录、local_files_only=true、trust_remote_code=false、use_fast=true、do_lower_case=false。核五份模型文件的SHA和大小，再确认全部32依赖实际版本与锁一致。原Lab环境没有更新。

当前安装的Transformers4.57.3源码，在d3076f只读了：

- tokenization_bert_fast.py 75–116行，完整constructor：将do_lower_case、strip_accents、tokenize_chinese_chars交给上层；必要时重建backend normalizer的三个字段。未读整个文件或tokenizers Rust实现。
- tokenization_bert.py 31–40行，完整load_vocab：readlines后仅rstrip LF。这与本轮纠正词表计数的方法吻合；不是整个BERT源码通读。

模型tokenizer.json结构采用范围沿用runtime-intake；词表做完整映射核对，不标成逐词全文阅读。

## 两次执行及真实修正

第一次d4d2b2生成 `research/results/application-dense-tokenizer-v1.json`。结构检查通过，但d3076f回读14个短输入所有token行、长输入首尾及全部overflow、句对和batch后发现：诊断字段literal_special_id只检查“ID属于special且非模板”，误把GPU产生的UNK等也称成原文的字面特殊字符串。**该注释字段不采用**，不把结构检查通过扩大成记录所有语义都正确。

289ac2按报告SHA保存原v1源码为 `application-dense-tokenizer-v1-source.py`。修复后：

- special_id_from_content仅说明这个special ID来自内容位置，可包含自动产生的UNK。
- source_literal_special同时要求原文slice与特殊token字面串相同；才能区分输入的[PAD]与普通词得到的UNK。

第二次c80f42生成v2，另检查GPU例没有字面special、literal-special有3个、literal-mask有1个。c1dbf1逐项核17组编码、1131条保留位置的原始字段均与v1相同；仅纠正注释分类。pair、batch和大小写对照也相同；两个报告分别绑定各自真实源码SHA。正式采用**v2**，保留v1、原源码及修正原因。

## 逐例结果与教学含义

| 输入 | 实际观察 | 采用边界 |
|---|---|---|
| 学习率：0.1。 | 全部10token含CLS/SEP；正文8token，标点、小数点各有位置 | 本例不是“一个汉字永远一个token”的普遍规律 |
| 前后空白包围同句 | token IDs相同、原文offset向后移2；末尾换行没有内容token | 相同IDs不代表原文字节相同，不能丢原件定位 |
| GPU gpu | IDs为[101,100,9483,102]；GPU对应UNK，gpu有词条 | do_lower_case=false会保留这个差别；不能称两入口同名必然相同 |
| GPU GPU | 两处GPU分别UNK | 相同未知ID丢失词形区别，不代表原词语义一样 |
| é / e+组合重音 / e | 前两个分别UNK，offset为[0,1]与[2,4]；e是独立词条 | 不做应用NFKC也不保证每个字符可编码为独立已知词 |
| 甲+U+2028+乙+LF+丙 | 三字内容token，offset分别[0,1]/[2,3]/[4,5] | 行分隔没有内容token，不等于输入右截断 |
| 学习+NUL+率 | NUL清除，率offset仍[3,4] | clean_text在tokenizer中执行，源字符偏移仍需按原输入核 |
| [CLS]学习率[SEP][PAD] | 额外包模板CLS/SEP；字面CLS/SEP/PAD的special_tokens_mask为0，内容PAD位置attention_mask=1 | 不能以ID==0推定padding；模板标记、内容字面与补齐三个概念分开 |
| 甲𠀀😀乙 | 非BMP汉字与emoji分别UNK，offset[1,2]、[2,3] | 这组实际offset按Python码点可回切，不能拿UTF16代码单元数直接换用 |
| learning_rate | learning、_、rate三个token；未出现##子词 | 名称为wordpiece-continuation的fixture只观察此输入；**不能据它宣称已测到继续子词** |
| 带指令的问题 | 前缀19码点/19token；问题9token；合计30含CLS/SEP | 19是这条固定前缀的实测，不是所有指令开销 |
| 空串 | 仍有CLS/SEP两个token | tokenizer可编码不代表应用应收作有内容文档 |
| 仅空白 | 同样CLS/SEP | 应用空白判断须在加query前缀之前做 |
| 学习率是[MASK]。 | 原文[MASK]保持special ID103，source_literal_special=true，模板mask=0 | 它是原文的一部分，并非本次执行了MLM训练 |
| 511个甲+否作为文档 | 514→512总token，丢末尾甲和否；保留510内容token | 序列限制含两个模板位置 |
| 同一长文作为query | 533→512，丢20个甲和否；保留前缀19+原文491token | prefix挤占可用正文长度，不能只对原问题数512 |
| 连续101个a | 整词成为一个UNK，offset[0,101]，总3token | 这是WordPiece每词100字符限制，不是模型上下文截断；truncated=false |

大小写对照把同一文本先用Python strip/lower变为gpu gpu，得到[101,9483,9483,102]。它确实不同于原输入的IDs；只改变外层文字，不曾运行ST或比较向量。

句对“甲”“乙”实际IDs [101,4508,102,734,102]，type IDs [0,0,0,1,1]；两个序列各自offset从0起。因此真实句对offset需要sequence身份，不能用本章单字符串偏移公式盲套。本章query前缀是拼在同一个字符串中，不使用text_pair。

四条batch补到30位置，mask对应有效长度10/8/2/30；所有补齐位置ID0、mask0，但字面[PAD]也为ID0且mask1。实际attention_mask有区分，程序必须沿用它。

## 对Lab89合同的决定与未完成项

- 保存原文、编码输入、IDs/mask/type IDs、模板标记、offset与保留/溢出信息；无外层lower/trim的主路线继续显式写入身份。
- 先拒绝原query全空白，再加前缀；全空白资料不参加编码/排名。标记规范化后无内容的输入，不能把CLS/SEP当正文。
- literal special可在tokenizer中作为内容出现，是否在正式应用允许需明确；无论选择哪种，都不能按ID==PAD自造mask。UNK本身不是“用户注入了[UNK]”。
- 先用本地精确扫描建立参照；本probe未下载权重，不能给出任何语义排序、CLS向量或效果结论。
- 连续子词的覆盖仍需真正出现##的输入；不把一个名字漂亮但没触发分支的fixture算成覆盖完成。正式fixtures冻结时加入相应实样。

阅读范围为17条原始输入及所有短例token行、长例边界/overflow、pair/batch；中间大量重复“甲”的行通过程序核对，不声称人工逐行阅读了1131行。尚未完成独立审查或完整Lab89。
