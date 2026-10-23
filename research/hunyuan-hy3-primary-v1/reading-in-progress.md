# Hy3原文阅读进度（本批未完成）

2026-10-24，父4d755137。新下载不自动记已读，正式仍327+7。此文件供同批续读，最终逐文件台账另行登记。

## 已实际完成的范围

- Hy3-preview与Hy3两个GitHub固定版本的README_CN.md和README.md正文、架构/基座表、部署示例、链接和声明全文已逐字读；图片与链接的目标另记，不因README已读全算已核。两repo分别固定38ac237dc0bf4329f054d09054aaf22fdaf6f553和b20268970234437e73665fdce202e574eda598f5。
- 官方公开文章hy3-preview和hy3，读取publicList中原始content并生成仅将URL替换成编号的等义阅读副本。preview副本29420字符按[0:10000]、[10000:20000]、[20000:end]完整实际读；正式副本5720字符全文实际读。早先一次过大输出被截断，不计完成，后来三段补读才闭合。URL顺序保留*.links.json；源码原件不改。视频、外链DOCX与现场产品未看/运行，不宣称效果验证。
- 四份HF config.json全文读：preview、preview-Base、Hy3、Hy3-FP8；主尺寸相同，首层Dense，其余79层MoE；192路由+1共享，Top8；Dense中间13312、专家中间1536不是同一个量。H4096，Q64×128=8192，KV8×128=1024；不把H/64=64冒充显式head_dim128。FP8配置排除embedding/lm_head，静态activation与KV设置；config中dtype仍BF16，不能据此说全部FP8或全部BF16。未下载权重。
- HF Hy3 chat_template.jinja全文读，实际模板执行待做。no_think默认；low/high；非法None等拒绝；fallback reasoning_toolcall_retry强制high并关generation_prompt。有tools时默认保留思考字段，无tools默认不保留旧user之前的思考；system消息拼接；工具调用arguments要求mapping并遍历items。工具响应不打印tool_call_id/name，需谨慎解释并核封装前提。raw_last_assistant、训练EOS和最后assistant续写分支不能混为“生成后模型行为”。
- 已实际view_image两张Hy3 GitHub图：benchmark.png（12组图）、benchmark-appendix.png（完整40行及脚注，显示时缩到2688×3760）。尚未转录核算。其余preview图已缓存但尚未实际看。
- 三仓head/tree只看版本/文件清单，未读全仓。Hy4 README仅web工具返回的架构段局部，完整文件和官方文章虽缓存仍未读，不能给Hy4全文信用。
- 已读已有Hy3 Datawhale记录（systems-batch38-self02.jsonl第1条，已有全文信用），不重复通读计数。原教程路径/模型名/端口/假天气结果疑点保留；本批会以一手配置补原先尚未核实的尺寸与日期，其他部署问题不会凭模型卡消失。

## 当前观察（等待独立计算和来源映射）

两版同列295B总、21B激活、额外声明MTP3.8B、80主层+1MTP、256K。预览为腾讯社区协议、正式README为Apache2；这里只登记文件身份，不给许可法律解读。正式博客显示2026-07-06，preview2026-04-23；后台公开/迁移时间与展示日期不同，不能反推成模型首次发布日期。

正式中文版/中文博客写跨脚手架分数“标准差控制在4个百分点以内”，英文README写accuracy variance within4%，量纲和统计量不同。没有分数列表和样本规模，不能擅定4%是方差、范围或普遍鲁棒保证。

正式博客内部幻觉12.5→5.4、多轮问题17.4→7.9、常识错误25.4→12.7；对应百分点与相对变化需分开算。专家盲测270人/2.67与2.51（满分4）缺任务数、方差和置信区间；均分不是胜率。MRCR42.9→75.1未公开完整长度条件。产品证言的成功率/用量/时延缺统一分母，不混合当统一控制实验。

