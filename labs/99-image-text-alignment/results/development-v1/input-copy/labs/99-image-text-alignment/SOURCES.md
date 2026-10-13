# 采用来源与原创范围

- CLIP正式主文与补充：[PMLR139](https://proceedings.mlr.press/v139/radford21a.html)，实际主文16页、补充25页全文/页图已读；见`research/reading/multimodal-clip-main-v1.md`及supplement记录。
- CLIP推理代码固定[`8cad3a73`](https://github.com/openai/CLIP/tree/8cad3a736a833bc4c9b4dd34ef12b52ec0e68856)，另读Prompt Engineering notebook全22cell。它不是公开完整训练循环。源码归一化/倍率/投影位置与README示例存在细节差异，见code阅读记录。
- SigLIP作者[arXiv2303.15343v4](https://arxiv.org/abs/2303.15343v4)，17页全文含附录。CVF403未取得，不能声称两版字节等同。算法1和显示公式的偏置符号差异在研究记录保留。
- SigLIP首个公开trainer固定[`3b8e5ab6`](https://github.com/google-research/big_vision/blob/3b8e5ab6ad4f96e32b32826f9e1b8fd277914f9c/big_vision/trainers/proj/image_text/siglip.py)，晚于论文。采用其与算法1一致的logit加偏置及全pair/N。该入口仍写chunked实现TODO，不能宣称本Lab复现了上游已运行的环形多卡实现。

所有小向量、ID、矩阵、目标扩展、异常输入和CPU数值程序由本书原创，不从原文复制训练样本。一般化多正对、忽略pair、矩形批次是明确的教学扩展，不冒称原CLIP/SigLIP默认训练。参考与处理器分别实现，作者有限差分/闭式核对不等于另一位审阅者。

上游快照仅保存在忽略目录`.references/`；来源版本/字节SHA在`research/manifests/`，阅读在`research/reading/`。CLIP许可MIT、big_vision许可Apache2.0已读；本Lab不复制其实质实现。未来真实模型协议另定checkpoint、处理器与依赖的精确版本和验证范围。
