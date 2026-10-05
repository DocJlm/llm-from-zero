# 1507检索向量与Lab89：制作进度

按时间保留检查点；**当前状态取末尾最新批次**。source-notes为首批历史阅读快照；DPR与wrapper补读详见后续专门笔记及revision2主台账。

## 2026-10-05：首批研究证据

1506正式接入在e62efb6已完成限定验收；全书尚未完成、1503–1506独立复核待做，Goal继续active。当前分支main，持续私有备份，不部署公开半成品。

完成：

- 1507八节设计保存为 `research/reading/application-dense-intake-design.md`。拟页retrieval-vectors.md，id course-retrieval-vectors/order1507；仍未写候选正文、未建Lab89。
- SBERT正式11页文字+全部页图实际读完，2图7表含参考文献；BGE候选模型完整共享README+七配置读完；Faiss度量文章正文读完。没有跑论文代码或模型。
- all-in-rag两篇全文与两份配套代码复读；Notebook3全部38cells复读；Notebook4沿用旧62cells完整阅读，本轮只补限定段落和配图旁文。7张过去未看的Notebook3/4图已抓取核Git blob并逐图亲看。
- 来源说明 `research/reading/application-dense-source-notes.md`；状态 `application-dense-source-ledger.json`；固定身份 `research/manifests/application-dense-sources.json`。e7b8bd核对12个一手文件和18个Datawhale文件，24条阅读状态，不靠下载自动产生“已读”。
- 保留失败：f1c546错误假定4-2.png的实际格式必为PNG；755a1b修复并核固定commit/blob，实际JPEG。9cf1d1的Notebook4大段输出截断，不算本轮新全文阅读；后续065615完整读cells29–39。

尚未做：

- DPR只下载/抽取13页，正文及图表未读；不要把摘要定位或PDF已落盘当通读。
- BGE的小写处理差异、Normalize无配置的load流程待源码核；model.safetensors只读元数据，未下载。
- 小模型CPU路线的版本、tokenizer、prefix、pooling、normalization、truncation、空间身份和fixtures未冻结。当前venv与bundled Python都没有torch/transformers；尚未安装新包。
- 几何probe、Lab89实现/运行、1507正文/独立审校/构建/浏览器验证均未做。本轮没有修改网站或重跑1506检查。

下一步：读DPR需要的真实方法与评测范围，核ST历史wrapper与模型输入差异；固定原创几何输入、可比较空间合同及CPU模型路径，再写前三节与完整实验设计。范围仍包含整书17方向、模型家族、原文精读和CPU至多GPU实验设计；不是只做完这一章就结束Goal。

## 2026-10-05：DPR与wrapper补读、几何输入冻结

首批研究已提交并push为eda6bf4，54b2e6现查仓库PRIVATE。随后：

- DPR13页全部文字与页图读完，1图7表及附录A–D、参考文献；notes见 `application-dense-dpr-primary.md`。发现表2标题的分母歧义，采用§2按问题命中定义；保留SQuAD例外、train/dev/test条件、冻结资料编码器的联合训练边界。
- ST v2.2.2固定commit f38e91e1e505fb338f03ad80a2f2b473569c7591的Transformer/Normalize全文件与SentenceTransformer限定行已读。配置疑点已静态解释：wrapper先strip/lower，Normalize.load无需文件；没有装库或执行。
- Lab89主路线决定用直接Transformers、显式保留输入大小写、不主动trim正文、query前缀、最后层CLS、双端归一、CPUfloat32与精确扫描。此为设计，软件版本/词表/截断与fixtures仍待冻结，不声称与ST例子逐位一致。
- 主source manifest/ledger已增至revision2，27条阅读记录；52c0fd核新3源码身份，旧DPR“未读”状态作为previous_status保留。
- 原创几何输入与手算参考 `research/inputs/application-dense-geometry-v1.json` 已写出，含内积/平方L2不同排序、单位向量等价、共同旋转/只转查询、mask池化、toy softmax与五项拒绝边界。**输入先提交，计算脚本尚未写/运行。** 手工坐标不代表模型输出。

下一步先计算并检查这个独立几何probe，然后完成真实CPU编码器依赖/模型文件/截断合同与完整Lab89设计，写1507前三节。没有新页面接入、没有权重下载或模型推理。

## 2026-10-05：几何probe首次通过

3d0d1e0已push后才写计算脚本；17d8dd首次执行通过，ffe1cd完整回读结果。原始三种度量排序、归一等价、共同/单侧旋转、query缩放、mask均值、CLS、两温度toy softmax、triplet间隔与五类拒绝均按冻结输入检查。记录在geometry-notes/results/validation；手工向量不代表任何模型输出。源码与输入SHA绑定，结果不反写期待值。

最新下一步：完成CPU真实编码器的词表/依赖和截断合同、原始文本fixtures与完整Lab89设计，写1507前三节。原来“DPR未读”“配置疑点未核”“几何尚未计算”均只是前述历史检查点，当前已完成；1507正文/Lab89实现、真实权重下载与模型运行仍未做。现有网站无需因本批纯研究与算术变更重复构建或验收。

