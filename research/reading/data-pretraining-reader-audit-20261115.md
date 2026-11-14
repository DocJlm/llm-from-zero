# 第八编三个操作约定的来源核对

FineWeb 固定版数据卡在数据处理列表的第五项写明，按各次 crawl 分别处理，用 5-gram 和 14×8 个哈希函数做 MinHash 去重。Lab34 对精确去重后的 15 个代表逐对计算 105 个码点三元组集合的交并。比如学习率记录的相似度可精确写成 43/48。教材能借官方流程解释为什么先找候选，还需保留两者的处理单位、计算方法与规模。本次重读数据处理列表及邻近的注释字段说明。[固定版 FineWeb 数据卡](https://huggingface.co/datasets/HuggingFaceFW/fineweb/blob/9bb295ddab0e05d785b879661af7260fed5140fc/README.md)

第 804 节的布尔矩阵为每个查询行列出能读取的位置。PyTorch 2.8 SDPA 的参数说明中，布尔掩码的 True 表示该元素参与注意力；示意实现将不允许的位置加上负无穷，再沿键轴归一化。书中单独处理填充查询的对角线以免空行，损失端仍忽略这些标签。此次复算打包与逐文档结果，直接比较了有效位置的 logits 和梯度。[SDPA 2.8 参数与示意实现](https://docs.pytorch.org/docs/2.8/generated/torch.nn.functional.scaled_dot_product_attention.html)

第 805 节的裁剪实验把所有参与参数的梯度视成一个向量。PyTorch 2.8 接口返回裁剪前的总范数，并原地缩放梯度；项目保存的实现先算 `max_norm/(total_norm+1e-6)`，再把系数上界设为 1。学习率和 AdamW 状态在后续更新使用，核对梯度是否达标以及参数实际移动量要分别记录。本次只复查了对应 API 和固定源码中的总范数与缩放路径。[clip_grad_norm_ 2.8](https://docs.pytorch.org/docs/2.8/generated/torch.nn.utils.clip_grad_norm_.html)
