# 座位图与实现来源

A、B 都是本实验按逐格合同生成的原创 PNG，图块只有两种 RGB 颜色。[颜色、尺寸与散列](inputs/identity.json)可与[人工格表](CONTRACT.md)互核。

16 像素图块和三个特殊 ID 取自固定 Pixtral 配置，行末规则取自 mistral-common。此处的座位读数器、掩码均值、窗口实验和双轮历史题是原创教学代码。它们不预测真实模型回答。MM-MT-Bench 的参考历史设计启发了第二轮对照。[原始参数](https://huggingface.co/mistralai/Pixtral-12B-2409/blob/a5ca2b7a9421a35ea24411c46e970758b8d3c6a7/params.json) · [原始预处理](https://github.com/mistralai/mistral-common/blob/14c02b2fbea5db64a58dce9aa5cd36dc955e144e/src/mistral_common/tokens/tokenizers/image.py) · [原报告](https://arxiv.org/abs/2410.07073v2)

参考结果只含用 Pillow 解码原创图像后得到的 CPU 计数。模型原权重没有进入实验文件。今后接真实模型时独立记录其权重许可、版本与生成日志。
