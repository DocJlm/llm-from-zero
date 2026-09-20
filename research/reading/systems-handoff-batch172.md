# Systems 批次169–172交接

2026-09-20。2676条记录，602份独立全文，3150已下载文件SHA均通过。P2归零；剩余P3 424项仍待角色复核/相关正文阅读，不代表全语料完成。

169：7份issue配置全文；2锁文件/贡献名单/根许可按明确范围检查后记non_tutorial。170：15份RAG输入PDF固定SHA、页数和第1页前700字符；南瓜书两文件完全相同去重。MS财报第1/2页提取为空，未视觉读，身份只依据文件名/教程输入引用。171：DOCX/PPTX及2数据集和6作者输出按实际片段检查输入/输出角色，均非正文通读；无准确率统计或训练。172：llm-deploy两份课件全部29页可提取文字、全部notes及29PNG+1GIF返回静帧阅读；3EMF/2替代SVG、GIF余帧、完整排版未验证，记录明确。

## 可用于书中的观察

- Introduction第6页“QAT必须完整训练数据集”表述过度绝对；同页LLM-QAT图显示教师生成数据，需以原报告核具体数据需求。第5页权重低秩近似与第8页LoRA增量要区分，后者不自动压缩底座。
- distillation第9页截图多教师平均logits，不能写成平均概率；自有2类算例softmax(mean logits)=[0.731059,0.268941]，mean softmax=[0.690399,0.309601]。仅数学复算，无训练。
- 同页shape相同不证明token词表对齐；截图未展示padding/shift/mask及损失归一化，保留为片段待核，不能断言完整实现缺失。
- 第7/10页白/黑盒定义按logits与概率拆分仍有边界，不能从闭源标签直接推导可取得的输出类型。CoT图是方法示意，不能泛化所有长解释都提高正确率。

## 后续一手资料入口

课件出现MiniLLM、BabyLlama、In-context Learning Distillation、LLM-QAT、Self-Instruct及Socratic CoT；当前只是课件和嵌图阅读，不算原论文精读。MiniLLM与已有MiMo KL讲解相关；BabyLlama/ICL distillation可补小模型与蒸馏专题时按需要核原报告，不盲目扩展。handy-ollama的RAG输入为22页DeepSeek-R1报告，当前仅输入角色检查，不能标记报告全文已读。

## P3重盘点

此前粗分“support”并非大量未知核心源码：424项中all-in-rag有323份菜谱输入和1份easy-rl输入，llm-cookbook有51份Notion员工手册输入；其余是导航/仓库介绍/写作模板、1作者生成计划以及网站壳和GPU atlas/ Kimi-VL HTML。下一步通过loader引用确认样本目录，按non_tutorial/domain_reference如实排除领域正文，再读相关写作说明/余项。未改网站或运行上游。

记录见systems-batch169…172 JSONL；systems-rag-input-role-crossrefs.json；systems-deploy-slide-text-extraction.json；systems-deployment-slide-static-evidence.json。配图提取证据在.references/systems-deploy-slide-evidence/。
