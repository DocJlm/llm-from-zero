# Mistral7B与Mixtral早期实现：实际阅读与限定CPU检查

2026-10-27，父提交1c20bac5。本批接续上一批两报告22页阅读，不新增论文或Datawhale通读信用。正式正文仍409篇加7导航，新增训练/读者入口尚未实现。

## 版本选择与源码身份

GitHub原mistral-src入口现对应mistralai/mistral-inference。查询发布日期附近的提交历史后，选择：

- [85448190](https://github.com/mistralai/mistral-inference/tree/85448190c8cecaa746e6153020fc7f80bc65b160)：2023-09-27发布日的small bug fix，父提交为当日initial commit。不是2026主分支。
- [eb3d6c27](https://github.com/mistralai/mistral-inference/tree/eb3d6c271eedd52a30e9d2125c959b97a36d9f72)：2023-12-12首次合并MoE/PP及可选滑窗支持，晚于12-11发布博客一天，早于2024-01-08报告。没有称其为训练实现，也未采用后一天新增Megablocks的版本。

两树共选22个文件映射；LICENSE、cache.py、tokenizer.py、one_file_ref.py四份内容相同，按Git blob与SHA256复用。18份独立仓库文本、2800行实际完整阅读；映射覆盖3615行，不给重复815行第二次阅读信用。再完整读两HF基座仓库的README/config/generation_config共6文件230行，合计24份独立文本3030行。8幅原始assets实际查看。逐项记录38条见同名jsonl，其中两个HF API元数据只检查sha与文件清单，不算全文。

HF固定revision分别为7B的`27d67f1b5f57dc0953326b2601d68371d40ea8da`和Mixtral的`fc7ac94680e38d7348cfa806e51218e6273104b0`。这是当前v0.1仓库文本的固定身份，不是2023原发布卡片或真实张量验证。未下载权重、SentencePiece模型、完整模型包或部署镜像。

## 机制核读后采用什么

| 路径/问题 | 已核事实 | 教学处理 |
| --- | --- | --- |
| GQA/RoPE | KV头连续repeat；绝对位置先旋转K，再写入取模槽位 | cache索引取模不意味着RoPE位置取模；原图与独立实坐标运算配合 |
| cache.py | prefilling先拼旧KV，再写当前末W；长度与最大batch容量分开，reset只清逻辑长度 | 以真实有效长度防止旧数据混入；新实验需覆盖短样本先结束 |
| 7B单文件mask | `triu(diagonal=-W)`含当前W+1位置，循环cache为W | 明确历史路径差异；原创定义选“W包含自身”，不悄悄照抄错误边界 |
| 两实现prefill | 模块化缓存可拼旧KV，单文件多token路径只取当前块 | 不把单文件示例当通用chunked-prefill实现 |
| Mixtral窗口/位置 | None表示无滑窗；生成仍分配cache，宽度为最长prompt加新token数。theta无显式值时按窗口条件取1e4/1e6 | 不把无滑窗误解为无KV，不把config32768当训练时实际长度 |
| 无cache入口 | Mixtral attention将bias=None传给后端，多个样本flatten但位置各自从0起 | 该入口不能直接当因果/隔离样本的参考；正常generate另走cache路径 |
| MoE | 先Top2、float32 softmax、再转输入dtype，逐专家输出加权相加 | 空专家分支、输出门和不同输入布局分别核；不添未公开训练配方 |
| PP | 按层连续切分，首rank嵌入、末rank归一/输出，简单send/recv与broadcast，无microbatching | PP不是EP，层数不整除时须保存真实层键；本批没有通信运行 |
| 原测试与预算 | 同提交Mixtral测试缺generate新增必填temperature；两generate的max_tokens含义不同 | 原测试文件存在不代表通过；新接口统一max_new_tokens并显式记录总长度 |

HF配置中Mixtral的aux系数0.02只作为配置字段，不补成原始训练损失证据。当前Mixtral卡片中“不能HF实例化”与后文HF加载示例并存，精度/兼容命令不直接照抄；原依赖也未完整固定版本。未把安装教程、云托管或衍生应用展开为本书必读课程。

## 实际运行，和没有运行的部分

`cpu-checks-v1.json`的18组检查通过。读取10个源文件的36个AST定义，函数/方法体保持原样；新增future annotations只避免运行时类型依赖，Serializable仅用空基类承载dataclass构造，未调用反序列化。

真实CPU小块前向为：模块化MoeLayer5次、单文件MoeLayer1次、FeedForward1次、RMSNorm1次，共8个被显式计数的根入口。包括空token/空专家、二维与三维布局，以及独立矩阵/标量公式对照；MoE最大绝对差约2.24e-8。没有反向或优化器更新，也没有已训练模型。

另外三次历史Transformer.forward调用使用捕获层，只检查其mask；一次Attention调用使用返回零的后端记录器，只检查传入bias/形状；两次成功生成和两次预期拒绝调用使用整数Tokenizer与固定logits替身，检查分块、预算、概率记录和停止约定。缺temperature的调用在签名检查处失败，没有进入生成计算。JSON里的root_call_counts仅统计脚本显式加标签的入口，不是所有嵌套/helper调用总数。

原cache索引、写入、unrotate在真实CPU张量上核9个阶段。xformers mask工厂只替换为参数记录器，没有物化其掩码，更没有执行xformers内核；由于历史requirements未固定版本，本批不声称还原当时依赖。不能把这些替身结果称作原库完整集成验证。

原Mixtral构造器还在meta设备上清点逻辑参数：总量46,702,792,704，按共享表全计的激活约定12,879,925,248。它核实的是所选源码结构，未分配对应权重存储、未下载检查点、未做真实访存或速度测量。1/2/3个PP分片的层键与逻辑参数覆盖也仅在meta上检查，没有GPU或进程通信。

## 已完成的实验方案

`teaching-design.md`给出“抽屉标签”完整A/B1/B2/C/D方案：按世界分组的反事实数据、固定22符号、近/中/远三类证据、global/SWA/hybrid与MoE容量对照、独立评分、失败分母、保存恢复、CPU至8GPU的DDP/EP设计。alpha0/.01是原创对照，与HF字段/原模型训练分开。

设计算术检查了384个构造对、2112世界/4224样本的计划数、参数/KV账，以及DDP平均和EP求和的全局分母。并未创建完整数据集或执行新增训练。后续先把自足CPU伴随包与正式三页做出来，训练设计如实保留未执行状态；不把18组研究诊断变成小模型已学会或47B模型成绩复现。

旧Mistral原文/数值与Seed空间/字体成果保全另由封存脚本核验。依然有全书内容、Datawhale、其它家族、hydration与性能、公开站点等验收门；本批不标家族或Goal完成。