正式附录*表示作者自测，多处单元格有斜线双值；最高reasoning tier并不等于同输出预算。SWE用SWE-agent，内部Hy任务主要Claude Code但GPT5.5例外用Codex。Terminal2.1: Terminus2/xml/4h/16CPU/32GB/500episodes；DeepSWE2h/2CPU/8GB；NL2repo ClaudeCode250turn/12000s/4CPU/32GB。SkillsBench79纯文字、3次均值；WildClaw35；MCP100调用代替旧20，500题与Gemini2.5Pro judge；ClawEval105题/20260325与Gemini3.5Flash judge；FrontierOlympiad用gpt-oss120B high judge。这些是作者的评测条件，不是本批执行。

正式12图选取的某些对照值来自附录斜线后自测列（如MCPAtlas GLM5.2 82.6而非76.8），不按同一列机械排序；缺值保留。附录含40项，不混成基座20项或12个概览图。

preview官方示例含未检查外链文档，不能按示例证明泛化；读书例中把12岁排除于其自己所写12–18岁范围之外，有可见内部推理疑点，尚未打开原日志，不判断人物真实归属。产品文案未替代可核验标签；不复制演示任务充当原创实验。

## 剩余本批

看并核实际采用的preview图/官方附录和正式图身份；读取/去重HF卡与模板差异；按需要读训练/强化学习指南；完成有依据的版本与架构/资源/评测算术、模板有限检查；形成Hy3专题、原文带读及完整原创实验设计候选；真实台账与验收/保留检查；私有提交推送。完整采用模型源码、小张量合同和新实验实现后续单列，Hy4及HY2原文缺口继续保留。

## 同批后续已读补记

已实际看五张preview GitHub图：bench_stem、bench_context、bench_agent_overview_v3、bench_claw_agent、bench_claw_agent2。HLE脚注明确国内text-only/海外full-set，不能横排成同任务胜负；原图Terminal2.0为54.4，正式表回列preview的Terminal2.1为58.0；WideSearch原70.2、正式表回列67.8，未解释的条件差异须保留。Hy-Backend旧54.7与新Hy-Backend2.0回列12.2不是同一个版本。

已实际看官方preview完整附录（30行）和正式完整附录（40行），及正式RL训练图。preview SkillsBench72题得25.6；正式SkillsBench79题回列29.1，不能把两数当同评测。preview注明SWE系列用非思考模式、WildClaw/SkillsBench亦非思考，其他对应模式另列；正式附录则称最高reasoning tier。正式GitHub附录比官方博客多ProgramBench脚注（主表没有对应行），并有Terminal2.1 DeepSeekV4flash52.58/52.6小数位差异；所采用Hy3/preview两列需独立保存各版本而非覆盖。官方主12图与GitHubbenchmark.png字节相同，其他图字节不同，不能因同名标同字节。

已读差异01–06全部：四HF卡复用已读GitHub基底+全部差异，无新增全文信用；正式与FP8模板同字节；preview模板与正式的全部差异已读。preview使用旧特殊符号，无:opensource；非法effort静默转no_think，interleaved_thinking默认false且无tools时强制false，仅最后user之后的assistant保留推理。正式preserved_thinking新语义可保留更早轮次，与preview不是变量改名。工具call结构都要求arguments对象；低/高模板起始相同但effort文字不同，不等于模型推理轨迹或固定预算相同。

已全文读Hy3/rl/README_CN.md（EN未读）。来源是已核固定GitHub指南，非本机128H20运行。指南固定verl220e9039902c6db56860e2afd659803dc34ec005、Megatron-Bridge df0852cf94c674de07f9f7ef933c484de8aca505、Transformers5.6、Modelopt0.44rc5；TransferQueue主分支和镜像缺digest。128prompt×16响应与mini_batch128的真正参数单位须查脚本/verl实现；仅关group std不等于完整Dr.GRPO，重算仍存边界激活、30%不是通用值，另记待核。图上首段差值约0.015以上、验证曲线非单调，不能照抄“全程小于”“稳步上升”为数学断言。val图标签math_dapo，不足以单凭图认定AIME具体划分，原始日志/种子未给。原图保留，只按作者声明和可见曲线分别描述。
