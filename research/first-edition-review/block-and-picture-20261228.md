# 空块重抽、共同旋转和跨层可见性

对照私有作者 `6dd4555addba0aca41784b24ce72b944dbd96860` 复读 3 篇带读、18 道自查题。上游仅复核以下段落、图表或代码，不增加外部通读记录。保留原始来源与许可，不上传快照。

- [Stable-DiffCoder](../../docs/zh-cn/papers/stable-diffcoder.md)核[报告第 9 页](https://arxiv.org/pdf/2601.15892v2#page=9)的独立掩码和单位置兜底。改正“重抽改变非空布局的相对权重”。固定概率时，整块重抽将各非空布局同除以一次抽中非空的概率。1000 与 1100 的比仍为 3，补一格才变成 21/4。另对 12 个块长和概率组合中的 1092 个非空布局核递推。用 [Git 取包程序](lab_archive_20261228.py)在临时目录执行原包三条命令。45 个概率条件、4140 个布局、27 个缓存条件，四个输出与参考记录逐字节相同，目录已释放。
- [HunyuanDiT](../../docs/zh-cn/papers/hunyuan-dit.md)复看[第 7–8 页](https://arxiv.org/pdf/2405.08748v1#page=8)和[方法段](https://arxiv.org/html/2405.08748v1)，放大核对图 7 和式 2。以每格 45 度的教学频率核对共同旋转前后的 3402 次点积。另查视觉查询单独改变时从 0 到 −1 的例子。保留原文的一基坐标和实现中取整的区分。
- [HunyuanImage 3.0](../../docs/zh-cn/papers/hunyuan-image30.md)放大核对[第 7 页图 4](https://arxiv.org/pdf/2509.23951v3#page=7)及[多张生成图的限制](https://arxiv.org/html/2509.23951v3)。从原有教学表解析五行，分别开放两条中间路径，第二层输出依次为 0、1/16、1/12 和 7/48。这里的等权平均只检查路径。

[来源页核验](selected_pages_20261228.py)按本地材料清单锁定三份 PDF。stable-block-lab、image-generation、paper-links、search-markdown 共 16 项通过。

[检查程序](mask-steps-20261228.py)与[复核值](mask-steps-20261228.json)记录输入和原页散列。原文按 PDF 文件从首页计页。[正文与搜索检查](paper-render-20261228.mjs)传入 `block-and-picture-20261228`，核对[新增小节](block-and-picture-20261228-probes.json)在两种渲染中都能定位，原有标题顺序不变，[页面记录](block-and-picture-20261228-render.json)保存两套散列。小规模算例不证明模型质量，未运行上游模型或公开部署。
