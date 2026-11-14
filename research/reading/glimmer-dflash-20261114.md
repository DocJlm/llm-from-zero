# Glimmer 的草稿助手怎样接历史位置

固定助手仓库 c676cce9 的配置、卡片、许可证和使用说明。模型卡实读顶部助手说明与本地部署段，明确标出 16 个位置的块。基座说明、速度图和其他评测属于各自的版本与实验条件。配置全文核过，助手有五个滑窗层，32 个查询头、8 个 KV 头、每头 128 维；现有基座文本配置的 KV 头数为 2。主模型的 52 层、助手的 5 层和提供线索的 5 个主模型层号分别有对应字段。[固定采集清单](../manifests/meta-muse-glimmer-assistant-20261114.json) · [模型卡](https://huggingface.co/meta-models/Muse-Glimmer-30B-assistant/blob/c676cce91658f9568aaf264a416211e2782735b7/README.md)

使用匿名 HTTP Range 读公开 safetensors 的前 6304 字节。前 8 字节给出其后头部 6296 字节，响应范围同时报告完整文件大小 5111976608。58 个 BF16 张量的名字、形状与偏移全部对账，连续载荷应为 5111970304 字节。encoder.fc 的行列为 6656×33280。这里核到序列化形状和长度，未请求任何权重载荷。[形状核对和算子结果](../meta-muse-v1/assistant-results.json)

固定 Transformers 6a9193de 的助手实现，核读分组 KV、eager attention、RoPE、attention forward、context projection 和模型 forward 相关段落。主模型层状态沿特征轴拼接后做投影与归一化；助手把历史位置与当前块沿序列轴合并构成 K/V，Q 只来自当前块，RoPE 为 Q 截取位置表的尾段。源码还包含滑窗掩码与缓存操作，本次 CPU 实验覆盖短块的全可见运算。源码级执行的函数为 rotate_half、apply_rotary_pos_emb、repeat_kv、eager_attention_forward。未运行模型生成或测设备速度。[固定实现](https://github.com/huggingface/transformers/blob/6a9193deabe4ffcf495726897e3f2e651b8bbead/src/transformers/models/muse_glimmer_assistant/modeling_muse_glimmer_assistant.py)

在 CPU 上为 4 种历史长度和 3 种块长生成固定随机微型张量。用 Python 标量正弦、余弦和逐头点积独立计算每个输出。13272 个注意力概率、2688 个输出元素全部对上，最大输出绝对差约 3.34×10⁻⁷。两种算法共用输入，独立实现位置选择、头分组与加权求和。复跑命令为 `python -B research/meta-muse-v1/check-assistant.py`，输入位置和校验值见固定清单。[复核程序](../meta-muse-v1/check-assistant.py) · [第十三编推测解码](../../docs/zh-cn/course/13-inference-deployment/speculative-decoding.md)
