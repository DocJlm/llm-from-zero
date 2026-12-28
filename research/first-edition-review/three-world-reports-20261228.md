# 误差权重、历史可见性与点云表格核算

对照私有作者 `897dcd8fc1845b17bca2c1112c5b04f73040ec79` 复读 3 篇带读、18 道自查题。上游仅复核以下段落、图表或代码，不增加外部通读记录。保留原始来源与许可，不上传快照。

- [WorldMirror](../../docs/zh-cn/papers/worldmirror.md)核 [v1 第 15 页式 7](https://arxiv.org/pdf/2510.10726v1#page=15)及 [v2 第 16 页的内参比较](https://arxiv.org/pdf/2510.10726v2#page=16)。把误差固定，只对简化标量权重求导。检查 1200 组权重与正误差、零误差的无约束极限。修订版 0.6 倍内参下的 DTU 准确性误差 2.691 与无先验 0.982 仍是同列不同条件。
- [WorldPlay](../../docs/zh-cn/papers/worldplay.md)核 [v1 第 5、12 页](https://arxiv.org/pdf/2512.14614v1#page=5)与 [v2 第 8 页表 4](https://arxiv.org/pdf/2512.14614v2#page=8)。自选 4 个检索结果，16 次引用、8 个不同编号，去掉本次目标后剩 5 个外部块。对四次各可选 7 个更早块的 2401 种情况另验。这个计数不复现私有检索器。
- [HY-World 2.0](../../docs/zh-cn/papers/hunyuan-world2.md)放大看[第 27 页表 5](https://arxiv.org/pdf/2604.14268v1#page=27)原表和标题定义，提取 12 组 P、R、F1、AUC。若前三列同一阈值、样本与非负权重，给 P、R 各加 0.005，F1 减 0.005，Tanks-and-Temples 的 SEVA 与 DMD 仍分别超出算术平均界 2.255 与 0.740。其余 10 组未越过此界。未核得产生差异的原因。

[按需复跑](spatial_checks_20261228.py)从同一提交临时取出 Lab155 交互、素材和测试等 157 个文件。doorway-world 的 6 项通过，含首视角相同、侧面不同的字节对照，9 项资产记录的判定与文件位置。没有用它推断上游模型表现。临时目录已释放。paper-links 与 search-markdown 共 8 项通过。

[检查程序](world-accounting-20261228.py)与[复核值](world-accounting-20261228.json)记录输入和原页散列。原文按 PDF 文件从首页计页。[正文与搜索检查](paper-render-lines-20261228.mjs)传入 `three-world-reports-20261228`，核对[新增小节](three-world-reports-20261228-probes.json)在两种渲染中都能定位，原有标题顺序不变，[页面记录](three-world-reports-20261228-render.json)保存两套散列。小规模算例不证明模型质量，未运行上游模型或公开部署。
