# 参数计数实验验收记录

日期：2026-09-19。范围仅为新实验与共享公式渲染改动，不是全站验收。

## 内容及证据

- 新增 `docs/zh-cn/labs/count-model-parameters.md`，从矩阵格子数开始推导输入输出词嵌入、QKV、输出投影、MLP、LayerNorm与总参数公式，说明适用架构。
- 新增 `labs/02-model-budget/count_model.py`，Python 3.10+标准库，只作整数运算、不分配模型权重、不联网。输出配置、逐项参数与限定条件下的权重字节；不输出能否训练或显卡适配保证。
- 默认结构来自Pythia-70M固定HF提交 `a39f36b100fe8a5377810d56c3f4789b9c53ac42`；对照Transformers v4.24.0 GPTNeoX模块。公式为独立推导，非完整上游实现复刻。
- 模型卡70426624总参数/18915328非词嵌入参数，与脚本逐项计算相同。历史safetensors头部的掩码与旋转频率缓冲区来自真实HTTP Range元数据核对，未下载/加载完整权重。详情与哈希见Pythia研究记录。

## 实际检查

1. 4组Python检查通过：小结构显式矩阵形状计数、模型卡及缓冲区对账、共享权重只减一份矩阵、非法维度与CLI行为。
2. 默认CLI与宽度1024/前馈4096的JSON实际运行，分别得到70426624与178601984参数。Windows管道中文输出最初编码不一致，已在CLI中显式设置UTF-8并重新运行确认。
3. 增加2组真实Markdown/KaTeX集成检查，与既有检查合计16组JS全部通过。发现插件会捕获KaTeX ParseError而返回错误框，因此添加输出检查器使错误公式中止构建；不是仅依赖throwOnError选项。保留MathML，行内公式不增加焦点。
4. Catalog当时为4份已制作页面，id/先修校验及VitePress最终构建通过。后续代理新增页另验收。
5. 使用本地预览4032与独立agent-browser会话：1280px桌面、390px窄屏、深色模式、练习折叠展开，页面宽度分别等于视口；54个KaTeX公式、0错误节点；浏览器错误及console为空。
6. 长公式超出正文容器时可横向滚动。增加焦点与焦点框后，实际按两次ArrowRight，scrollLeft达到80；文档宽度仍390，公式没有撑宽整页。
7. 预览服务与独立浏览器会话已关闭。

截图：`count-parameters-desktop.png`、`count-parameters-formula.png`、`count-parameters-mobile.png`、`count-parameters-mobile-formula.png`、`count-parameters-mobile-dark.png`。

## 未计入本次验收

没有运行Pythia模型或任何大规模训练；没有把存储元素总数当可学习参数。新实验不验证模型能力、速度、整机内存峰值。全站首页/完整导航/书签/搜索覆盖和公开部署仍需待完整首版制作后统一验收。
