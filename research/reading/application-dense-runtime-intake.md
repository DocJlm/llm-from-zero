# 1507 CPU环境与分词资料：输入冻结前记录

2026-10-06，root。上一Goal回合为progress：三批提交eda6bf4/3d0d1e0/6902adb已push，当前工作树起点干净。全书目标不变、未发布。

本轮已写1507前三节候选 `application-dense-course-candidate.md`，21358B/SHA `0ea92e0333437b61fd3460db2e1a8388f04c08a941c44493bb91390182ccb466`。未接入网站、没有4–8节与六题，不把草稿当完整页验收。配套Lab89尚未实现。

## 依赖取得范围

查官方PyTorch previous-versions页面的2.9.1安装段，支持CPU索引 https://download.pytorch.org/whl/cpu 。没有宣称读完1975行全页。Transformers4.57.3 tokenizer文档入口web open返回Internal Error；不能记作已读规范，后续使用锁定版本实际源码与执行核对。

从官方torch索引选中CPython3.13 Windows x64 CPU wheel，SHA `404a7ab2fffaf2ca069e662f331eb46313692b2f1630df2720094284f390ccef`。该索引链接指向download-r2.pytorch.org。首次de5ec6因脚本仅允许download.pytorch.org而拒绝，784a58检查官方原HTML链接后明确允许官方r2主机；75a678完成准备。没有改成未知镜像或省略哈希。

选定torch2.9.1+cpu、transformers4.57.3、tokenizers0.22.1、huggingface-hub0.36.0、safetensors0.7.0、numpy2.3.5；用于固定一个已核有对应安装包的实验环境，不声称最新推荐。PyPI精确版本元数据已核requires_python与wheel可得性；模型保存时版本不当安装要求。

在独立 `.venv-dense/` 创建环境（已加ignore），不改原Lab环境。pip dry-run5309ed/session1072、完成0a3e61；总32依赖的实际wheel/version/SHA写入 `research/application-dense-runtime-resolution.json` 和 `research/requirements/application-dense-win-cpu.lock.txt`，**此锁仅当前Windows/CPython3.13平台**。后续安装24109仍按真实进程结果记录；本笔记起写时尚未确认完成。无torchvision/torchaudio/GPU包需求。

## Tokenizer固定快照与静态读取

BGE模型revision7999e1d3359715c523056ef9478215996d62a620，两文件均对照此前模型API元数据核大小与Git blob：

- tokenizer.json：439125B，SHA `48cea5d44424912a6fd1ea647bf4fe50b55ab8b1e5879c3275f80e339e8fae26`。
- vocab.txt：109540B，SHA `45bbac6b341c319adc98a532532882e91a9cefc0329aa57bac9ae761c27b291c`。

4a4b24实际读tokenizer.json除整个词汇映射之外的全部结构，以及WordPiece模型的类型/UNK/prefix/max字符数。BertNormalizer：clean_text=true、handle_chinese_chars=true、strip_accents=null、lowercase=false；BertPreTokenizer；单句CLS+A+SEP，句对CLS+A+SEP+B+SEP，B的type_id为1；WordPiece继续符号##、max_input_chars_per_word=100。文件默认padding/truncation均null，不意味着调用不能设置；需要运行核已选参数。

特殊ID为PAD0、UNK100、CLS101、SEP102、MASK103。**没有逐词通读整个词表**；做了完整字节与映射核对。第一次以splitlines计得21130且不等，并非词表坏了。267490查出词条内有两个U+2028；以真正LF分隔、去掉末尾空项后21128条，与tokenizer.json词汇映射逐项完全相等。这是读取方式的修正，源字节没有改。

## 待运行的分词probe

`research/inputs/application-dense-tokenizer-probe-v1.json` 保存14条逐字文本、3条明确重复生成规则、一个大小写对照和一个句对模板。输入先提交，尚未写计算脚本。意图检查：

- 普通/首尾空白、ASCII大小写、组合重音、U+2028、NUL、非BMP字符和emoji的token IDs与原文offset。
- 用户文字里出现CLS/SEP/PAD/MASK时，输入字面特殊符号与模板加入符号怎样区分；不靠“ID为PAD”自动判断attention mask。
- 长文档和带query前缀的长问题：512总长度是否计入特殊token与前缀、哪些原文token被截去。
- 空串/全空白可能仍产生CLS/SEP，不等于应用应把它当有内容的资料；正式Lab应在分词前明确空输入政策。
- 手工套用历史wrapper的strip/lower，只比较同一tokenizer的实际token IDs，不运行历史ST，也不猜模型输出。

尚无权重下载、模型前向或检索排序。运行结果只用于闭合输入合同，不能拿这些分词观察当完整Lab89通过。继续需要freeze完整应用fixtures，再实现检索。
