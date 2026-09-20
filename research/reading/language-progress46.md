# 第46批：base PDF 531—550

累计文字1—550/600、视觉4—550，仍partial；5段记录追加。完整静态复读C19/02_clip.py；未执行模型加载/数据下载。1557路径不变。531 OCR演示图高分辨率仍未逐字核对微小手写公式，547截图omitted不计读；550图内两段伪代码高分辨率全文读完。

关键课程发现：CLIP示例仅三批前向无更新，类名重复形成假负；ViT patch成本需固定图像和维度；CLIP图横轴为推理GFLOPs而非训练预算。QFormer正文每层crossattention与图every other block冲突。LLaVA联合GPT4成绩需保留条件，tanh门不保证始终为正或单调增大。

剩余551—600；Flamingo多图mask从551继续。
