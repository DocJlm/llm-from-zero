# Lab102生成与评分审查

2026-10-16。从7dc75d87ad6ca812e354b76dcffd67a8b3988e5f干净基线继续，上一轮为progress。完成生成专用输入、输出边界检查、严格评分及CLI；另外起草1606导语和第1—4节。没有执行模型生成、预训练forward、LoRA、多GPU或付费API。

## 规格与接口

evaluation-spec-v1.json、scoring-cases-v1.json先于生成/评分实现保存，包含9个prompt约束、10个输出边界、32份具体评分文字和独立汇总预期。Q34–36为驱动新增的预测记录接口保护，不冒称它们也在原32份手写预期内。输入仍是原55文件和已绑定作者规格，未改原答案/证据。

generation_io.project_request只从record投影id、去掉最后assistant后的messages及有序image_order；prepare_prompt严格拒绝额外answer/evidence字段，只接受末尾user的条件。Encoder初始化在此只获得assets/annotations，不拿records/preferences或目标答案。模型可见模板只含用户/历史消息与实际图像。最终目标另外由原审核证据建立targets.json。

生成使用真实固定模板、processor和M-RoPE函数，无权重；generation_array_inputs只选择IDs/attention及有图时的pixels/grid，位置/offset作为审查数据，不直接当静态generate参数。GenerationConfig实际构造并validate，明确贪心、beam1、64新token、pad151643、EOS151645/151643。

## 首轮真实执行

d2b54a启动session46624；3dbb68终态exit0，55/55通过。39个prompt长度55–340，全部与已保存训练序列末助手答案起点逐ID一致；图像patch/grid及前缀三轴位置逐值一致。不是把训练数组直接截一段后当成新的processor实测：本轮重新构造无答案请求并实际处理，再与旧数组对照。

最长G01-R3 prompt340，预留64后404，预算404等号接受、403拒绝。混合左pad的T01-R1/G01-R3/G01-R6实际长55/340/143，统一宽340，图像patch区间0:0、0:720、720:960，grid区间0:0、0:3、3:4。旧数据36、编码312和tiny22项没有重跑。

I03拒绝带answer的request，I04拒绝末尾assistant，I05拒绝顶层图序改变；I09修改源记录最终答案和证据后，request投影完全不变。历史assistant属于协议指定的作者转录，保留在条件中，不称它们是本轮模型回答。

## 输出截取测试不是模型生成

驱动把作者答案实际分词、加EOS并补pad，与实际左pad输入拼接，构成authored-full-generation-fixture。D01对三个行一律从宽340之后提取，分别获得原作者JSON、DETAIL句和区域JSON。前两行真实内容各5token+EOS，第三行18token+EOS，返回后缀宽统一19。短行后面的pad保留在raw_decode，clean text只含正文。

decode_sequences先核完整输入前缀，再看EOS。改前缀、短于64无EOS、EOS后非pad、正文角色/视觉特殊token、零新token、行数不等、超过64、词表外ID分别拒绝。恰64个普通ID且无EOS保留finish_reason=length；这些是作者构造的X，不是模型重复故障。正文控制标记不能经skip_special_tokens消失后冒充有效答案。

cd6fb4实际读I06/I08/D01/D03及多个评分细节。未把decode成功、生成配置构造成功或作者拼接输出说成模型能正确看图。

## 字段、格式与分母

score_predictions.py的目标字段取原冻结evidence；不是从候选回答推断答案。字段题比较column/value；比较题比较page/difference；双图比较first/second；区域比较page/row/column/value。G01-R3最终轮是DETAIL字段题，依据最后evidence.kind，而不是记录级history_compare名。

Q03的DETAIL是18格式可解析，column=false/value=true，因此不成功。Q12合法JSON调整键序和空白，raw_exact=false而全部字段正确；Q13数字38正确但page错误，保留各字段结果。bool/浮点整数、重复键、NaN、额外字段、数组、代码围栏等不能满足对象合同。文本不裁空白、不做NFKC、不搜索正确子串；前导零是规格明确允许的ASCII整数写法，因此VALUE是018字段可对而raw_exact不对。

未解析时supported_fields/factual_all为null，不作普遍语义裁判。规范未知回答通过；“无法确定。”与自由弃答文字留manual_review，不在看到输出后扩成功集合。“不是无法确定”仅标mention_needs_review，不能按子串判误弃答。Q27即使length残片字面等于答案，normal_completion和success仍false。

39条原作者标准答案全部通过，属于材料/评分一致性检查。另一个事前汇总例：G05-R4换成对调图序答案、G06-R6写明确的作者OOM占位、T03-R1缺失。实际保留39注册分母，37正常完成、36成功、1error/1missing；train/dev/test成功25/6/5，总体36/39、正常结束条件36/37。这里的OOM并非硬件实测，36/39不是模型准确率。

cd6fb4还实际运行独立CLI，输出results/authored-scores-v1，结果与汇总预期一致。CLI验证targets与当前冻结资料、prediction envelope的目标digest和kind，复制目标/预测/源码；未知或重复ID、状态搭配错拒绝。缺失请求补missing，不偷偷缩分母。外部声明model_predictions不自动获得模型身份认证，报告明确只评分所提供文本/状态。

737401四个输出保护检查：准备器/评分器各测试既有目录和results外路径，全部exit2，不覆盖或创建，完整stdout/stderr保存instruction-evaluation-cli-checks-v1.json。全部工具已终态。

## 文档和后续

新增EVALUATION.md连接主动加载模型时的generate示例、原始产物与严格评分投影；README/CONTRACT/REAL_MODEL_PROTOCOL更新实际范围。真实预训练生成仍未运行，协议中的实验不靠作者fixture填结果。

research/reading/multimodal-instruction-course-candidate.md目前只完成导语与第1—4节：文件/像素/原件/任务、图片出现位置、证据与教师条件、裁剪不可回答见证、各层去重、来源关系图与25/7/7划分。明确标为未接入候选；第5—9节、六组练习、交互、全章审校与网页验收仍未完成。复读已有OBELICS/RLHF-V/LLaVA采用笔记相关段，不新增原论文或Datawhale唯一全文。

下一步直接续写候选第5—9节及完整练习，采用真实Lab102数值，随后接入交互/正文并验收。网站230+7本批不变，无构建或浏览器；15编独立审阅已完成，16编无新增代理授权，继续作者制作。整书Goal active，维持私有备份。
