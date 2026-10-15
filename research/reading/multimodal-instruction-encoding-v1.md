# Lab102真实编码审查：从有序图片到监督与修订位置

2026-10-16。接续私有提交486e94397621b38abef5ac670cdcb9d76f1e99eb的数据审计成果。本批完成固定Qwen2-VL处理器的完整输入、批处理与偏好位置审计；不加载2B权重，不进行模型forward、优化器更新、OCR或效果评测。数据层原36项未重跑，输入55文件及绑定作者规格不改。

## 实现和实际来源

`labs/102-multimodal-instruction/model_inputs.py`投影必要消息和实际图片，调用固定模板、分词器、图像处理器与Qwen2VLModel.get_rope_index。Lab101的upstream.py只作为固定后端复用，先校验其字节SHA。基座修订895c3a49bc3fa70a340399125c650a463535e71c；Transformers4.57.3固定源码提交47b0e478f324b54f177ea7998a0791870fdd0324。无远程代码执行，强制离线，缺少固定资料会失败。

本批重新读processing_qwen2_vl.py115–189、smart_resize54–80，以及tokenization_utils_fast.py307–356的offset透传实现；后者从固定提交下载并核与安装文件逐字节一致，41,383 B/SHA558e454ee6850e90e8bc5d1782e35878dfda1da9bfdf997ae113fa7ff771a0f3。没有把这些选段计为整个文件、整个分词器或Datawhale教程通读。源码清单与阅读范围另见同名ledger及manifests文件。

模板没有generation块，因此不假装它能自动给出可靠assistant mask。每条记录先经过完整真实processor；每个助手回答之前的模板前缀及截至该回答的完整前缀再分别分词，与完整IDs逐项核对，包含实际图像展开。目标包含助手答案与im_end，不含助手头、结尾换行、用户/system、图片特殊位置和padding。

`audit_model_inputs.py`保存源代码/输入副本、所有实际数组与trace、故障注入、版本和清单。纯文本使用images=None；输出中空的0×3 grid及0×1176 patch容器只表示没有图像，不是送入processor的伪图片。

## 先发现NFC影响，再实现映射

实际快速分词器探针72f563显示，`cafe\u0301=18`解码成`café=18`；原始offset的某个token覆盖[2,4)，组合重音所在原码点4却没有落入任何原始offset。直接把原字符修订[4,5)与这些offset求交会漏掉修订。探针原始ID/offset转录在instruction-encoding-intake-v1.json，标明它是分词器观察而非模型输出。

实现保留原文本，同时对完整展开文本取NFC并再次分词，必须与实际processor的完整IDs相等；Python NFC与固定tokenizer normalizer也必须相等。对答案逐码点追加并正规化，当正规化后缀改变时，新后缀继承被替换后缀的原码点集合及新加入码点，再将正规化token offset映回原文。每个答案码点必须被覆盖，前缀与答案之间不得发生跨边界正规化。这是保守的来源归属，不声称为唯一语言学对齐。

S02在完整模板中的实际结果：chosen的è对应原码点[3,4]；rejected的`fé`整个token对应[2,3,4]，修订仍是原码点4。两侧选中的token都在位置27，按整个token给予gamma=5。S07的hello是一整个token、hallo的hal也是整个token；修订只改码点1，整个交叠token加权并保留跨界覆盖证据。ByteLevel token片段可能不是独立可解码字符，完整目标解码才是核对依据。

## 三轮执行与保留的失败

| 运行 | 实际结果 | 后续处理 |
| --- | --- | --- |
| model-inputs-v1，7bcafd→4114b8 | exit1；G01-CROP几何参考失败，未完成39条 | 保留报告和已生成产物、原源码/规格 |
| model-inputs-v2，320c5f→5a0499→d3adef | exit0；312批内对照、16编码及11字符检查通过 | 保留当时通过范围，随后补查重复片段漏洞 |
| model-inputs-v3，0216e2→3ad41c | exit0；312批内对照、16编码、12字符及1缓存dtype检查通过 | 当前采用，c5b766逐项读取终态 |

