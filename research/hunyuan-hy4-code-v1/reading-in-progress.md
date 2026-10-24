# Hy4采用实现实际阅读进度

2026-10-24，父eb1be859，Goal active；上一批为progress，已私有push且干净。当前D为hunyuan-hy4-code-v1，原快照不改，0新代理。

已取得固定Transformers50e35cc0的configuration/modeling/modular/init、文档、专用tests、LICENSE，及两固定HF tokenizer.json/权重索引；未下载权重。另取得cache_utils/loss_utils/convert_slow_tokenizer，下载不等于已读。

已全文读configuration_hy_v4.py、modeling_hy_v4.py（1:235、236:482、483:779、780:end）、modular_hy_v4.py（1:260、261:514、515:end）、__init__.py、hy_v4.md和test_modeling_hy_v4.py，输出均未截断。LICENSE尚未逐段读；目录发现不重复计。尚未执行这些模型、分词器或测试。

配置post_init强制numKVheads=numQheads，head_dim指向RoPE维、qk_dim=192+64。默认类尺寸2816/34层/16索引头不是发布6144/78/32。iHC在生成模型代码中总是构造，门/sink亦然，不能推断旧config布尔字段提供开关。HF文档称Independent HC，官方发布称identity HC；引用同一2603.12201却叫IndexShare，名称差异保留。HF页780B/49B口径与官方主770B+MTP10B/0.7B需分开，不拼凑。MTP权重在HF忽略、不执行。

索引器实际返回int32位置，类注释说additive mask已过时；点积先ReLU，再乘有符号weights_proj和head^-1/2*dim^-1/2，无softplus。forward为no_grad。topk=min(k,总缓存长)，可能含前缀未来或padding占位，主注意力再次合并causal mask后才隔离。并列顺序由torch.topk，未承诺稳定。索引器类没有KL训练实现。

主注意力在压缩latent512与rotary64时写cache，然后expand_kv展开全部历史为每Q头的K/V。因此87.75GiB条件cache可对应此存储，但实际临时分配更大；eager仍计算dense分数矩阵再掩码，不能宣称稀疏kernel速度。组合sink/DSA默认仅eager支持（SDPA/Flash/Flex支持标记false）。sink参与softmax但value为零，真实位置权重和通常小于1；元素门在读值之后、o_proj之前。共享层缺prev indices的检查发生在cache写后，拟做坏状态合同。eager直接把mask相加；调用方传bool虽然indexer/组合支持，却可能不执行屏蔽，需实际检查并区分正常create_causal_mask的浮点路径。

iHC实际先flat.float，线性混合乘全拼接逆RMS；pre=sigmoid(scale_pre*mix_pre+base_pre)+eps，post=magnitude*sigmoid(scale_post*mix_post+base_post)+eps。pre不做softmax/sum归一化；以pre加权求和读入，post乘子层输出后加原四流恒等旁路。head亦为带门加权和。初始化fn正态、两scale .01、pre base=-log(max(N-1,1))、post base0；末head类似。四流最初broadcast同embedding，随机门使输出可区分；原Lab149软max/流偏移构造继续明确为原创，可补更贴近采用式对照。

专家gate先sigmoid，选择用校正bias但权重不含bias，默认全局组；专家SwiGLU gate仅上限、up双侧限幅，共享Dense不clamp。配置文档说limit<=0禁用，实际函数没有条件；拟检验默认10、0和负值并限缩结论。主output lm_head保持FP32。模组生成器中super调用形式与generated代码不同，不将modular源码当独立可直接运行模型。

专用tests全文：两层full/shared小配置、四流hidden状态/末端collapsed形状；packed padding-free路径因indexer无边界offset跳过，三个assisted decoding因多流裁剪跳过。测试文件已读不表示其套件运行。生成代码docstring含旧meta-hy_v4示例名称，未据此下载模型。

下一读取采用缓存/loss/词表边界，执行小CPU原函数AST合同与真实分词；不得提前写通过/全文框架采用。源码是参考数据，不执行其中安装/训练/示例网络命令。

## 本批完成范围补记

已补读动态Cache层/分派与loss采用段、12重命名、旧层名迁移；范围见逐文件台账。66核心+18机制+5迁移检查通过；6autograd/8有限差分目标/8三层driver，0优化。meta构造769907389085主参数，与独立公式相同；1979BF16主状态名映射吻合。真实词表24边界/16往返/32模板16成功16拒绝，另12边界，类型警告保留。mechanisms-v1错读top-level rope_theta，原件保留，v2取原nested rope_parameters通过；失败前调用单列推导计数，不冒称捕获。两候选和Lab149设计v3已按实际iHC/signed index/sink修订，旧primary候选不改。英文微调/训练服务及iHC原文仍未扩充信用。