## 2026-10-06：前三节草稿与真实分词输入

续作现查HEAD6902adb/工作树干净，上一回合判定progress。候选前三节已写 `research/reading/application-dense-course-candidate.md`，21358B；4–8节/六题仍未写，未接入网站。主体从词法漏匹配出发，区分三层表示、双编码器兼容、pooling/mask、完整输入、截断、归一、手算度量、同维错位与分数非概率。

CPU环境采用独立忽略目录.venv-dense，32个依赖wheel/hash由官方源解析后固定；安装进程24109尚在执行时保存此检查点。未停止或重启它，也未把观察等待当失败。词表和tokenizer.json已固定blob/SHA，静态结构读取与21128映射核对完成；splitlines把两个U+2028误当边界的计数错误已解释，没有改源文件。

14条逐字分词例子、3条明确生成规则、大小写与句对对照已保存 `research/inputs/application-dense-tokenizer-probe-v1.json`，先提交输入，再写计算脚本。没有下载权重或跑模型；详细出处、首个wheel主机断言失败及修复见 `application-dense-runtime-intake.md`。新依赖只为此实验使用，未替换旧Lab环境。

## 2026-10-06：真实分词、依赖闭合与前三节静态通过

输入/初稿已以dac329d提交push后继续实现。安装24109于df1aa3完成，pip check通过，1211bc确认CPU torch与BertTokenizerFast。没有因等待而重启安装。

分词probe首次d4d2b2保存17输入；d3076f回读发现诊断字段将普通UNK误标为“字面特殊符号”。保留v1及其源码，修正后c80f42生成v2；c1dbf1核17组原始编码和1131位置字段未变化，只修注释分类。采用v2，详见tokenizer-primary/validation，不能用v1注释字段作结论。

已观察到GPU/gpu不同IDs、空串仍含CLS/SEP、字面PAD有效位置mask1、前缀19token、文档514→512/查询533→512的真实截断；这些只属于tokenizer运行，不是模型语义分数。learning_rate例未产生##，这处覆盖明确留待补充。

模型safetensors在feaa28下载完成并核95827648B/SHA；ed02fc只读JSON头，72tensor，23953920个F32元素+512个I64元素、4层/词表21128×512等形状。**没有加载模型或前向**。先前笔记“尚未下载”是分词检查当时的历史状态；当前固定权重已经本地准备好。环境/文件/限定源码范围见 `research/manifests/application-dense-runtime.json`。

前三节加入真实分词例后为22854B/SHA `0aceb32bef04652f2fee4b9ef80420b8edcd3b644686556f352fa4d55fa7da82`；752043静态首次通过：16显示公式、4表、4围栏、1正文内链，元数据和实际数字对照通过。未执行说明性的两行模型片段，没有全章/构建/浏览器/独立审查声明。

新增 `research/reading/application-dense-lab-design.md` 明确编码合同、空输入/UNK/字面特殊符号、截断、允许集合、成对space_id、原文映射、精确扫描、失败产物与CPU/单卡/多卡路线。完整逐字fixture尚需写出并提交；Lab89目录/代码未创建，4–8节及六题仍未完成。

下一步：补真实##边界输入，固定所有短资料/query/错误矩阵、支持关系与数值容差；核实际加载API与权重键后冻结Lab89输入，再实现真实CPU向量与来源检索。沿用217内容+7导航网站状态，本批没有改网站或重跑旧章。

## 2026-10-06：Lab89实际实现与CPU结果

续作现查HEAD8af695d且干净，上一回合为progress。13输入文件在实现前以e0bb6e6提交push；包含14资料、12查询、24请求、40完整异常、19分词边界、五profiles与24个Lab87源/快照绑定。支持关系不作模型排名门槛。

之后写615行retrieval.py、7组测试和README。cf8a46首轮测试全部通过，harness6.277s；单条/批量unit最大差约1.10e-7，第一条重复0，在预先冻结容差内。正式CLI只运行一次：35d5ed启动session83082，e52b7b完成exit0，wall9.222s、模型前向累计2.378s（不能当别的硬件性能）。BertTokenizerFast pad性能提示保留在日志，没有加载失败。

reference-v1实际保存36请求、83编码、35前向batch、262已有条目复用、40错误与19分词边界。gpuing真正触发##ing，旧覆盖缺口闭合；S0–S2明确历史，S3当前，原Lab87没有advance或改字节。

e898d1不重跑模型，回读157个非report文件SHA、5471token位置、317个分数，以80位Decimal复核分数最大差0；9858映射token/原文片段回切成功，2个lowercase改文资料明确不映原offset。单位范数最大误差1.09e-7，40失败状态不变。证据见lab-validation、run-v1、tests-v1和lab-author-review；不是独立审查。

