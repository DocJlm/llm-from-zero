# Llama 家族首轮完整读研交接

日期2026-09-20。只改分配的 `research/reading/llama-family-*`、`.references/llama-family/**`。没有正式正文、站点构建、部署、权重下载或云计算。本轮是研究包完成，不是整套 Llama 成品或全书完成；原 Datawhale 剩余任务保留。

## 完成范围

四份核心报告合244页：LLaMA v1 27页、Llama2 v2 77页、CodeLlama v3 48页、Llama3 Herd v3 92页。文字含参考、附录、致谢实际逐页读；全部报告图表均实际看图，PNG具体页与图/表范围写在各primary笔记。参考文献条目读完不等其外链全文读完。

固定历史LLaMA/Llama2/CodeLlama/Llama3推理核心文件，以及中央Llama3/3.2视觉/Llama4必要模块已经逐文件实际读；当前中央3.0/3.1/3.2文本/3.2视觉/3.3卡全部读。51条来源记录中49条full_text_read、1条partial（sku_list只读相关完整函数）、1条duplicate（旧3.0卡对中央卡全文diff）。全部51条本地文件SHA复核通过。下载/渲染/旧207条命中索引不算新通读。

## 入口

- `llama-family-design.md`：root已批准的总体方向，现同步四报告阅读状态。
- `llama-family-experiment-design.md`：读完后的B/C具体实验设计；Lab43负责A，本文不重做A。
- `llama-family-llama1-primary.md` / `llama-family-llama2-primary.md` / `llama-family-code-llama-primary.md` / `llama-family-llama3-primary.md`：逐页、图表及原文疑点。
- `llama-family-llama3-code-cards-primary.md`：3.0—3.3卡、历史3.0与中央实现、3.2视觉代码及输入协议。
- `llama-family-llama4-code-primary.md`：iRoPE/路由/early fusion的真实源码及边界。
- `llama-family-source-records.jsonl`：逐文件版本/SHA/真实范围/知识点/教学观察。
- `llama-family-code-evidence.py/.json`、`llama-family-validation.json`：实际CPU与来源复核；旧`llama-family-llama2-code-evidence.py/.json`保留。

## 最影响教程的事实

1. Llama3 Herd全文结果指3.1；正式3.2 Vision 11/90B以总参数命名，不等报告研究3-V底座8/70/405B各自正式发布。3.2小模型剪枝蒸馏，BF16128K/量化8K；当前卡日期10月包含量化更新。
2. Llama2 GAtt末答监督、RM margin、RS/PPO，与3.1 RM去margin、RS/SFT/DPO、DPO去格式token+chosen NLL的变化可支撑B。推理ChatFormat不包含训练loss mask；mask直接目标不等前序表示无梯度。
3. CodeLlama v3补70B，70B模板与早期INST不同；PSM/SPM先字符切再分词，真实SentencePiece隐式空格会影响编码。报告共同训练图500B与70B基础1T未完全对齐，不补造额外阶段。
4. Llama3图13任意标签替换会改变模型排名，不能把对答案顺序稳健推广到所有标签。图27 FP8吞吐含一台可容纳副本的资源因素；当前3.3卡资源段与单行口径不一致，避免拿它反推效率。
5. Llama4固定MoE为top-k sigmoid**输入门**，不是归一化输出加权；参考实现计算所有专家的零/非零输入，detach不提供可训练路由。C应使用明确原创可微机制，区分参考推理行为。
6. Llama4固定model.py单token解码local mask为空；带已有cache的多tokenmask形状也不匹配。局部CPU实证只说明该文件边界，不能推断其他推理引擎或发布权重有相同问题。
7. Llama3.2视觉当前源码图像KV在缓存前扩至Q头数，并常驻max_seq² bool mask，理论GQA容量不等实际分配。encoder padding mask只遮pad到pad，真实query仍看pad；8倍数输入还添8。研究笔记据实际函数保留这些差异，不照docstring换成理想实现。

## 实际检查和复验

工作区根目录执行（输出必须新路径）：

```powershell
.\.venv\Scripts\python.exe -X utf8 research/reading/llama-family-code-evidence.py --output research/reading/llama-family-code-evidence-review.json
```

脚本只AST抽取已经读过的指定函数，不import整个上游包或构造真实模型。Torch2.8 CPU：真实top-k/sigmoid/SwiGLU结果与独立math oracle一致；输入门和错误输出门不同；detach梯度行为确认；SDPA输出1.5和同块oracle3的反例；cached块形状失败；视觉padding实际访问与补8行为。不同cwd复验与原JSON逐字一致，既有文件拒覆盖，51条来源SHA一致。详情在validation。未做CUDA、完整权重/训练、实际图像或工具调用。

## 剩余与边界

Llama4公开HF元数据锁Scout Instruct `92f3b1597a195b523d8d9e5700e57e4fbb8f20d3`、Maverick Instruct `73d14711bcc77c16df3470856949c3764056b617`；各固定config.json未认证401，没下载到就不记已读。公开sku_list的L4 arch_args为空。正式写具体未核维度前另补官方小配置或留未知；B/C原创机制不依赖这些数字。

Llama4博客图片/外链未全部看，只有正文full；不存在已读独立Llama4报告。当前量化loader、checkpoint重分片、tool_utils以及未列源码未通读，完整部署/量化/多图端到端仍未验证。Muse是另一官方家族入口，未称Llama5。完整许可证适用分析、额外评测实现和生产训练数据仍保持对应未知，不用他家细节填空。

下一步由root分配正式模型/带读草稿及实验编号：家族两篇、至少三篇核心带读方向已通过；建议B优先，C次之，Code FIM按本书语言建模/代码专题安排。本包冻结后新增改动用新的补充记录，避免改写审阅依据。
