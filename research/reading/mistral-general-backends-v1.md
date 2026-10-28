# Mistral通用分支：原生图像、RoPE与EAGLE采用路径

2026-10-29，父提交041516f5，Goal active。本批沿用上批已下载的六份vLLM快照，不覆盖它们原先的“未读”历史状态，而以新journal记录本次实际阅读。

## 阅读与版本

16份源码3794行全读、9份源码3625行局部读，逐文件范围见[journal](mistral-general-backends-v1.jsonl)。其中5份全读、1份局部读来自上批六份未读快照；其余19份代码新获取。mistral-common许可证与已读Apache2.0正文映射，201目标行中只另读Copyright 2024 Mistral AI一行。原生tekken文件只核config/image和三个特殊token记录，130072个普通词条没有通读信用；三个release/tag元数据仅用于固定版本。新论文/Datawhale通读、图片观看、音频试听均为0。

固定vLLM v0.32.0 `5df63a7203cdb9328d824a27b682e77c7b9928be`，新核mistral-common v1.13.0 `df71fdd07de23091c9fd1c57f91d6d8ae54479be`。后者从release→annotated tag→commit逐层确认。Context7没有检索到mistral-common源码库，未采用其返回的平台API/cookbook替代，改查官方仓库。`layers/mla`目录查询失败后由父目录确认实际为`mla.py`文件，不是访问门禁。

## 对正式内容有用的结果

**Medium图像分隔符已沿代码确认。** 固定tekken特殊标记明确为10/12/13；原生image encoder与vLLM processor从tokenizer获取它们，不读取params中的两个-1。55×29的原创内存图得到四个图像占位加行/末尾标记。完整解释与官方链接见[采用解释](../mistral-general-backends-v1/interpretation.md)。图像像素变换在测试中显式替换，未做完整视觉推理或完整tokenizer调用。

**RoPE不是只有一个factor。** Medium修复后的HF/native频率、幅度与score系数在所核路径一致；Small4同频率/幅度下，HF额外score系数与native的比为2.2058280296038424。这个限制保留为固定配置/实现的观察，没有权重转换/预训练输出证据，不宣称模型必然输出不同，也不擅自改上游参数。GPTJ与HF interleave输出布局经同一Q/K置换对齐，原数组直接比对会误判。

**EAGLE的名字不是新增参数量。** 原生配置→EAGLEConfig→registry已连通；两种Mistral draft都含2H→H融合，IO按loader条件共享，Small4 dense draft须同步偏移dense阈值。除共享IO的几何估计约0.392B/3.070B/11.653B，分别对应Small4/Medium3.5/Large3，未加载权重核shape，不当显存测量。草拟3token不等于接受3token；运行长度上限与位置缓存大小另算。

**应用ID不可因序列化省略而删除。** native V13/V15要求tool_call_id存在，却不编码ID本身；应用层仍要可靠对应工具结果。方法测试使用明确的UTF-8字节fixture，不是实际Mistral分词结果。

## 实际检查

8组CPU机制检查和4组配置/协议检查通过。成功CPU版本实际执行1次小patch merger根前向；首轮也执行过1次，随后因日志函数的name参数重名而失败，因此本批累计2次小模块根前向。失败与修正均保留，未覆盖成一次成功。协议检查另有3个预期错误拒绝；没有因新增协议检查而重跑已通过的旧模型块。

AST提取保留实际采用方法，显式替换配置工厂、get_rope构造器/大缓存基类、图像像素变换、PP组与少量对象；观察边界写在JSON。没有完整框架安装/服务启动、custom kernel、完整tokenizer、预训练权重、训练、GPU、云费用或新代理。

旧608来源与新24物理快照（包括原生tokenizer asset）全部校验，总计632。上一阶段88非维护锁、正式页面/产物锁均保全；423篇MD和67198条Lab索引不变，仍为416正文+7导航。本批没有改站点，不重跑旧build；旧hydration与大chunk性能门未关闭。

证据：[manifest](../manifests/mistral-general-backends-v1.json)、[CPU检查](../mistral-general-backends-v1/cpu-checks-v1.json)、[协议检查](../mistral-general-backends-v1/protocol-checks-v1.json)、[保全](../mistral-general-backends-v1/preservation-check.json)、[阅读计数](../mistral-general-backends-v1/reading-counts.json)、[环境](../mistral-general-backends-v1/environment.json)、[下一步](../mistral-general-backends-v1/adoption-next.md)。

与拟写正文直接相关的采用路径已形成有边界的证据，可进入修订单CPU包与正式内容制作。整模型/后端质量和速度等价性并未验收，不把本批“路径已核”扩大成全vLLM、整个模型家族或整书完成。
