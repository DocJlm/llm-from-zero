# 显存账本与交互检查

日期：2026-09-19。这一检查只覆盖 resources/memory-ledger 和 MemoryEstimator，不代表全站或整本教程验收。

## 实现范围

原创 tensor 字节账本：推理的总权重载荷与完整 K/V 缓存；全参数训练的权重、梯度、优化器、可选主副本；LoRA 冻结基座与新增适配器；ZeRO 0—3 理想每进程分片。明确 B/M 参数单位、GB/GiB、总量/激活量、载荷/量化开销、驻留状态/峰值。

不预测激活、训练耗时、吞吐或任务能力，不给正向“能跑”判定。LoRA 分片、MLA/混合窗口/状态空间缓存、TP/PP/EP/卸载需各自教程和账本，不能沿用本组件公式。

## 算法检查

`node --test tests/memory-estimate.test.mjs`：8 组全部通过。用可手算的字节数验证默认 GQA 为 512 MiB KV、长度与并发比例、权重精度与缓存独立、16/18 字节训练前提、ZeRO 各状态分片、LoRA 仅新增参数的训练状态、GiB 与补充预算、无效输入与不支持组合。没有执行模型训练或显存测量。

`npm run catalog`：1 篇已写页面的稳定 ID/先修校验通过。`npm run build`：VitePress 客户端/服务端和静态页面构建通过。

## 浏览器实查

使用 agent-browser 0.38.1，独立 llm0-qa 会话，预览端口 4173，访问仓库 base 下的具体页面。无浏览器错误、无控制台输出、无公式错误节点。

- 默认推理：13.539 GiB；1B 四卡 ZeRO-3：3.725 GiB；切换普通数据并行：14.901 GiB。
- 输入负参数量：显示可访问的 alert，隐藏无效结果。
- 点击 7B 4 位基座 LoRA：3.409 GiB，与手算一致。
- 桌面截图检查正文/公式/计算器；390×844 窄屏及深色模式检查单列控件、文字与对比度；document scrollWidth 与 innerWidth 同为 390，无整页水平溢出。
- 本地搜索输入“梯度”：命中本页训练与 LoRA 小节；按 Enter 跳到训练小节。
- 截图：memory-desktop.png、memory-calculator-desktop.png、memory-mobile.png、memory-mobile-dark.png。浏览器会话已关闭。

未声称完成：全站首页、上层导航与前后篇、所有搜索查询、书签/阅读设置全流程、屏幕阅读器实测、真实硬件训练。当前只有这一篇原创资源正文，上层栏目与首页仍需后续实际内容填充。全站公开仍被完整首版验收条件约束。

## 来源阅读边界

Hugging Face GPU memory usage 正文完整读过；其 18 字节例子是特定 dtype/主副本约定，不作普遍事实。Cache strategies 正文及示例已完整读过（分两次阅读，第一次止于 343 行，第二次补到结束）；示例没有执行。How caching works 读了介绍、张量形状/缓存与生成循环正文，图像未检查；其公式把 mask 写为乘法，不作为本书掩码公式来源。DeepSpeed ZeRO 阅读了阶段定义与部分配置实例，整篇未读完，不能标完整原文精读。
