# 系统与应用资料：完整清单覆盖审计（第 180 批检查点）

> 此文保留第180批审计历史值。第219批后续：3528批记录，3589下载SHA全过，媒体仍2121无逐项记录；正文引用而待看媒体下限1323。raw URL仅映射固定路径，在线main字节未核。12个partial及GIF未播放保留；新增2SVG已看渲染及全部HTML文字但原生布局未核。当前完整清单见 `systems-corpus-audit-summary.json` 与 `systems-handoff-batch219.md`；不得以旧表宣称阅读完成。

审计日期：2026-09-20。范围只含本组 11 个 Datawhale 仓库的固定提交，不代表全书其他资料，也不代表上游当前 main。完整阅读与图像/音视频验收仍未完成。

## 结论与计数口径

固定清单共 6060 个文件，实际下载 3202 个，SHA256 全部与清单一致。批次台账 3127 条，加 39 份上游短占位检查，共 3166 个有记录路径。旧部分阅读的英文第六章已由第 59 批全文与译文映射覆盖，不重复计数。

602 是 record_kind=independent_article 且 full_text_read 的独立教程数量。其余 full_text_read 包含辅助源码、配置、Notebook 变体、图像记录等，不能把 2,228 个 full_text_read 路径说成 2,228 篇文章。81→82 个 duplicate 包含精确副本、全文读过的译文/变体映射；它们不都满足字节相同。853 个 non_tutorial 包含导航、规则/输出样例、领域输入和 39 份无正式正文的上游提纲，不能视作853份完整教程。

| 仓库 | 固定提交 | 清单文件 | 下载 | 独立完整教程 | 有记录路径 | 未有逐文件记录 |
|---|---|---:|---:|---:|---:|---:|
| datawhalechina/unlock-deepseek | `d999e479f420a620a87ab8af12dfa00df1584aff` | 58 | 24 | 3 | 24 | 34 |
| datawhalechina/hello-gpu | `9abf09618682c9c65ad5dfe288ceb9fa06a8e315` | 375 | 258 | 25 | 229 | 146 |
| datawhalechina/self-llm | `e0fe14a35123f5cab6d32cb9e716b571bf0994cf` | 1365 | 543 | 284 | 542 | 823 |
| datawhalechina/handy-ollama | `8993b28f69a48541bf22d09dda4169fb409294aa` | 225 | 83 | 25 | 82 | 143 |
| datawhalechina/llm-deploy | `55b79afdbc72508f2d19086809a4289ffee59a3c` | 202 | 102 | 31 | 102 | 100 |
| datawhalechina/zero-to-sglang | `d8f92c94c82e143606df316b85484370abe7502e` | 144 | 72 | 9 | 72 | 72 |
| datawhalechina/llm-universe | `77beb748047e8a0d8ff708716606a8e0b132dc45` | 343 | 61 | 15 | 61 | 282 |
| datawhalechina/llm-cookbook | `92440ede735a6c450228cb924a5ee488a6ae6415` | 474 | 264 | 79 | 264 | 210 |
| datawhalechina/all-in-rag | `583a61b09869bc3afc4552289171f6ec188f2c76` | 953 | 487 | 34 | 487 | 466 |
| datawhalechina/hello-agents | `b4aca1af44b7a492b4bfdec5aa100d556c65db54` | 1856 | 1253 | 80 | 1249 | 607 |
| datawhalechina/start-mllm | `e167d64e496391b4b0f88908c62e7e57b079099c` | 65 | 55 | 17 | 54 | 11 |

完整逐文件记录见 `systems-corpus-coverage-audit.jsonl`：固定 commit/blob/SHA、下载状态、实际台账与 read_scope 均可追溯。`systems-corpus-unrecorded-paths.jsonl` 每个未覆盖路径都有初步角色，角色判断不等于正文阅读。必需研究字段检查无缺项；早期记录没有直接写SHA时由固定清单关联，未伪补阅读发生记录。

## 为什么旧队列零仍不完整

