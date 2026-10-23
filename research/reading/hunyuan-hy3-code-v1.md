# Hy3采用骨干、分词与训练数据边界

2026-10-24，父b07c8349360e9bf8febddf9fdd2c79364266911b，Goal active；上一轮原文与设计属实质进展。本轮完成可审查的源码/分词/CPU边界批次，修订两个8节6题候选与Lab148完整8节设计。正式仍327内容+7导航，没有修改docs/labs或公开站点。

## 固定版本与实际阅读

Transformers v5.6.0固定3e80155a968c1080f11b2710e8b31741ac5ab0ed；vLLM当前快照固定1a1540480dd202a14067cac3eb5c2449f6fd38ef，不能反推发布当天服务实现。四HF提交继承前批。源码/元数据获取41条，新缓存51文件包含分词器复制及合成模板优先级夹具，不是51份通读材料。

27条具体阅读记录见hunyuan-hy3-code-files-v1.jsonl。完整读生成模型/config/modular、固定模型文档与测试文件；vLLM主模型/MTP、推理和工具解析器全文，eagle适配与另一路MTP worker适配全文；propose仅511–780、speculative配置和tokenizer加载/模板路径按精确范围。正式微调中文指南、DeepSpeed train.py/train.sh、LLaMA-Factory小模板注册文件全文已读。模型测试文件只读未运行。

四tokenizer.json实际加载并只检查选定条目/往返，不把120000基础项逐项标已读。四索引全键程序统计，人工查看采用MTP键；无权重形状/dtype/数值读取。Base generate_config.json全文读。两大训练补丁、剩余中英指南、HF缓存/mask工具、解析器测试/registry等仍未读，明确列在adoption-next.md。0新增完整论文或Datawhale信用，整个框架、服务或家族没有完成。

## 证据所支持的结论

骨干显式head_dim、QK逐头RMSNorm在RoPE前；路由sigmoid+bias仅用于TopK选择，混合权重用无偏置分数、选中归一化后乘2.826，另加共享专家。HF偏置为buffer，没有前向更新。默认配置131072/combineTrue与发布配置262144/combineFalse不同；部分旧配置开关并不在这份forward中分支。不能凭配置名宣称已实现某个动态行为。

HF5.6.0明确不支持MTP，忽略第80层加载项；vLLM有独立MTP类，按step modulo layer_count复用一层，propose后步吃前候选和草稿表示。拼接[下一嵌入,前表示]，末端RMSNorm，输出权重来自主lm_head；位置0会原地清零传入embedding。完整目标验证、拒绝采样、调度及KV裁剪尚未整链核查，Spy调用不冒充神经MTP执行。

四分词器基础120000/总120818，与模型矩阵行120832不同；48选定边界编码和28往返通过。正式<think>拆3个普通词元，带opensource后才是120029。Base EOS120020，指令120025；Base生成文件名为generate_config.json，不能视为自动加载generation_config的证据。40模板输入32成功8预期拒绝，成功时文本渲染后编码与直接tokenize一致；另4工具arguments案例、外置覆盖内嵌及显式模板优先的合成夹具。全部离线本地文件，实际runtime Transformers4.57.3/tokenizers0.22.1/Jinja3.1.6，HF5.6.0路径另以源码阅读支持，没有冒称该整包实跑。

三份BF16索引各47138键/第80层593键；preview112分片、Base与formal99。FP8140432键/第80层1759键、101分片；额外scale不是新增网络层。BF16 metadata total_size597572342272是作者索引声明，不是实测磁盘/参数数。三个实际索引按训练脚本专家完成判据重放，提前完成0组；没有将潜在分片边界写成这些检查点已损坏。

正式微调中文默认慢思考说明与实际模板/脚本no_think冲突。LLaMA-Factory小模板硬编码预览拼写；尚未读大补丁，不宣称整套集成必然失败。vLLM输出解析器会把参数转成JSON字符串、流式生成ID，模板输入仍要求映射；外层字符串解析与工具响应关联待核。

## 实际CPU检查与反例

check-core.py抽取12个HF类/函数及3个vLLM方法，保留计算体，去可选kernel和动态RoPE装饰器，仅测default/eager；GradientCheckpointingLayer替成nn.Module，原生缓存换为原创append/clone/crop，三层执行器为本批组装。三组显式Q宽不同于H的小配置通过88检查，含独立逐头注意力和逐token/专家参考、全部参与参数与输入梯度、因果前缀/同批隔离、逐词元/分块/分支/回退、路由偏置只影响选择、MTP调度Spy及权重名/QKV重排。12次autograd调用、41次三层执行器调用；这些计数不是全部子模块forward的总次数。0优化更新，未运行完整HF/vLLM整包、MTP神经块或原检查点。

check-training-boundaries.py只抽取SFTDataset，不导入DeepSpeed或执行训练。19个受控案例记录原始失败：六个正常预览/正式输入在当前runtime因不存在的assistant6124c78e回退标记触发AttributeError。显式诊断适配仅设置assistant_token为120007对应拼写，修正后六例有有效监督；两个截断例非空但零监督；两个用户同形标签例把MISLABEL划入标签；正式非法effort进入回退再TypeError；空消息preview返回占位、formal回退TypeError。日志和错误保留，characterization passed表示这些边界复现符合检查，绝不是训练流程通过或学习效果。结果限定固定函数+实际runtime，不推广到所有软件版本。

## 原创设计变更与保留

Lab148明确监督从消息结构产生、正文同形字符串保持普通字节；编码失败和零主分母拒绝而非占位。QKnorm顺序/路由scale2.826/末端norm、MTP[embedding,h]拼接、共享输出、位置t+1、EOS监督域和辅助梯度写清。两步预测用前草稿表示，主与草稿缓存独立。已有骨干检查不能替代即将实现的原创四层/单MTP验收；Lab148仍只有完整设计，无新数据包/训练/性能结果。

7展示公式严格KaTeX和12本地链接通过。2197旧缓存、65历史Mamba源、Lab145/146/147的72/99/105文件、14本地张量、十一旧候选锁、136最新正式源SHA不变。新八文件候选锁保存。0依赖安装、上游权重/GPU/生成API/新代理/云费用、browser/preview。旧B听核和旧1503–1514审阅授权不扩用。

一次长源码输出截断后按遗漏片段补读；一次同路径delete/add补丁被工具拒绝，未改文件，改用普通update后成功。进度曾把40输入的双接口调用口误成80组，随后立即更正；正式产物一律40组。未执行上游安装/SSH/训练说明。下一按adoption-next.md核剩余必要训练与服务边界，再落实Lab148、正式集成；HY2缺口/Hy4/其余家族多模态/Datawhale/整书验收公开保持，持续私有备份，Goal active。
