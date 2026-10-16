# Lab106 D：CPU前端资产与接入边界

2026-10-16。本批继续固定REAL_MODEL_INTAKE_V1.md的Kokoro/Misaki路线。frontend-assets-v1.json记录官方包/模型元数据、选定文件的上游字节与SHA、实际下载的两个文字词典身份。它是直接资产候选清单，尚不是完整依赖锁、离线环境或真实前端运行结果。

## 一次中文夹英语请求经过什么

以作者材料“你好，hello。”为例，最终要保存原文、实际规范化/语言拆分记录、英文调用结果和完整音素串。固定Misaki的ZHG2P(version='1.1')先做cn2an.transform及标点替换，再按正则分中英文；中文进入ZHFrontend，英文交给显式en_callable。没有英文调用器会返回未知表示。ZHFrontend使用jieba词性分词、pypinyin词典和ToneSandhi，处理轻声、“一/不”、三声连读与儿化；已有词边界使用斜线。其内部词表和语言规则都是实验环境的一部分。

仓库另带zh_normalization/TextNormalizer，README列日期、时间、分数等能力，但上述采用路径没有调用它。不能把模块存在解释成这条路线已支持全部数字表达。实际D材料必须另检查日期、编号、金额、单位、多音字、英文缩写与未知字符；文字规范化之前和之后都保存，不能仅看音素是否在模型词表中。

先在完整的、明确限定的文本段上获取未裁剪G2P结果，再调用frontend_plan.plan_phonemes。不要先按任意汉字数量切开后重新G2P，因为ToneSandhi和分词依赖上下文。原文特别长时，可以事先声明人工句段，并登记它们覆盖原文的精确区间；这与程序静默删尾不同。音素分块可能改变停顿与跨块韵律，仍要评价，不能只用索引正确替代听感检查。

## 已定位的主要资产

| 部件 | 固定候选/身份来源 | 当前范围 |
|---|---|---|
| Misaki | fba1236595f2d2bf21d414ba6e57d25256afada3，包元数据0.9.4 | 采用路径源码静态阅读；Git提交不等于PyPI同版本包逐字一致 |
| 英语词典 | us_gold.json 3000469B、90201项；us_silver.json 3099517B、93361项 | 下载文字、对Git树blob/字节及SHA、解析结构；没有逐词阅读或验证发音 |
| spaCy | 3.8.16，候选CPython3.12 Windows x86-64 wheel | 15180961B，上游SHA在JSON；未下载/安装 |
| 英语小模型 | en_core_web_sm3.8.0，官方约束spaCy>=3.8.0,<3.9.0 | wheel12806118B，checksum_whl为1932429d…；未下载模型 |
| eSpeak加载包 | espeakng-loader0.2.4 Windows x86-64 wheel | 9437292B，上游SHA41f1e08a…；尚未检查包内DLL/数据版本或加载行为 |
| 音素包装器 | phonemizer-fork3.3.2 | wheel82700B；元数据分类为GPLv3+，不套Misaki的Apache许可 |
| 中文规则数据包 | jieba0.42.1、pypinyin0.55.0、pypinyin-dict0.9.0、cn2an0.5.24、ordered-set4.1.0 | 选定包文件与上游SHA已列；未下载/安装或逐个读取包内数据 |

spaCy模型版本由[固定官方元数据](https://github.com/explosion/spacy-models/blob/ca6f473afda3c4943d3919d3e39406c1b3f48b85/meta/en_core_web_sm-3.8.0.json)与同提交compatibility.json核对；release API的asset digest为空，SHA来源明确是meta.checksum_whl。不能把网页动态加载失败当作不存在模型。表中包大小不能相加当峰值RAM，也不是完整wheelhouse大小。

Misaki根LICENSE与已读Kokoro根LICENSE逐字节相同，本批复读并登记重复。ZHFrontend/ToneSandhi明确保留PaddleSpeech来源与Apache归属。spaCy模型元数据声明MIT；espeakng-loader的PyPI许可字段为空，描述仅说明共享库加载，包内各组件许可仍待检查。这里只提供清单，不把一项元数据推广成全部依赖同许可；本项目没有重分发这些二进制/词典。

## 真实桥接必须先满足的条件

1. 使用独立CPython3.12 CPU环境。固定源码安装产物和全部传递依赖；当前尚欠num2words/addict/regex/pip、spaCy相关包、Torch/transformers及系统组件的完整锁定和实装验证。候选版本兼容声明不等于环境已跑通。
2. 在构造en.G2P之前确认en_core_web_sm已安装且版本/来源身份匹配，显式限定spaCy CPU、小模型。固定G2P若找不到模型会调用下载；仅设置KModel(device='cpu')无法阻止此前端分支。
3. 显式构造并保留可用的EspeakFallback；验证loader给出的库与数据路径、实际加载和版本。缺失就退出并记录，不能捕获异常后把fallback=None传给G2P，因为它会转入另一个BART模型并自行选设备。固定代码使用真假值判断，不能传入假值占位对象。
4. 英文包装器明确取G2P返回的音素串，并捕获未知/空段等问题；交给ZHG2P作为en_callable。即使没有已报告问题，仍保留text_coverage_verified=false，直到另做文本覆盖核查。不能把“没有异常”当“没有漏字”。
5. 从实际本地KModel读取vocab，从实际voice pack读取第一轴，调用分块计划；再经generate_from_tokens的**字符串分支**或等价显式KModel调用逐块送入。不能误传MToken列表重新进入截断路径。实际调用前核身份，返回后核逐块记录、采样率和有限样本。
6. 做一次阻断网络、缺少每类关键资产的检查；缺项应在生成前给出可定位错误。当前未实施此检查，不声称已保证离线。预处理、模型计算、写出与交付分别计时，块级产音频也不叫逐声码流式。

## 本批真正执行的部分

75e95e先冻结FRONTEND_PLAN_SPEC_V1.md和18项作者输入，334e14全文复核两份原创程序并编译，fefde0首次18/18、19项结构拒绝全部通过。结果保存在results/frontend-plan-v1；未知字符的全部位置、失败原串、每块码点区间/ID0边界/声音索引均留存。574bbc另外核已有目录、外部目录和-O三次CLI拒绝，原结果字节未变。

该程序只用标准库；“ready_for_model”表示给定音素串完整进入计划，不等于原文完整、发音正确、模型完成或音频已生成。为了保持原串，某个含尾随空格的不可拆单元超过510也会拒绝，政策和取舍在规格中明写。若后续扩展边界或连接真实前端，另保存版本与实际结果，不能覆盖本次作者材料首跑。

接着完成真实前端桥接设计/依赖闭包，以及Qwen训练投影、监督mask/有效分母、DDP和恢复检查；真实流式/双工路线、D完整材料与执行矩阵、第9节仍在原范围中。