首次失败来自原手算：320×240裁剪的beta=sqrt(76800/50176)，高度/28约9.2376、宽度/28约6.9282。固定源码向下取整，应得到252×168、grid[1,18,12]、216patch/54visual。v1误把宽度取7格而写196。443ddf从固定源码和独立算术重新核定，新增encoding-spec-v2，不覆盖v1。全图仍为280×168、grid[1,20,12]、240patch/60visual。44次全图+6次裁剪合计11,856patch和2,964visual；这些是修正后的几何参考，与真实处理器对照通过。

第二轮后的直接探针ba3ce2：rejected=`81|18`，chosen=`81|81`，实际编辑在原文[3,5)，却把chosen区间错指[0,2)。原实现只核片段值及整句回放，错误地接受。该失败在instruction-encoding-replay-gap-v1.json保存。修复后逐段检查两侧未编辑前缀、间隔与后缀相等；新增span-cases-v2的S12，第三轮以E_EDIT_REPLAY在unchanged text between edits处拒绝。原数据审计仍以冻结作者审核摘要防止未审核变更；本批不扩称已经修改或重测它的36项。

曾因工具字符串转义怀疑P04含多余反斜杠；b325d5逐码点检查为合法`{"value":42}`，没有改输入。最终报告known_data_issues为空。

## 实际批次、监督与偏好结果

全部39条单独编码，再经2监督×2padding×2顺序的8次真实processor批调用，每次39条，共312次逐行对照。比对有效IDs、labels、图像patch/grid归属、三轴位置及padding后的next-position关系。所有完整批形状39×347；50次图像出现；last-assistant监督387个有效目标，all-assistant监督443个。G01-R3实际347token、三次图序P1/P2/P1，末轮6目标，全部22目标。三条纯文本分别62token、6目标、零图。

M04交换两幅图的实际patch段却不改占位次序，按真实图像归属拒绝。M05图像位置被标为目标、M06padding被标目标、M07清空全部目标、M08盲目截断、M10预算346都拒绝；M09等于完整347接受。M12分别改变rejected像素和提示IDs，两次独立拒绝；M13同长度IDs改变仍拒绝旧参考身份，M14有效位置NaN拒绝。R01把float64声明对应的缓存值改float32，同长度仍拒绝。

P01、P02、P05使用明确编辑；P03、P04完整回答偏好全部目标权重1，不从文本diff推测人工修订。P05两处修订选中chosen位置198/199/204/205，13有效目标、权重和29；P01–04数据与编码门槛通过，P05是dev不更新，P06needs_review始终排除。原冻结JSON历史资格不重写，最新资格在v3报告中；全轮失败时driver将已生成资格统一关闭。

12字符检查包含补充平面、NFC组合、重复子串、纯插入、纯删除、相邻修改、token跨修订边界、越界、截断、同原文、正规化后同编码及chosen错指重复位置。插入只在chosen侧加权，删除只在rejected侧加权，另一侧仍有普通有效目标；相邻修订不会把gamma重复叠加。

参考逐token logp只是作者给定chosen=-2、rejected=-3的float64常数。缓存声明绑定固定修订/依赖、输入身份、实际IDs/labels/masks/pixels/grids/positions以及dtype/shape；缓存数组与源文件还有外层文件SHA。它没有参考模型检查点权重或真实logits，未来真实模型缓存必须另绑定执行的权重修订/文件身份。原始logp可在同一明确配置下重新计算sequence_sum、target_mean、weighted_mean，不把加权均值称为整句概率。

M16使用实际目标数22和6、作者给定每token损失1和3：正确SFT窗口均值=(22+18)/28=10/7，错误的微batch均值平均是2。作者给定pair损失2/6/10按3个pair平均为6。这是分母机制，不是任何模型loss或DDP通信实测。

## 保全、边界和后续

c5b766三项CLI保护：已存在输出、results外路径、未知spec，全部exit2；未初始化处理器、未覆盖旧报告或创建目标。完整stdout/stderr在instruction-encoding-cli-checks-v1.json。输出保存实际压缩NPZ，不伪造曲线或训练日志；验收只重读已生成文件、比对身份与同值数组，不再运行已过处理器矩阵。

网站230篇内容+7导航本批未动，没有构建或浏览器会话。没有Datawhale新增唯一全文、预训练权重、forward、GPU/API费用或独立审阅。下一步完成必要CPU模型/梯度机制及CPU至多GPU协议，再制作1606正文、练习、交互与网页验收。整书Goal active，持续私有备份，完整首版验收前不公开。