旧队列来自初期扩展名筛选，漏掉了直接教学 Vue、Java、properties/XML 和 Cypher。独立全清单比对识别41项，全部已按固定Git blob下载校验；第178批已读11份Java客户端/配置及图导入脚本，第179–180批已读15份GPU组件/数学演示。剩14个GPU执行场景在 `systems-coverage-supplement-queue.jsonl`，未读不得以下载覆盖。依赖角色和已经读过的TS支撑映射见 `systems-coverage-supplement-dependencies.json`；通用Vue运行库未作为本次读过的实现。

旧 `systems-queue.jsonl` 继续为零只是旧筛选集合处理完。跨扩展名审计以完整6060文件清单为母集，后续复跑 `systems-corpus-audit.py`，不得只复跑旧队列并宣称完成。当前未发现无阅读记录的 .md/.ipynb/.py/.cu/.hip/.cpp/.sh/.json/.yaml/.yml/.toml 文件，但这不覆盖其他扩展名、无扩展名资源和外部链接。

## 图像、音视频与Notebook富输出

清单有 2579 个图像/音视频路径，其中 2501 个没有逐文件视觉/播放记录（2,489 图像、12 音视频）；78 个有记录也须遵守各自 read_scope。3张 self-llm 截图为partial：BaiChuan/image10.png、image11.png有红框遮挡；General-Setting/pic/端口映射.png有弹窗遮挡背景。未猜被遮文字。

通过已读Markdown/Notebook源码的字面引用解析，至少 1409 个无视觉记录的媒体路径被独立正文引用；这些是需要区分教学核心图与界面/装饰/示例的明确候选，并非全部可以排除。对应来源文章已加到 `systems-corpus-media-audit.jsonl` 的 source_references。解析不是渲染，无法覆盖动态JS、复杂Markdown目标或外部页面图片，不能把未匹配项当无关。

Notebook JSON审计发现13个image/png载荷、200个text/html、8个application/javascript输出项。`systems-corpus-notebook-rich-outputs.jsonl` 保存单元位置：这些只做了结构枚举，没有因此新看图片或执行网页。已有Notebook记录可能全文读过文本/HTML或局部图像，必须逐项对照，不把221项一概说全未读或全已读。

12个未播放文件逐路径位于媒体清单：self-llm 5个视觉模型视频；llm-universe 1个RL视频；cookbook 1个CS229音频；all-in-rag 2个多模态输入；hello-agents游戏3个背景/动作音效。RL的TXT已有全文、JSON文本映射已核，但视频画面/声音与字幕时间戳没有由此验收。输入视频、音效不扩成新的本书选题。

部署两份PPT（第172批）已读全部DrawingML文字和指定嵌入PNG；Introduction的GIF只看返回静态帧、EMF1–3未看；蒸馏2个SVG备用表示未看，image14/19原图右侧已裁切。未渲染整页PowerPoint，因此整体布局未验。RAG输入PDF只按角色抽取首段，不继承为原论文/书本全文阅读。

## 上游占位、残稿与格式问题

39份短占位全文检查单列于 `systems-triage.jsonl`；9份有实际内容但上游未完成稿已按全部现存文字阅读。这48份都逐项收录在 `systems-corpus-exceptions.jsonl`，不等同本书未完成章，也不能拿它们的空标题代替本书解释。

| 未完成类型 | 仓库内路径 | 依据 |
|---|---|---|
| incomplete_upstream_draft | datawhalechina/unlock-deepseek/appendix/成本.md | systems-batch01.jsonl |
| incomplete_upstream_draft | datawhalechina/self-llm/models/Qwen3/01-Qwen3-模型结构解析-Blog.md | systems-batch01.jsonl |
| incomplete_upstream_article | datawhalechina/llm-deploy/docs/chapter4/chapter4_1.md | systems-batch07-deploy02.jsonl |
| incomplete_upstream_article | datawhalechina/llm-deploy/docs/chapter6/chapter6_0.md | systems-batch08-deploy01.jsonl |
| incomplete_upstream_article | datawhalechina/llm-deploy/docs/chapter6/chapter6_1.md | systems-batch08-deploy01.jsonl |
| incomplete_upstream_exercise_code | datawhalechina/llm-universe/notebook/附/DW高校行/streamlit_app.py | systems-batch09-universe02.jsonl |
| companion_notebook_incomplete_upstream | datawhalechina/llm-universe/notebook/附/DW高校行/langchain_demo.ipynb | systems-batch10-universe04.jsonl |
| companion_notebook_incomplete_upstream | datawhalechina/llm-universe/notebook/附/SCNet/base.ipynb | systems-batch10-universe04.jsonl |
| incomplete_upstream_draft | datawhalechina/hello-gpu/docs/part4-models-agent/chapter18/index.md | systems-batch16-gpu03.jsonl |

