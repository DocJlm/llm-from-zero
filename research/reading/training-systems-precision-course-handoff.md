# 1205《把数存得更短，更新为什么还能积起来》作者交接

状态：完整原创候选已完成并通过作者静态检查，尚未接入正式目录或完成网站验收。2026-09-20。仅修改本候选、check、handoff三条授权路径；未改旧论文/AMP冻结包、Lab32、docs、catalog或Git。

## 稳定作者稿

- 路径：`research/reading/training-systems-precision-course-candidate.md`
- `id: course-training-precision`，`order: 1205`，第十二编。
- 全文37,710 bytes；去frontmatter后正文约35.2 KB，含6题详解、2个局部Python块。资料状态用HTML维护注释，不写用户设备信息。
- 最终SHA-256：**`71e82ea65bf25e730007609cfd3e38111f2c556b5b3410ec0ca3fa0ec2faa850`**。
- 检查记录：`research/reading/training-systems-precision-course-check.md`，6,998 bytes，SHA **`aaaa228db1a1b01026a44bee2dda84ee8e92e033ab13b05373dc22c74408e9f6`**。

最后一次改动只更新“静态检查通过”的维护状态；检查时的旧身份与对应关系已在check保留。没有为了这条文字运行数值、代码块或再做一套冻结脚本。本handoff不自含自身SHA。

## 内容与教学范围

先由非零更新仍停在1进入FP32/FP16/BF16字段、局部间距与范围；再手推FP16邻点、主权重八次更新、舍入次序和乘加精度位置。现代PyTorch2.8部分分别讲参数存储、autocast算子、叶梯度、scaler、累积分母、反缩放/clip、普通optimizer跳步、scheduler时钟与完整边界恢复。

六题覆盖字段比较、主权重、两种scale混合错误、clip顺序、尝试/应用计数与恢复、16P资源账。状态题明确：给定四次尝试后scale及增长计数可碰巧与起点相同，不代表其它训练状态能重置。

CPU层复用Lab32现有FP32学习/保存合同；CUDA层给明确环境和形状的局部代码与待实施对照设计，不新增Lab、不运行任何训练。片段显式限定普通非fused optimizer、FP32稠密参数与梯度、同一N。先unscale记录，再只对有限梯度做clip；有限元素但norm非有限则明确报错，不能记作已完成窗口。

TF32仅解释固定2.8的FP32运算内部路径，不当两字节存储；FP8仅用DeepSeek-V3公开§3.3作简短入口，不展开新低比特工具教程或性能数字。历史论文的显式主/工作两份权重不冒充autocast默认内存布局。

## 来源与实际阅读

继承本代理已全文读的Mixed Precision Training v3以及已完成的PyTorch2.8 AMP包；各自阅读范围、SHA仍在原freeze中，不改旧身份、不把笔记重看记成第二遍全文。

本次额外核格式所需Google2019 BF16语义/NVIDIA2016浮点字段小节，明确只采用其字段而不采用旧TPU/GPU速度。网页由web工具读取，未新增缓存，访问日期2026-09-20；完整范围见check。

从已有缓存补读固定2.8 `cuda.rst` 62–91、148–155、192–204（TF32/低精度中间归约）；全文文件SHA `0906af7b74a11567fafb00f0a00d10c6f5e435f5df27539ed151190e8eac75f2`。没有读其benchmark输出或运行开关。

DeepSeek-V3 v2本次采用page-014/015完整TXT中的§3.3文字：

- page-014.txt：3,300 bytes，SHA `6ba6f69a6566b2511a1dcb6fd0471399946a431fdcac6041c2b6d4fa13b0b525`。
- page-015.txt：3,436 bytes，SHA `5e3b0b2426cc9814b9ce617d96fd59ee8cd033612dcd9b52702132e6d4be77c6`。

没有声称本次重读53页或重新查看图6；误定位先读过的page-009/010如实列check，未纳入本章技术结论。

## 实际检查与未测范围

- 17显示＋85行内＝102公式，严格KaTeX与真实Markdown渲染节点数一致，无错误节点。
- 6题/6个完整details；2个Python块仅AST语法检查，不执行。
- 4条已有正文路由实际存在；704/1202先修frontmatter匹配；1204使用root批准的未来 `/zh-cn/course/12-training-systems/training-profiling`，检查时该正式文件尚不存在，不能记为已上线。
- 纸笔逐项复核格式、邻点、固定更新、累积、clip、scaler状态及字节条件；没有执行任何数值程序。

**0 Torch导入、0模型、0 CUDA、0新训练、0 profiler/benchmark、0代码块执行。** 只有文本读取、Markdown/语法/身份检查。没有全站构建或浏览器/手机验收，正式接入由root负责。

root可直接用最终身份接入和私有push；同批接好1204再核先修。若为移动端分行公式或统一答案按钮，保持数学与代码语义，保留此作者身份即可。
