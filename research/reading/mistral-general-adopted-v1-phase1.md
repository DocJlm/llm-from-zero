# Mistral通用分支：模型卡、配置与HF机制核查（第一阶段）

2026-10-29；父提交6223ef00；Goal active。原始资料存`.references/mistral-general-adopted-v1/`并排除Git。本批推进18张模型卡、对应公开配置和有限采用实现；通用分支正文与部署后端仍未验收。

## 实际读了什么

56份不同文本4871行全读，其中包含7份源码2111行；18份重复文件做逐块映射，7499目标行中实际另读2559变化行。18份映射包括16张README与2个Jinja模板，不是18篇论文。3个JSON内嵌模板另完整解码阅读；23个token配置只读记录在`protocol-scopes.json`中的字段/条目，未通读巨大token目录。4份processor与旧快照逐字节相同、15份当前文件别名不重复记阅读信用。

18个HF仓库读取metadata中的固定提交、门禁和文件名。4个官方集合只核型号链接、精度说明及空状态。Large2407的公开卡片已读，config请求401后停止；后续选定文件未尝试。Large4集合当前无条目。下载和metadata读取都没有变成正文通读。

12张模型卡原图实际显示并查看；与两批旧图像做原字节/解码像素映射，没有完全相同尺寸与像素的别名，仍保留重复主题的来源关系，不据此增加论文信用。Small4的lcr/livecode/aime三图补足博客当时缺失的证据；当前图有刻度问题及缺失数值，详逐图记录。

6份已下载vLLM文件尚未完成实际阅读，journal逐份标`acquired_unread`。Context7两份响应只作定位，含无关条目，不计阅读。新论文和Datawhale通读信用均为0。

## 采用发现

- **配置修复可改变长上下文行为。** Medium3.5官方修复仅把mscale_all_dim从1改0；CPU函数检查显示相同逆频率、不同旋转幅度。修复作者的质量判断与我们的函数观察分开。[官方修复提交](https://huggingface.co/mistralai/Mistral-Medium-3.5-128B/commit/c4be198050fb5789774a55b92ed697becfbf20ae)。
- **缓存应沿实现查看。** 当前HF Mistral4先存低秩KV和旋转key，再展开计算，不能按展开头数直接算持久缓存。[固定实现](https://github.com/huggingface/transformers/blob/dded62b5e641816d552098b1b8de578d17121740/src/transformers/models/mistral4/modeling_mistral4.py)。
- **激活参数取决于计数约定。** Small4主体、IO表、视觉预填充分开列后，4/128显然不是整网激活比例；本账不擅自解释官方6/6.5/7/8B差异。[固定配置](https://huggingface.co/mistralai/Mistral-Small-4-119B-2603/blob/a11f36bebf709121056b1dbcc943d1c6afbe494d/config.json)。
- **同一个接口参数不保证同一个协议。** Small4/Medium模板编码none/high；Large3忽略high。旧HF模板与原生工具协议有不同限制，模板渲染不能冒充服务调用。
- **已有表格也会反驳宣传概括。** Small3.2的2.11%→1.29%并非减半，且有视觉/知识分数下降；Small2501 Base同名TriviaQA两行冲突。模型卡和博客分别保存，不静默修订上游。
- **图表单位和范围要保留。** Small4长度图使用k chars，AIME推理长度27.9K不支持“总是更短”；Medium评测含自报、不同模拟器和截断条件，Large3 Elo误差范围不能删。[Small4固定卡片](https://huggingface.co/mistralai/Mistral-Small-4-119B-2603/blob/a11f36bebf709121056b1dbcc943d1c6afbe494d/README.md)。
- **许可分支不同。** MRL、Apache2.0及Medium3.5 Modified MIT不能混称无条件开放；营收条款以实际固定LICENSE为准。[Medium固定许可](https://huggingface.co/mistralai/Mistral-Medium-3.5-128B/blob/22b2b868a15677cfa6061277ed2f653d1349a9ab/LICENSE)。

## 真正运行的检查

`cpu-attempt2.status.json` exit0，10组通过：14配置的meta单块参数账、分组softmax路由反例、共享分支、压缩缓存整段/增量一致性、RoPE布局、YaRN修复、现代推理档位及旧模板边界等。9次小神经模块根前向，11次成功模板渲染和9次预期拒绝；MLA最大误差1.1920928955078125e-7。完整模型/权重加载、tokenizer编码、后端服务、训练和GPU调用均为0。

源码通过AST提取并去掉框架装饰器，显式使用eager dispatch、简易缓存、配置namespace和Jinja JSON过滤器；这些替换逐项记录，不扩大为完整框架验收。原生配置参数账的14行含精度和Base/Instruct变体，不是14个独立架构。EAGLE融合与IO暂不计。

首次CPU检查因meta projector配置fixture缺vision_feature_layer失败，补上与采用配置一致的-1后通过。原图采集首次因bs4未安装在import阶段失败，改用标准库解析后完成；没有安装依赖。三份解码上游模板随后移入`.references`，运行证据的原路径经SHA映射到现路径；只改两个脚本路径根，不改变计算，未重复跑小网络。所有这些边界均留在attempt和relocation记录。

修订单完整A/B/C/D设计已经写好：CPU规则包、从零小网络、单卡路由/长度消融、双卡专家并行。已运行的是设计微型核查：256世界/1024案例，独立集合答案与回放答案一致；三个错误规则分别错640/512/640案例，三个非法输入拒绝。计划1024世界/32768案例尚未完整生成，训练入口也未创建。参数和长度上界已算清，不填写未发生的GPU成本、曲线或成绩。

## 保全与续作

旧445个Mistral来源、本批163个物理快照均校验，总计608；旧423篇MD、67198条Lab索引和现有正式内容锁保持不变。正式正文416篇、导航7篇，本批新增正式页0；未重跑未改动的网站。旧hydration原因与大chunk性能门继续开放。

机器记录：[逐项journal](mistral-general-adopted-v1-phase1.jsonl)、[来源manifest](../manifests/mistral-general-adopted-v1-phase1.json)、[阅读计数](../mistral-general-adopted-v1/reading-counts-phase1.json)、[CPU检查](../mistral-general-adopted-v1/cpu-checks-v1.json)、[参数账](../mistral-general-adopted-v1/parameter-accounting.json)、[设计](../mistral-general-adopted-v1/teaching-design.md)、[设计微核查](../mistral-general-adopted-v1/design-checks-v1.json)、[图像观察](../mistral-general-adopted-v1/figure-observations.json)、[完整解释与缺口](../mistral-general-adopted-v1/interpretation.md)。

下一步先核vLLM与原生多模态边界，再落地修订单CPU包、正式家族/带读/实验页，继续Magistral与全书剩余范围。私有push只作备份，本阶段不能把整条通用模型路线、整书或Goal标完成。