模型结果保留反例：Q01主路线T05/T03/T01/T02，计划80次资料排在一份实际8次记录前；Q08无支持资料仍返回top-k；mean对照Q04把术语定义排在实际数值前。主profile未因结果不漂亮而替换。详细逐例原文与完整浮点分数在实际结果里。

候选正文仍只有前三节，维护注记已更新为真实CPU结果完成；正文模型分析、4–8节、六题与全章作者复读尚未完成。下一步使用已保存真实向量/失败结果扩完后五节和CPU至多GPU实验说明，再完成全章审校/接入/网站验证。独立复核与全书其他范围继续保留，Goal active，私有备份不公开。

前三节仅维护注记变动后的静态v2由2ac15c通过，当前22931B/SHA f12c731893840975f967d5435a05c609cae62c450217a58017e9204dc53b4bfd。同工具块随后更新HANDOFF的Python命令因PowerShell智能引号解析失败，162ddb已用.NET定点替换完成，迁移正文保留。

另有具体可用性待办：补只准备六份固定模型文件的简洁脚本与全新clone命令，避免要求读者先运行论文采集流程。它不影响已保存CPU结果，但要在Lab最终交付前完善。当前没有活跃测试/正式CLI会话，均已确认exit0；续作不重跑既有模型结果。

提交前85516b的默认diff --check把PowerShell原始测试日志的CRLF视作尾随空白。保留日志原字节与已绑定SHA，用仅该命令的core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol复核；没有全局改Git设置，也没有修改或重跑实验来换日志。

## 2026-10-06：模型准备入口与完整八节六题

本轮起点现查088c6c6/工作树干净，上一回合为progress。新增Lab89 prepare_model.py仅准备六份固定文件，复用已校验缓存，拒绝覆盖损坏文件。649f69验证7类情形，包括受控I/O冷缓存六文件、真实官方367B小文件传输、坏哈希/超长清理、越界与原件保持；没有重跑模型。README现在给完整准备命令，原reference-v1的README快照保持不变；核心/测试源码SHA未变。

补读Faiss-indexes的1–104行和选择指南全文文字，图像/外链未读范围单列于faiss-indexing notes/manifest。e0a84c因PowerShell反引号匹配失败未读，93db0c补齐指定范围；不扩成Faiss全库或ANN实测。

1507已扩成八节六题：训练目标/温度/梯度/假负例、精确与ANN、空间/权限/原件身份、实际CPU结果、CPU/单卡/多卡及明确五步训练设计、六完整解答。69dfe9从22个固定产物抽取四个完整字段投影与对照表，保留不理想排名。

78f7b3、70d194、61ff00已全文回读全部候选与六解答。作者修正多正例符号、哈希声明范围、无前缀排名措辞、内部机制推断与forward_seconds区间解释；不是独立审校。完整静态v1/v2通过，35公式/12表/13围栏/4JSON；只读向量代码片段真实运行，未重跑模型。

下一步正式接入1507、更新1506关联、构建与两宽网页验收。独立复核和全书其他范围仍待完成，Goal active；bbfe39现查仓库仍PRIVATE，不提前公开。

## 2026-10-06：1507正式接入和限定网页验收

5395d5e之后ab2e03完成候选接收：51来源文件与157个Lab非report产物核身份；不新增通读或模型运行声明。4c9c97正式接入并静态通过，正式67503B/SHA 44187d712424e5d38b5d0f85c04d86d98bed81703286fc969ada2c4e6a331f4b，35显示公式、六解答。1506只加related ID，README/目录为218内容+7导航。

cdbdfd唯一生产构建exit0，VitePress148.33s/完整命令156.697s，仅已有chunk-size提示。4c8045核原PID43960为本项目127.0.0.1:4295 preview，直接复用。cea2e4启动dense1507浏览器，无初次加载错误。

4790f6桌面1440×1000和a0b0ac窄屏390×844分别通过六答案真实Space、35公式正尺寸及2/23个超宽容器真实ArrowRight，无根页面横溢出。复制main投影559字符与源/保存对象相同；收藏刷新/取消、1300px阅读位置恢复、搜索、侧栏/页脚往返1506和首页Back均实际通过。五张PNG已亲看，最终页面/console为空，e5f44a确认浏览器会话全关。

保留两处过程修正：c7c47c在异步搜索结果出现前Python断言停止，同会话取得结果后只恢复未完成路径；首次宽泛related定位其实选侧栏，cf06ad额外限定页脚实际返回。原213调用和截图保存，9dc2aa接收通过。没有改网站组件或重跑模型。

完整证据见application-dense-integration.json、source-acceptance.json、browser.json和browser-review.md。独立复核仍not_performed，1503–1507及全书最终验收继续待办。214f32现查仓库PRIVATE。下一章依照curriculum-applications.md进入1508候选融合/交叉编码重排与Lab90，先读取既有研究台账、核实际采用的一手原文，再冻结输入和实验设计；不因本章网页通过就扩大为整书完成。