两份.ipynb在固定字节上不是有效Notebook JSON，但实际源码内容已读，不能简单记为“没读”：

- `hello-agents/Co-creation-projects/pamdla-MindEchoAgent/main.ipynb` 实际是159字节Python文本，第52批全文读取；本次JSON再次报开头Expecting value。
- `hello-agents/Co-creation-projects/bichchibui5-hub-EmailSmartAssistant/EmailSmartAssistant.ipynb` 首Notebook后拼接独立cell对象，第53批按25个cell全部源码/文字读取；本次原始CRLF字节解码报Extra data第237行char7891，早期universal-newline字符串char7655，两者偏移口径不同，不是新版本。未修上游或执行。

## 外部实现、不可得来源和未知范围

- `hello-gpu/apps/gpu-atlas/amd/index.html` 是约7.94MB混淆生成包。第175批仅读前1300字符、标题/脚本结构；图谱教学内容未读，私有原模块不能从公开README获得。这个未知项不能因为标non_tutorial生成产物就消失。
- `hello-gpu` kernel实验公开curated汇总；未提交的raw logs不可用。14份evidence CSV已下载但没有独立逐表记录，仍列清单；文字中已读过的表格不是逐字节来源自动通读。
- `hello-agents` 外部HelloAgents/FastMCP/平台服务实现未因读demo而算完整读；有的requirements精确固定0.2.8/1.0.0，有的范围或滚动依赖。精确版本声明与已取得完整依赖源码是两件事。
- 固定 `YYHDBL-HelloCodeAgentCli` 社区副本入口引用的version.py/calculator.py未在快照提供（第103批交接）；LearningAgent缺config.py/tests（第76批），不能根据README覆盖率或外部框架品牌补猜。
- `llm-deploy` YOLO detect/export所需models/utils未在该固定清单提供（第96批）。脚本全文/AST通过不等可运行完整项目或量化部署实证。
- GPS项目网盘的data/GDL/prompt/原始日志未固定未读（第136批）；CodeTutor外部题库同样未固定。并非网络请求失败，本组没有扩大下载这些外部数据。
- self-llm里的远程模型代码、权重、Nightly/main依赖、SDK和模型服务仍按逐篇笔记给出边界；本组不以论文/模型名出现来计原文精读。根代理的一手论文阅读另有记录，不能与此表混算。
- README的外部PDF release、视频课程、完整博客/论文，除另有真实台账者之外未因阅读入口而完成。外部资源总全集尚未逐链接固定，`systems-corpus-media-textual-references.jsonl`仅是媒体文字引用索引，非完整文献全文台账。

## 非教程输入与不展开的材料

第173批375项是领域输入角色分类（323菜谱、51员工手册、1RL章节输入），绝非375篇全文阅读。PDF/DOCX/PPT、训练样本与作者生成输出都按实际首段/字段/全文范围分别记。其使用者是检索或训练程序，不能据放在教程仓库就把所有业务事实扩成课程。

其余未有逐文件记录包括76通用应用界面、23站点/维护实现、133构建/生成元数据、54环境模板、73数据/二进制产物、4应用支撑配置、1可编辑图源、1Coze压缩包。是明确未读角色清单，不是全部已经获准排除。Coze压缩包尚未做包内清单，内容未知；本文不猜其是镜像。敏感环境文件不在审计输出中展示取值。

## 当前检查与后续

本次只执行自有哈希、JSON、路径和独立数学核算，没有运行上游代码、Maven、Vue、数据库、API或GPU。第180批微型归约、Softmax、矩阵乘、在线Attention、RMSNorm只做了标准库算术对照，见 `systems-gpu-journey-arithmetic.json`。

继续14个GPU场景源码，之后更新此审计；核心图像候选逐步按正文实际用途确认。全书网站、正文完整度、实验和发布均不由这份研究计数验收。
