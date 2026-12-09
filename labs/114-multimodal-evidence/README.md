# Lab114：让图像和声音证据回到原件

2026-12-09 更新。[1618 课程](../../docs/zh-cn/course/16-multimodal/multimodal-evidence-assistant.md#transcript-context)与[实验手册](../../docs/zh-cn/labs/multimodal-evidence-assistant.md#transcript-reader)加入两段真实转写的核对练习。原有六个交互之外，可以在整段识别结果里查找原话、缩短引文、回看上下文。未配置模型也能先做这一步。

[证据笔记 0.1.0.dev2](../../docs/public/labs/114-evidence/llm-evidence-assistant-0.1.0.dev2-local.zip)仍搭配未改的 Lab96 底层包 0.1.0.dev1。按[安装说明](../../docs/public/labs/114-evidence/INSTALL.txt)在新目录安装。保存成功后要等笔记列表刷新完成才能重新打开或编辑。该版本修正了先前刷新时按钮看似可用，点击却没反应的问题。独立安装、保存响应丢失、换版、重启、两版快照、原操作重放均已实测。

[转写练习包](../../docs/public/labs/evidence-transcripts/evidence-transcripts.zip)只需 Python 标准库。解压到新目录，打开含有 labs、docs 和 research 的那一层运行下列命令。

~~~powershell
python -B -X utf8 labs/114-multimodal-evidence/check_transcript.py --clip B5 --quote "6除以9"
python -B -X utf8 labs/114-multimodal-evidence/check_transcript.py --clip B6 --quote "6改為期"
~~~

B 两份原创中文讲解已经人工完整对照脚本试听。安装版另用原生 Whisper tiny 在 CPU 执行两次转写，原答、派生文字和错误均保留。没有逐词时间，未新增首秒语义听核。系统语音再分发仍待发布审计，下载包不含音频、工作库、连接凭据或模型权重。未执行完整 Qwen 生成、综合模型比较或多 GPU 测量。整书尚未验收或公开。[复核方法与运行证据](../../research/first-edition-review/part16-lab114-protocol.md)

以下按实现阶段保留历史入口：独立packet_v2只接受早期文字来源；当前同库packet_v4/workspace_asr_v1增加已核来源的ASR派生，model_cli_v3是当前源码模型入口，独立安装包提供llm-evidence命令。历史段落的“当前”指该阶段，不覆盖后面的已完成实现。

完整方案为[1618制作设计](../../research/reading/multimodal-evidence-assistant-intake-design-v1.md)；冻结合同的旧文档指针由[路径勘正](CONTRACT_PATH_CLARIFICATION_V1.md)说明，原合同和运行身份保持。

输入复用Lab101两页原创表格，以及Lab104两段2秒合成声音。声音只有400Hz/2000Hz余弦片段，没有人声。四原件均按旧SHA核对，十个整件/局部视图保存新身份。候选中的坐标只说明引用位置，不证明主张受支持；所有正常输出都保留semantic_support=unreviewed。

从仓库根目录运行，使用Python3.12或更新版本和Pillow12.0.0。生成新bundle，不覆盖已有目录：

~~~powershell
python -X utf8 labs/114-multimodal-evidence/build_bundle_v1.py --output labs/114-multimodal-evidence/results/my-bundle
~~~

原件必须在仓库中；程序不会下载素材、模型或依赖。现有bundle-v1可直接检查，[合同](CONTRACT_V1.md)说明每条路线。catalog包含维护路径，不是模型可见消息；后续接入时只把批准槽位与媒体载荷传给模型，不能把路径中的声音顺序或作者真值一并发送。

解析一条作者图像引用：

~~~powershell
python -X utf8 labs/114-multimodal-evidence/resolve_v1.py --bundle labs/114-multimodal-evidence/results/bundle-v1 --catalog-sha256 703d527116d3e3abe834d97eac55f72f0971e6020651b940fdb8fa9fa2e66df2 --state labs/114-multimodal-evidence/examples/operator-state.json --candidate labs/114-multimodal-evidence/examples/candidate-image.json
~~~

输出原图边界[240,440,480,640]。把candidate文件换成candidate-audio.json，会得到原声音样本[9600,11200)。这是0.5秒开始的片段中0.1—0.2秒，对应原文件0.6—0.7秒。

state是可信本地操作者提供的当前快照，不能从候选取权限；本层没有持久授权服务。catalog的SHA从事先保存的可信清单取得，不能把临时重算的陌生文件SHA当作可信版本证明。新建my-bundle时读取其build.json并由操作者确认采用身份；默认示例固定bundle-v1。

查看[首次49项报告](results/locator-first-v1/report.json)与[完整输入](results/locator-first-v1/inputs.json)无需重跑。确需复核时使用新结果目录：

~~~powershell
python -X utf8 labs/114-multimodal-evidence/probe_locators_v1.py --bundle labs/114-multimodal-evidence/results/bundle-v1 --output labs/114-multimodal-evidence/results/my-check
~~~

检查包含独立逐像素下标构造、原PCM切片、Fraction逆映射、亚样本区间、当前/历史/撤权、只在新副本中改文件和采样率的拒绝路径。tampered目录故意保留坏件；不要用它替代bundle-v1。没有模型、优化器、GPU或播放听感结果。

现有context图保留行号，但裁掉了表头上缘；number图只有数字，没有页码和行列。完整字段判读应回到full视图。几何映射正确不会补回被裁掉的上下文。

源码为本项目原创；采用素材保持原课程来源，外部文档只使用必要接口概念。范围与版本见research/reading/multimodal-evidence-primary-v1.md。本A层是有限内部合同，不自称完整W3C Web Annotation/Media Fragments实现。

## 材料包与候选引用

[材料包合同](PACKET_AND_CANDIDATE_V1.md)把有序slot、实际PNG载荷、派生文字、当前状态、字节预算和回答引用连起来。图片重复出现时保留两个slot；文字当前只接受操作者备注/明确作者控制，不能把它标成ASR/OCR运行。模型可见对象不含维护路径、策略或作者参考。

正式入口是packet_cli_v2.py，核心packet_v2.py。v1首轮42项产物保持，v2只修复第二条主张格式错误的阶段标签；[补充说明](PACKET_CLARIFICATION_V2.md)解释修复及后端包身份关联方式，限定4项复核和一条真实CLI拒绝已通过。

生成一份新的内部材料包：

~~~powershell
python -X utf8 labs/114-multimodal-evidence/packet_cli_v2.py build --bundle labs/114-multimodal-evidence/results/bundle-v1 --catalog-sha256 703d527116d3e3abe834d97eac55f72f0971e6020651b940fdb8fa9fa2e66df2 --state labs/114-multimodal-evidence/examples/operator-state.json --plan labs/114-multimodal-evidence/examples/packet-plan-v1.json --derivations labs/114-multimodal-evidence/examples/derivations-v1.json --output labs/114-multimodal-evidence/results/my-packet
~~~

输出packet.json与实际预算、保留项、排除项。这个内部对象仍需后端适配，不是可直接发送到任意API的协议，也没有执行模型或tokenizer。两图一备注示例为PNG11332 B、文字171 UTF-8 B、内部规范对象16095 B，不能把这些字节数当token数或显存。

检查已有的作者候选，用它实际绑定的旧包，不伪造一次新模型响应：

~~~powershell
$taskPacket = Get-Content -Encoding UTF8 labs/114-multimodal-evidence/results/packet-first-v1/packet.json | ConvertFrom-Json
python -X utf8 labs/114-multimodal-evidence/packet_cli_v2.py check --bundle labs/114-multimodal-evidence/results/bundle-v1 --catalog-sha256 703d527116d3e3abe834d97eac55f72f0971e6020651b940fdb8fa9fa2e66df2 --state labs/114-multimodal-evidence/examples/operator-state.json --packet labs/114-multimodal-evidence/results/packet-first-v1/packet.json --expected-packet-sha256 $taskPacket.packet_sha256 --candidate labs/114-multimodal-evidence/results/packet-first-v1/candidate-authored.json --output labs/114-multimodal-evidence/results/my-candidate-check
~~~

成功只有mechanical_status=passed、semantic_support=unreviewed。换成同目录wrong-column-mechanically-valid.raw，也会得到合法位置但未审核的结果；它引用了DETAIL的81，却说VALUE为81。程序没有替人工判读签字。超限、坏JSON、模态错用、包/资料换版会保留拒绝，读取上限内的candidate.raw逐字节保存。没有保存笔记或业务回执。

## 接入原工作库，保存审核和笔记

上述独立packet命令不保存笔记；这一层使用workspace_cli_v2.py与workspace_v2.py，接到Lab96真实Store和旧任务表。媒体原字节作为数据库BLOB保存；当前资料状态、候选、人工审核、笔记修订与回执一起可回查。[持久合同](WORKSPACE_CONTRACT_V1.md)定义边界，[v2说明](WORKSPACE_READ_CLARIFICATION_V2.md)保留读取阶段和错误ID的修复范围。

当前为仓库源码入口，复用未改的labs/96-assistant-delivery/src；本批实际使用Python3.13.7、Pillow12.0.0和jsonschema4.25.1，直接依赖见requirements-source-v1.txt。它与旧发行包声明的jsonschema4.26.0不同，[环境说明](SOURCE_ENVIRONMENT_V1.md)记录这个边界。legacy_bridge_v1.py核旧Store/jsonio身份，不是已打包的独立发行版。不会自动安装依赖、启动模型或开启公网服务。

先运行一个明确标为作者输入的完整演示。它会在新目录中执行12个真实CLI进程，依次创建工作库和任务、启用扩展、采用原件、准备材料、提交作者候选/审核、保存笔记，然后重开读取笔记、原回执与媒体：

~~~powershell
python -X utf8 labs/114-multimodal-evidence/workspace_walkthrough_v1.py --output labs/114-multimodal-evidence/results/my-workspace-walkthrough
~~~

输出内每个*.request.json和stdout/stderr都是实际输入输出；walkthrough.json明确candidate/review为作者示例、model_runs=0。创建后的工作库在my-study子目录，可继续只读查看：

~~~powershell
python -X utf8 labs/114-multimodal-evidence/workspace_cli_v2.py status --workspace labs/114-multimodal-evidence/results/my-workspace-walkthrough/my-study
~~~

新操作用CLI对应action和独立--request JSON文件。可接受字段列在workspace_cli_v2.py的FIELDS；attempt/packet/candidate身份从实际回执取，不复制别次运行的ID。save需要独立operation_id与expected_note_revision，review必须覆盖每个主张并写理由。未经人工审核也可保存学习草稿，但review_snapshot仍为unreviewed，不会自动提升。后补审核不回写旧笔记；新版本要另行保存。

已有演示不能重新init覆盖。重试同一保存时保留原operation_id及完整原请求；查看原回执后再判断是否需要新操作。同ID不同内容会拒绝。换版仍可回看历史但不允许旧候选新保存；撤权隐藏候选/笔记/媒体，旧回执只保留有限提交状态。

[首轮持久检查](results/workspace-first-v1/report.json)含真实提交前/后子进程退出、旧新写者锁、读者导致COMMIT busy后回滚和重新打开；[补充检查](results/workspace-edges-v1/report.json)核旧表全部记录不变、审核边界、坏UTF-8原体、媒体撤权和任务owner。[v2读取](results/workspace-read-v2/report.json)与[真实CLI演示](results/workspace-walkthrough-v1/walkthrough.json)另存。故障只作用于检查器创建的副本，未做断电或磁盘故障测试；不要把损坏副本当普通工作库使用。

## 真实图像输入与模型运行记录

Qwen适配器仍为qwen_adapter_v2.py；新入口model_cli_v3.py使用含ASR来源核对的持久层，旧model_cli_v2与首次证据保留。[先行合同](MODEL_ADAPTER_CONTRACT_V1.md)、[解码修复说明](MODEL_DECODE_CLARIFICATION_V2.md)和[完整实验设计](MODEL_EXPERIMENT_DESIGN_V1.md)分别说明实现边界、保留失败现场和后续比较方法。旧operator_supplied候选不改，新模型候选绑定run_id；检查器的模拟原答明确标为authored_control。

采用固定Qwen2-VL-2B-Instruct，模型版本、11件元数据、7件采用源码和两片权重期待摘要列在qwen-model-lock-v1.json。preflight只调用真实处理器和分词器；run才尝试本地权重加载与生成。两者都不下载文件或请求API。实际检查使用已有.venv-resolution（Pillow12.3.0、Transformers4.57.3、Torch2.9.1+cpu等），与A层Pillow12.0.0环境分别记录；不是独立安装版验收。

先用workspace_cli_v2.py的prepare为自己的真实问题创建新attempt，保存返回的attempt_id。下面的值由读者替换，不是有效预置运行ID；已有已回答attempt不能再启动模型：

~~~powershell
$studyWorkspace = '你的工作库路径'
$studyAttempt = 'prepare实际返回的attempt_id'
$studyModel = '含固定元数据的本地模型目录'
.\.venv-resolution\Scripts\python.exe -X utf8 labs/114-multimodal-evidence/model_cli_v2.py preflight --workspace $studyWorkspace --attempt $studyAttempt --model-dir $studyModel --output labs/114-multimodal-evidence/results/my-model-preflight
~~~

preflight输出实际prompt、messages、inputs.npz和report.json。报告中给出各图像slot的grid、token/patch区间以及张量身份；不加载权重，不保存候选。已保存的首次示例见results/model-first-v1/preflight：低分辨率条件中两次同页各60个视觉token，总输入541token。该数只适用于记录中的模板、图片和参数。

确认已具备qwen-model-lock-v1.json中两片完整权重并准备执行完整模型时，显式调用：

~~~powershell
.\.venv-resolution\Scripts\python.exe -X utf8 labs/114-multimodal-evidence/model_cli_v2.py run --workspace $studyWorkspace --attempt $studyAttempt --model-dir $studyModel --operation-id reader-model-001
.\.venv-resolution\Scripts\python.exe -X utf8 labs/114-multimodal-evidence/model_cli_v2.py status --workspace $studyWorkspace --attempt $studyAttempt
~~~

默认CPU FP32、max_pixels200704、上下文8192、输出上限512。--settings接受与qwen_adapter_v2.py中DEFAULTS完全相同字段的JSON；CUDA须显式device如cuda:0及dtype，不会自动回退到CPU或改精度。当前没有墙钟超时控制器，输出上限不是超时。完整实验的多副本/切分与300秒控制器另列待实现，不由本入口冒充。

退出码0表示所请求命令完成；run首次执行只有candidate_passed才返回0，已归档的生成失败/格式失败等返回3；请求、文件或提交错误返回2。status及同operation_id重试是查询，返回0不代表模型成功，须看结果状态。started_result_missing表示启动已落盘但结果尚缺，不能推断模型没执行。

明确决定放弃缺失运行时使用abandon和新的独立operation_id；之后需要新attempt才能再运行。这个动作不清除旧记录。查看原答/输入产物的源码API是ModelWorkspace.read_model(run_id, artifact='response.raw'或'inputs.npz'等)，返回可还原Base64；撤权后这些接口隐藏内容。新候选仍用旧review/save的显式操作者动作，不自动审核或保存笔记。

[首轮32项](results/model-first-v1/report.json)包含真实处理器、重复slot、上下文和特殊标记拒绝、原答归档、截断/坏JSON、撤权、缺权重CLI和重试；[v2十项](results/model-decode-v2/report.json)检查生成前缀/解码失败的token保留、内部特殊标记、失败归档和实际CLI阶段记录。没有真实视觉模型答案。这个本地运行层和操作者共享磁盘信任边界，origin不是对有数据库写权限者的真实性证明。

## 将原生语音转写变成可引用的派生证据

新流程使用workspace_cli_v3.py、asr_cli_v1.py、model_cli_v3.py。持久层workspace_asr_v1.py继承新验证器；packet_v4.py生成含ASR来源的lab114.packet.v2包，同时兼容旧v1。旧版本保持，旧候选验证器遇到新schema会明确拒绝，不把来源降成操作者备注。[ASR合同](ASR_DERIVATION_CONTRACT_V1.md)规定完整边界。

转写先绑定task_id、bundle_id与view_id，然后才准备回答attempt。因此一个有来源记录的转写可被后续问题引用；只复制文字、改origin为asr_model不会通过核对。原生输出字典保留text、language、segments、tokens和预测时间。默认引用回到整个实际转写窗口，预测段时间不自动变成逐字定位。transcript_ready仅表示有结构可用的派生文字，不证明听对或完整覆盖了声音。

准备一个preflight请求文件，例如asr-preflight.json（此处catalog/view来自既有bundle-v1，需已采用进自己的工作库）：

~~~json
{
  "bundle_id": "703d527116d3e3abe834d97eac55f72f0971e6020651b940fdb8fa9fa2e66df2",
  "view_id": "audio-01-clip",
  "settings": {"device": "cpu", "fp16": false, "language": "zh", "seed": 20261019}
}
~~~

这个示例是一段合成纯音，没有老师讲话；preflight只检查其真实波形和声学前端。采用的原生Whisper源码及mel资产需已在本地，18件身份列在whisper-model-lock-v1.json；原获取流程见Lab104/105，程序不代替读者下载。沿用现有.venv-asr源码环境时：

~~~powershell
.\.venv-asr\Scripts\python.exe -X utf8 labs/114-multimodal-evidence/asr_cli_v1.py preflight --workspace $studyWorkspace --request asr-preflight.json --source-dir .references/multimodal-audio/whisper/code --output labs/114-multimodal-evidence/results/my-asr-preflight
~~~

实际首轮1秒片段转换成16000个float32样本，原生前端在末尾补30秒后得到80×3100特征；输入仍是原片段，不把补齐区域说成真实声音。asr-inputs.npz保存波形和log-Mel。无需ffmpeg，输入必须已经是16kHz/单声道/PCM16；其他格式先独立转换并登记，不隐含重采样。

准备真实语音模型运行时，请求文件在以上字段外增加实际task_id与独立operation_id，显式执行run并提供--weights指向已核的本地tiny.pt。可以放在本Lab忽略的local-data/weights/，不要将权重或私人录音提交。模型和源身份固定；CPU要求fp16=false，CUDA明确设备，没有自动回退。本地路径加载绕过alias下载，采用word_timestamps=false；不能拿此路径声称已实现alias特定的词时间对齐。

~~~powershell
.\.venv-asr\Scripts\python.exe -X utf8 labs/114-multimodal-evidence/asr_cli_v1.py run --workspace $studyWorkspace --request asr-run.json --source-dir .references/multimodal-audio/whisper/code --weights labs/114-multimodal-evidence/local-data/weights/tiny.pt
~~~

回执result.run_id用于status请求（仅run_id一个字段）。status返回不可变派生记录，内含derivation_id、文字、ASR运行/原答身份和source_selector；原样加入workspace_cli_v3.py的prepare.derivations，把plan文字slot的derivation_id设为实际返回值。随后用model_cli_v3.py生成回答，或提交明确操作者候选，再走显式review/save。ASR本身不会审核或保存学习笔记。

同operation_id重复run只查看原启动回执；状态查询返回0不表示识别成功。首次run返回0包括transcript_ready与empty_transcript，空结果没有派生证据；已归档失败返回3；请求/文件/提交错误返回2。started_result_missing保留中断不确定性；显式abandon使用run_id与新的operation_id。模型调用时间上限控制器仍属于D设计，当前入口不把token上限冒称墙钟超时。

运行期间换版/撤权仍可归档原答，但不创建可用派生。已创建派生随原件变成历史/撤权；历史原答可回看，重新准备当前包须核当前源，撤权后原答、派生及相关回执内容隐藏。

[首轮37项](results/asr-first-v1/report.json)核真实原生前端、PCM整数对照、NPZ产物、同库原答→派生→材料包→引用→未审核笔记、来源篡改/错窗口/未知run拒绝、旧schema兼容、坏JSON/UTF8/空结果/错语言、换版/撤权、实际CLI和Qwen读取新派生文字。所有转写结果均标为asr_control作者输入；真实CLI缺权重按失败归档，没有执行ASR识别或VLM生成。该次首轮检查早于 B 原创语音听核和独立发行。实际转写另见[安装版原答与同库核对](../../research/first-edition-review/part16-lab114-speech/)。

## 原创B素材与自己的资料

[B素材目录](material-b-v1/)包含三张“分母”讲义及一张图内指令对照页，两段本地Huihui TTS讲解。全部数字是作者设定的教学例子。speech-scripts.json保留生成输入；实际音频为18.915秒/13.74秒。用户已完整对照脚本试听并确认一致、清楚，material-review-v2.json将人工结果绑定原音频和脚本；旧v1记录不改。questions-reference-v2.json将B05更新为可用的整段语义参考，B06更正内容已核，首秒短窗和词时间仍待单独检查。人工听核不产生ASR或VLM成绩，公开前TTS再分发审计仍待。

可使用现成results/material-b-bundle-v1（6源/8视图），目录身份为0ed362a05cffc429233db2ab72a0c29463fbb8b043d252cfb1c644ab5dc38920。B1-number只有数字6，没有表头或分母；B5-first-second严格取首16000样本，不声称它恰好对应某个词。完整B资料由通用导入器生成，没有为这些ID写死处理分支。

用自己的新PNG或WAV时，创建下列请求，路径相对请求文件；SHA替换为读者明确选定原件的实际摘要，provenance写来源和使用说明。图像要求单帧RGB PNG；声音要求单声道PCM16 WAV，ASR另要求16kHz。读取失败、透明图、超限或越界会拒绝，不自动转换后假装原件未变。

~~~json
{
  "schema": "lab114.import.v1",
  "assets": [{
    "asset_id": "MyPage",
    "kind": "image",
    "path": "my-page.png",
    "expected_sha256": "替换为实际SHA256",
    "provenance": "我自己制作的学习笔记"
  }],
  "views": [{"view_id": "MyPage-full", "source_id": "MyPage", "selector": {"kind": "full"}}]
}
~~~

~~~powershell
python -X utf8 labs/114-multimodal-evidence/import_bundle_v1.py --request my-import.json --output labs/114-multimodal-evidence/local-data/my-bundle
~~~

输出目录必须是新的；原文件不动。读取build.json中的catalog_sha256，再用workspace_cli_v3.py adopt登记采用，之后prepare可选择新view_id。导入并不自动改变当前工作库；本地操作者选择文件的动作与模型候选严格分开。程序化上传可以调用make_bundle(字节资产列表, 视图列表)，不传磁盘路径；浏览器接口现使用字节上传；本地CLI路径参数不暴露给模型或HTTP客户端。

需要裁剪时，selector使用整数像素box或半开sample_frame区间；导入器只做精确裁剪，不隐含缩放/重采样。源asset/view ID由英文字母开头，只含字母、数字、下划线或短横线，最长32字符；原件的SHA与变换一起登记。限制为16源/64视图、单件20MiB/总64MiB、图片4M像素、音频480000帧。自己的材料放local-data可避免误随仓库备份提交。

[31项导入检查](results/import-first-v1/report.json)包含独立逐像素/样本对照、原件不变、坏摘要/重复ID/路径/边界/已有目录拒绝，以及新中文讲义→实际Qwen处理器→作者候选→未审核笔记的同库流程。新图预处理为538token、1图，未运行VLM生成；TTS合成不是ASR识别，也不是音频已经听核的证明。


## 从浏览器回看证据、审核并保存

新入口是web_cli_v1.py，界面源代码在ui/，构建成品在web-v1/。服务仍使用Lab96原有工作库、任务和事务边界，浏览器中增加图页、声音、选区及多模态笔记。模型不是启动界面的前提：可以先记录明确标为“操作者观察”的内容。

从仓库根目录首次创建自己的工作库：

~~~powershell
python -X utf8 labs/114-multimodal-evidence/web_cli_v1.py --workspace labs/114-multimodal-evidence/local-data/my-study --initialize --connection-file labs/114-multimodal-evidence/local-data/my-session-001.json
~~~

启动输出给出本次origin和连接文件位置。在浏览器打开该origin，把连接文件中的capability填入“连接令牌”。令牌不放进URL，也不写入浏览器长期存储。工作库只保存在本地；不要把私人资料或连接文件提交到仓库。下次重开同一工作库时去掉--initialize，换一个尚不存在的连接文件名，原任务和笔记仍在。按Ctrl+C停止；脚本调用也可指定一个尚不存在的--stop-file路径，在该文件出现后正常收尾。不要同时启动两个服务写同一工作库。

1. 创建学习任务，导入自己选择的PNG或WAV。浏览器只传文件字节、身份摘要和来源说明，不能替服务指定磁盘路径。格式与容量遵守上文导入合同。
2. 点击原件回看，勾选要纳入本轮问题的视图。图页可拖动框选，触屏先进入框选模式，或展开坐标输入；“查看原始尺寸”允许在容器内滚动查看文字。“把选区另存为视图”产生有身份的新视图，保留原件。
3. 声音可播放、定位并选择时间段。HTML播放器暂停由浏览器时间更新事件触发，不保证在指定采样点截断；这不会改变已保存的采样点引用。用于模型的声音文字来自已有ASR派生，或你明确填写的“操作者备注”，两者来源分开。
4. 写下问题并准备材料。未配置模型时可记录一条自己的观察，选定引用材料和原图范围，或明确说明材料不足。这个界面的手动输入是单条主张；模型候选可含多条，逐条显示引用与审核项。
5. 点击“回看依据”，给每条判断写理由，再单独保存学习笔记。允许先保存“语义待审”的学习草稿；之后补审核不会把旧修订改成已审核。使用“编辑下一修订”或打开最新笔记再修改，形成新版本。
6. 保存请求身份在本次页面内保留。网络结果不明时查询原回执，再用原请求重试。刷新整个页面后可从笔记册查看已落盘结果；页面没有把待提交草稿长期缓存到浏览器。

“资料可见范围”会重新核查原件、回答和笔记；隐藏后去除原件Blob URL和加载内容，恢复后重新读取同一历史修订。隐藏是应用可见性控制，不是磁盘擦除，也不是对拥有工作库写权限者的隔离。

有已准备好的本地固定模型时，可在启动命令追加--qwen-model-dir和--qwen-python，或同时提供--whisper-source-dir、--whisper-weights、--asr-python。模型身份及依赖仍按前面的锁文件要求；浏览器不能修改这些路径或提交任意程序。Qwen与Whisper使用各自明确的Python环境，基础界面不因此自动下载或加载权重。

Web后台一次接收一个模型子进程，使用300秒等待上限；超时或关闭时请求停止自己启动的进程树。底层model_cli_v3/asr_cli_v1独立执行的行为保持原样，不能把Web控制器算到直接CLI上。当前已测缺权重进程结束、同ID查询，以及受控睡眠父子进程关闭；未用真实模型跑满300秒，未证明所有平台的进程终止行为。中断状态不代表模型从未计算，结果尚缺需按原运行记录处理。

源码环境的有限验收：首次HTTP34项/66请求，限定补充11项/6请求，真实浏览器完成上传→作者观察→审核→两版笔记，最终12项交互补查及桌面/390px手机截图。报告分别在results/web-first-v1、results/web-followup-v1与../../research/evidence-assistant-browser-v1。静音播放仅验证控件，不计B语音听核，也没有ASR/VLM生成成绩。

预编译界面可直接运行；修改界面时在ui目录执行npm ci --ignore-scripts --no-audit --no-fund和npm run build。后者生成静态文件及字节清单，服务启动时逐件核对。来源与许可见ui/SOURCES.md。上面的web_cli_v1是源码入口，仍复用仓库内Lab96源码。现另有独立wheel，入口和实际验收见下一节；两个运行条件分别保留。


## 安装独立版本

[本地安装包](results/llm-evidence-assistant-0.1.0.dev1-local.zip)把两个必需的课程轮子、校验值、依赖版本约束和[安装步骤](results/standalone-release-v1/INSTALL.md)放在一起。它不含模型权重、TTS语音或私人工作库；首次安装需要联网取得小型Python依赖。已经解压时，在该目录执行：

~~~powershell
python -m venv .venv-evidence
.\.venv-evidence\Scripts\python.exe -m pip install --index-url https://pypi.org/simple -c .\constraints.txt .\llm_study_assistant-0.1.0.dev1-py3-none-any.whl .\llm_evidence_assistant-0.1.0.dev1-py3-none-any.whl
.\.venv-evidence\Scripts\llm-evidence.exe doctor
.\.venv-evidence\Scripts\llm-evidence.exe serve --workspace .\my-study --initialize --connection-file .\session-001.json
~~~

llm-evidence-assistant0.1.0.dev1依赖未改llm-study-assistant0.1.0.dev1，Pillow12.3.0与jsonschema4.26.0。17个复用模块只改包内相对导入，一个新bridge连接已安装旧包；安装身份与45件包内文件在启动时核对。Vue预编译资源、两模型身份清单和许可随wheel分发，模型本身不在包里。

已有--qwen-python/--asr-python指向的额外环境也需要安装这两个同版本轮子，再按模型锁准备额外依赖与本地源。程序不能借源码目录补救一个缺包的环境。独立命令有doctor、serve、workspace、model、asr、import、resolve；也可使用python -m llm_evidence_assistant。使用各子命令--help查看原实验字段。

实际从v2源码归档构建wheel，随后在仓库外新venv安装，通过25项有限检查、18个命令与42次HTTP请求。覆盖真实上传/精确选区、明确操作者候选、未审核保存→独立审核→新修订、原回执、撤权、两次重启、配置资源缺失时真实后台子进程失败归档，以及破坏安装资源时拒绝启动。另在已安装程序的浏览器中保存第三修订并回看第一版，七项通过，桌面和390px手机截图已核对，控制台0错误0警告。

[构建结果](results/distribution-build-v2/report.json)、[仓库外安装结果](results/distribution-install-v1/report.json)与[安装版浏览器记录](../../research/evidence-assistant-install-browser-v1/report.json)分别说明验证范围。仅验证Windows/Python3.13.7的基础安装，不据此宣称跨平台、真实ASR/VLM质量或整章完成。B语音听核仍待；第8节、六题和机制交互现已在候选章中完成，正式1618网站仍待审校接入。

构建源在distribution-v1，源码映射为source-projection.json；更改运行层或重建ui后用tools/refresh_manifest.py重新登记，再python -m build。最初构建的日志编码问题保留在DISTRIBUTION_BUILD_LOG_CLARIFICATION_V1；v2日志完整。构建器清理临时展开目录时曾遇Windows文件占用，少量残留已保存在v2/cleanup-residue，归档与安装身份不受影响。原结果和原轮子均未覆盖。

额外的[三项缺可选依赖检查](results/distribution-missing-dependency-v1/report.json)在旧锁核过真实Qwen元数据/Whisper源之后，让基础环境的缺torch错误经过已安装入口归档；没有模型计算或转写派生。这与上面的资源路径缺失是两个不同失败位置。


## 同一资料的换版、历史与可见范围

第8节补充version_walkthrough_v2.py，用已安装的应用命令真实走完“原图6→更正图7”。两个原件采用同一个LessonPage资产ID，不同资料包保留各自字节身份；新版本不会改写旧笔记。这个流程与浏览器再次上传并生成新资产ID不同。

在仓库根目录运行，指定已经安装独立包的Python环境和一个尚不存在的输出目录：

~~~powershell
python -X utf8 labs/114-multimodal-evidence/version_walkthrough_v2.py --python "你的安装环境/Scripts/python.exe" --output labs/114-multimodal-evidence/results/my-version-walkthrough
~~~

候选是明确的作者控制文本，保存为未审核笔记，不当模型成绩。脚本读回旧图字节，验证旧候选保存被拒绝、第二版需新材料包、隐藏资产后两版都不可读、恢复权限不回滚版本，并保留原保存回执。实际v2九项检查/26命令通过，见[报告](results/version-walkthrough-v2/report.json)。原始v1在读取中文命令输出时失败，独立模式忽略了环境UTF-8设置；v2为子解释器显式加-X utf8，旧脚本和失败目录保留。

六个书站机制交互位于EvidenceNotebookLab.vue，演示逆坐标、原件采样时钟、机械/语义分层、保存快照、回执恢复和完整分母。图像/时间数值与既有Python定位纯函数对照，其余为明确作者状态算例；它们不操作真实库。第8节与六道完整题解已进入正式1618；全书完成状态及本批生产站检查以页首记录为准。
