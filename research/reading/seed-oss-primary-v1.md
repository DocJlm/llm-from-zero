# Seed-OSS固定资料、预算路径与候选稿

2026-10-26，父提交`ac880faf08bcad7c60799e385872e49eb627bcc8`。Goal active。本阶段完成Seed-OSS采用范围的一手阅读、无权重机制核查、两篇候选和原创实验设计，尚未正式整合、未创建Lab158。整书正式内容仍为369正文+7导航。

## 阅读与版本

- GitHub `ByteDance-Seed/seed-oss`固定`98e12be7c784c46ea98a4f816babb09965899ae0`，本次检查master仍相同。README当前补181–618行，前1–180行复用seed-intake；重读1–80。LICENSE、MODEL_CARD、五个inference文件和requirements已读全文；预算图1张（三面板）实际看图。README全文状态来自范围并集，不重复算论文。
- HF Base=`866afe247a1b86c297a2343900a6aa63747d2a67`，Base-woSyn=`0788e4252b6a1d3a6fa8c3b256354982b592a1bb`，Instruct=`497f1dca95ebdec98e41d517b9f060ee753c902f`。三份README相对固定仓库的所有diff已读；主体、模型卡、许可、配置/模板按SHA映射，见`duplicate-map.json`和`readme-differences.txt`。
- 配置、独立聊天模板、special_tokens_map和两份generation_config读完整；tokenizer_config只读标量元数据和ID0–8，9–127占位条目未逐条语义阅读。tokenizer.json仅离线加载并作行为核验，权重索引只读结构/元数据、771名称集合交叉，均不冒称逐词/权重通读。
- 安装版Transformers4.57.3的configuration_seed_oss.py全文、modeling_seed_oss.py第1–493行因果语言模型路径已读；尾部分类/问答包装未读，modular_seed_oss.py仅缓存未读。Context7仅使用返回的生成API片段。一次组合输出被截断，未计读；后续按文件和有界片段重读。
- 共43个新缓存文件+2个旧锁定文件，45项SHA锁。上游快照只在`.references/`，不提交。0新增论文全文信用、0Datawhale信用。原Seed1.8/2.0/2.1卡仍缓存未读，本阶段未改变其状态。

## 已确认的技术边界

1. 残差5120→查询10240（80×128）；键值各1024（8×128），每10查询头共用一KV头；O投影回5120。不能套hidden/heads推导覆盖head_dim。类默认hidden4096/RoPE10000与公开检查点5120/1e7不同。
2. 稠密参数公式、meta形状与三份索引元数据同为36151104512；771参数名一致、15分片。meta构造没有数值权重和前向，索引不是权重内容验证。2字节权重算术72302209024B；512K、batch1、64层、8KV头、128维、2字节的纯KV估算128GiB，非实测或总显存。
3. 预算进入Jinja系统提示；生成脚本另传max_new_tokens且明确do_sample=False。−1/省略不加预算提示，0预填闭合思考；513反思间隔256，大于16384间隔1024，模板不是推荐值校验器。−2被接纳、False走0、None/字符串抛TypeError，教学包装须额外验证。
4. 0–2号BOS/PAD/EOS被skip_special删除，3–8思考/反思/工具标签special=False仍保留。解码整个输出包含提示，0预算预填不能计成新生成；模型自报token不是独立计数。
5. vLLM例程的T/top_p与HF脚本贪心不同；`type=bool`会把字符串False解为真。解析器示例只处理首个tool_calls；默认工具说明将number映成int，而JSON模板保留number。这里只运行无副作用的非流假调用，0真实OpenAI/vLLM/天气请求，不扩大为全框架审计。
6. RULER表只标128K，不能改成512K结果；预算图IFEval不单调、数学代码档位上升是作者报告，缺逐题方差不可补曲线。woSyn仅排合成指令数据；开放结构/权重不等于完整训练配方。HF安装文档与仓库、requirements版本要求有差异，逐份保留。

## 实际运行

`check-adopted.py checks-v1`退出0，43项通过，见原始log、逐项结果、模板渲染ID、形状和调用计数。默认HF生成配置触发temperature/top_p可能被忽略警告，与do_sample=False核验一致，原日志保留。

小型随机结构：2层、hidden32、8Q/2KV/head8、MLP64、vocab64，共26976参数。CPU13次实际前向、63输入token位置、8生成token（两条4-token路径）、1反向、0优化器更新。全前缀与缓存末位logits误差`3.725290298461914e-08`；改变末输入不影响前缀，缓存/无缓存贪心ID一致，全部参与梯度有限。36B数值前向0，能力/512K/吞吐测试0。

首次驱动121.28秒完成，期间未重启；只读进程显示在imports完成前尚无输出目录。额外import-probe约5.32秒退出0，仅导入模块，无模型构造/推理；无法据此确定首轮等待原因，不归因杀毒、模型计算或网络。无残留运行会话。

写作核查：两篇各8节/6答案，实验设计8节；严格KaTeX和本地链接结果见`writing-check-v1.json`。未改站点内容，因此未重复构建/浏览器测试；不将上一阶段站点验收算作新稿已验收。

## 产物与下一步

- `seed-oss-primary-v1/candidates/model-seed-oss.md`：从预算与token口径讲结构、上下文、缓存、解码与工具边界。
- `seed-oss-primary-v1/candidates/paper-seed-oss.md`：模型卡/README/代码带读，明确不是论文；展开参数公式、实际控制流和证据范围。
- `seed-oss-primary-v1/experiment-design.md`：原创双计数器，固定数据划分、独立评分、三类token账、S/F/H条件、训练恢复、三seed与CPU→多GPU设计。数据/训练/队列均尚未实现。
- 按`seed-oss-primary-v1/adoption-next.md`落地Lab158，再三正式页/交互/下载/本地验收；随后Seed现代及其余分支、所有家族/17方向/Datawhale逐篇/Notebook/练习/去重与最终公开验收继续。

没有权重下载、依赖安装、付费API、GPU、子代理、新试听或云费。仅私有备份；全书未完成、仓库未公开、Pages未上线。
