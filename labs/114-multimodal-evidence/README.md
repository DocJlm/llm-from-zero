# Lab114：让图像和声音证据回到原件

本目录在制作1618综合项目。当前只完成A层媒体身份、派生视图与引用位置解析；完整模型设计、本地助手接入、保存回执、正文后半和网站验收仍待。已有49项有限检查通过，不是OCR/ASR成绩或完整助手验收。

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
