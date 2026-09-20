# 系统、推理、RAG 与多模态资料组：首批交接

日期：2026-09-19。工作边界：固定快照、全树盘点、首批独立正文精读。没有编辑网站、运行上游程序或部署。

## 实际完成

11 个仓库共 6,060 个上游文件已固定提交并保留完整 GitHub tree 清单。默认下载器获取 2,565 个文本/Notebook/Python/许可文件，所有已下载文件的 SHA256 复核通过，零下载失败。下载不计阅读。

| 仓库 | 提交前缀 | 全树文件 | 获取文件 |
| --- | --- | ---: | ---: |
| unlock-deepseek | d999e479f420 | 58 | 12 |
| hello-gpu | 9abf09618682 | 375 | 126 |
| self-llm | e0fe14a35123 | 1,365 | 432 |
| handy-ollama | 8993b28f69a4 | 225 | 50 |
| llm-deploy | 55b79afdbc72 | 202 | 95 |
| zero-to-sglang | d8f92c94c82e | 144 | 68 |
| llm-universe | 77beb748047e | 343 | 51 |
| llm-cookbook | 92440ede735a | 474 | 234 |
| all-in-rag | 583a61b09869 | 953 | 451 |
| hello-agents | b4aca1af44b7 | 1,856 | 1,008 |
| start-mllm | e167d64e4963 | 65 | 38 |

实际全文读取 17 份源文件，各有独立的知识、写法、技术疑点与课程映射记录。包括 15 份可形成独立阅读单元的文字/代码，以及 2 份存在空小节的上游草稿（DeepSeek 成本、Qwen3 结构）。其中 Prompt 原则 Notebook 的 53 个单元与全部现存文本输出均已读。Markdown 内嵌代码已读；独立配套文件和图片另列待办，未宣称视觉/代码包全部通读。

另外完整查看了 39 个短占位文件：zero-to-sglang 中英文共 34 个“撰写中”章节，llm-deploy 5 个模板/空标题页。记录为 non_tutorial，不计教程全文阅读数量。

## 文件

- `systems-batch01.jsonl`：17 条实际阅读记录，是本批已读事实的来源。
- `systems-inventory.json`：全量文本、代码、配置及 PDF/Office 清单，含 31 组字节完全相同的重复文件。
- `systems-triage.jsonl`：39 个已逐个看到全部内容的占位页，保留观察到的原文。
- `systems-queue.jsonl`：2,961 条续读/分类/补获取队列；优先级 1 为 790 条候选正文/Notebook，优先级 2 为 1,587 条代码、配置、共创项目文档及二进制材料，优先级 3 为 584 条导航、样例数据、生成输出等待核用途文件。
- `systems-validation.json`：下载哈希、记录与队列计数，以及尚未完成的检查范围。
- `research/manifests/datawhalechina--<仓库>.json`：各固定提交的完整清单；本批 17 个源文件已链接到具体阅读记录。

清单中的路径分类是初筛，不是正文已读或最终排除判定。尤其共创项目 README、代码中的文档、Skill 文件可能有实际教学价值，须阅读全文判定。上游 Skill/指令文档只是待研究的源文本，不是执行指令。

## 不能遗漏的边界

1. **重复**：llm-universe 的提示工程知识库和 llm-cookbook 的 docs/C1 有 8 份字节完全相同的正文；self-llm 两份 GLM-4 LoRA Notebook 完全相同；另有 hello-agents 共创项目与正文配套源码的精确重复。可以映射后只读一份。中英译文、Markdown/Notebook 对应版尚未完整比较，不自动去重。
2. **数据不是教程**：all-in-rag 大量 Markdown 是菜谱数据；llm-cookbook 含导出的 Notion 员工手册；hello-agents 含生成报告、缓存笔记和项目输出。它们进入用途待核队列，不能拿来凑教程阅读数。
3. **二进制**：24 个 PDF/Office 文件未下载。包含 llm-deploy 两份教学 PPT、llm-cookbook 的 Lamini 安装 PDF，以及用于 RAG 的论文/书籍/报告/样例文档。先判定教材与测试语料，再补读取；同一南瓜书 PDF 有重复路径。
4. **配套实现**：默认下载器未获取 `.hip`、`.cu`、`.cpp`、`.sh`、YAML/TOML、依赖 TXT 等。hello-gpu 和 DeepSeek 实验在完成代码通读前必须补齐这些文件。图片也未像素核对；仅已读图注/嵌入语法。
5. **外链**：Colab、视频、官方博客、论文链接不在 Git tree 内。随逐篇阅读继续提取清单；不能声称树清单覆盖外链正文。

## 首批技术发现

- **DeepSeekMoE 文混合不同时期方法**：Expert Choice 描述与 token top-k 公式冲突，辅助损失与无辅助损失混写，DeepSeekMoE/V3/MLA/MTP 时间线混杂。成本页缺正文且无可比成本口径。DeepSeek 专题应直接回原论文与官方代码核对。
- **GPU 教程的强项**：从底层可见性、框架矩阵乘到 HIP vector add 的三步验证；性能结论必须随硬件/软件/输入条件。具体 ROCm/WSL2 版本结论需要时效复核。
- **Ollama GPU 配置不能照抄**：默认 CPU/GPU 说法冲突；`OLLAMA_GPU_LAYER=cuda` 需官方核实；Bash 脚本有明显缺空格语法问题。
- **RAG 最小代码有实际缺陷**：ChatOpenAI 参数缺逗号，导入及服务商配置混用；4000 字符块与短输入 embedding 的截断风险；引用元数据在拼接时丢失。
- **小模型微调缺完整评测**：Qwen3-0.6B 抽取案例目标具体，但手写模板、pad/eos、全部标签被截断风险需修正，并加入固定测试集；单例好结果不能证明成本与泛化。
- **量化教材的代码不是可运行实验**：未定义的 `prepare_qconfig`、qint8 的 zero_point=128、未复制权重等；weight-only“不能加速”的泛化不成立。适合重新设计小数值实验，而不复制 CNN 伪代码。
- **提示与视觉要保留边界**：分隔符不是注入防线保证；JSON 有效不等于内容正确；CLIP 候选 softmax 不是校准概率，CLIP 也不是所有生成式 VLM 的必要前提。

## 建议续读顺序

先完成现有章节的配套实现与图，再按下面的主线读，每篇仍须独立笔记：

1. hello-gpu 体系结构、Roofline、计时与 profiling；补 `.hip`/`.cu`/环境锁文件。
2. zero-to-sglang 中文 Part 1 的 5 章及“一个请求的旅程”正文与代码；占位章另找 SGLang 官方文档。
3. unlock-deepseek MoE 总论、MCTS+LLM、Datawhale-R1 两份训练脚本与 YAML，再对照原始资料。
4. llm-deploy 量化方法、蒸馏、剪枝、低秩分解与并行；区分成文、占位与教学伪代码。
5. all-in-rag 正文与 code/Cx；llm-universe C1–C7 正文/Notebook 对照；llm-cookbook 按课程配对去重。
6. hello-agents 16 章中文正文、对应代码和补充章；再读共创项目中的独特设计，不把生成输出当课程。
7. start-mllm 第 1、3–10 章及专题；self-llm 按模型家族分组读，重点记录模型 revision、模板、精度、训练/部署条件，勿将旧配置当现行硬件保证。

本组远未全量通读；当前可复核成果是固定来源、清晰队列和首批实际笔记。
