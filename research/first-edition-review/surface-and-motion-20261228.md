# 三平面的角点、选角、投票、材质和运动

对照私有作者 `ecbcba706b5d438b473a3f8618d079c306478ffc` 复读 5 篇带读、30 道自查题。上游仅复核以下段落、图表或代码，不增加外部通读记录。保留原始来源与许可，不上传快照。

- [混元三维 1.0](../../docs/zh-cn/papers/hunyuan3d1.md)对照[第 5 页](https://arxiv.org/pdf/2411.02293v5#page=5)和[固定采样函数](https://github.com/Tencent-Hunyuan/Hunyuan3D-1/blob/454284503670312d4e06f6251c9be2f9f6d0fae7/svrm/ldm/modules/rendering_neus/utils/renderer.py#L63-L76)。CPU 上用 Torch 的 grid_sample 读全 1 平面，格心为 1，边中点为 0.5，角为 0.25。改成角点对齐后四个位置均为 1。没有执行上游渲染器。
- [混元三维 2.0](../../docs/zh-cn/papers/hunyuan3d2.md)对照[第 7–8 页与算法 1](https://arxiv.org/pdf/2501.12202v5#page=8)的候选集合和剩余面积。枚举三个方向选两个，组合 AB、AC、BC 各覆盖 5、5、6 格。例子不衡量原数据。
- [混元三维 2.5](../../docs/zh-cn/papers/hunyuan3d25.md)放大核实[图 8](https://arxiv.org/pdf/2506.16504v1#page=9)图例与左上行。商业模型 1 对应的负约 8.27% 由另两项推得。只看分出胜负的比较约 89.73% 胜，平局计半分约 0.8199 分。这些分母不能互换。
- [Seed3D 1.0](../../docs/zh-cn/papers/seed3d-1.md)对照[第 16 页表 3 及说明](https://arxiv.org/pdf/2510.19944v1#page=16)。以 0.0001 为单位逐列相减得到 −82065、−604、310、−310。换用真实多视图的星号行保留条件差异。
- [Seed3D 2.0](../../docs/zh-cn/papers/seed3d-2.md)核[第 8 页候选轴](https://arxiv.org/pdf/2605.13862v1#page=8)。书中增加俯视刚性转动例子。用有理数对照两个候选中心，另查 245 条设定轨迹与一组三点共线的退化输入，未调用视频模型。

[按需复跑](spatial_checks_20261228.py)读取 Git 里的 Seed 空间伴随包，核存档、执行、验新结果。18 组和 498 个已选数值属于包的范围。输出除每次环境记录外与原文件逐字节相同。另从同一提交临时取 Lab154 交互与测试等 403 个文件，执行 star-surface 的 6 项检查，含 1000 个页面选项组合到 400 张 PNG 的路径检查，未将存在性当图片质量。两个目录已释放。另跑 seed-spatial、search-markdown、paper-links 共 15 项通过。

原版渲染程序只认 LF 分隔，遇到旧页 CRLF 会把全文当成页头。本批独立保存兼容两种行尾的版本，核页头原始字节不变并拒绝混用。历史脚本和原有核验记录不改。

[检查程序](plane-sampling-20261228.py)与[复核值](plane-sampling-20261228.json)记录输入和原页散列。原文按 PDF 文件从首页计页。[正文与搜索检查](paper-render-lines-20261228.mjs)传入 `surface-and-motion-20261228`，核对[新增小节](surface-and-motion-20261228-probes.json)在两种渲染中都能定位，原有标题顺序不变，[页面记录](surface-and-motion-20261228-render.json)保存两套散列。小规模算例不证明模型质量，未运行上游模型或公开部署。
