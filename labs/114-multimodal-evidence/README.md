# Lab114：让图像和声音证据回到原件

本目录在制作1618综合项目。A层身份/定位、材料包/候选机械核查，以及接入Lab96同库的持久审核/保存/回执和CLI已实现；完整模型设计与适配、可安装新版界面、正文后半和网站验收仍待。A层49项及只读CLI12项、材料包首轮42项检查通过；持久层首轮42项、补充14项及v2读取复核另有实际记录。这些都不是OCR/ASR成绩或完整助手验收。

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
