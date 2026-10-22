# MiniMax‑01文本缓存与生成核读（2026-10-23）

父提交8c2d43019dfca1f79751342e29fe6a5f1e38727d。本批前已核工作树干净、远端同HEAD且PRIVATE。上一Goal轮为实际进展：MiniMax全文/算术批已提交推送。Goal继续active，本批不验收全家族或整书。

## 阅读范围与版本

[文件台账](minimax01-code-files-v1.jsonl)共14条：旧Text源码补357—1701行，与前批1—356累计全文件；7个完整文件范围；2个依赖部分范围；4个重复/差异映射。旧范围1—356确实复看，不新增通读信用。缓存工具只读采用的动态层、长度与重排等范围，非整文件。

GitHub固定57cf223b；HF旧Text a7351bf2、VL308b7993；Transformers沿既有归档360d22e2，采用的4个文件与原清单SHA相同。本批新取MiniMax-Text-01-hf元数据、配置和模板3项，均HTTP200，固定f7ce01366e8585a8948f19aedc8e20628c6965e5。元数据只定位版本，未下载权重或tokenizer主体。完整来源见[清单](../manifests/minimax01-code-v1.json)。官网文档只看可见架构与内置用法片段，未冒称整页/链接通读。

VL文本变体两处导入移动/空白及shared_intermediate列表兼容差异已看；其余映射已读Text。VL文本配置与Text、HF main与GitHub推理main逐字相同；内置模板JSON值与旧版相同。0新Datawhale通读信用，0论文重新通读或新图片查看。VL配置类127行已读，尚未运行。

## 旧版有界执行

[check-legacy.py](../minimax01-code-v1/check-legacy.py)从旧Text文件提取13个类/函数及两个生成方法，保持函数体；后者去掉staticmethod装饰单独调用。配置为明确小尺寸SimpleNamespace，使用实际Torch/einops；未运行整个模块顶层、旧版完整模型或FlashAttention内核。

18个独立数值场景（2种子、5长度，长序列再测首行左padding），每例对照整因果矩阵输出与终态；其中16例再对照一次前缀续算。线性入口54次，普通Attention1次、Decoder+底层参数记录器1次、独立MoE1次。参数记录器另经直接Flash类forward调用1次；返回零仅检查参数送达，不作数值成绩。

实际边界：缓存分支忽略新段遮罩（示例最大差0.2930188）；训练模式/do_eval=True返回None；普通Attention以hidden_size reshape失败但不属于默认Decoder选择；attn_mask未送达Flash的attention_mask；线性张量被reorder误按tuple处理，3样本/2头产生越界；generation只留末词且丢显式位置。MoE6词元独立专家加权差2.98e-8。[原始结果](../minimax01-code-v1/legacy-check.json)保留调用和源码SHA。

## 内置实际小模型执行

两个随机实例，各22,492参数，均8层（7线性+1softmax）、3专家选2、hidden12/2头×8维，实际eager CPU fp32。完整模型入口35次、完成33次；2次失败为多词自动缓存续算，不是进程未收尾。训练反向1次，75梯度张量有限且非零；优化器0。3次generate均返回，包括beam2，不把返回等同缓存行为正确。

第一模型4组长度/切点：9/4、255/128、256/255、257/256。前缀因果对照通过，默认缓存第0槽位长度0而第7层为实际前缀长度。前两组自动多词续算报遮罩尺寸错；后两组返回且在3e-5容差内。显式完整遮罩/位置4组皆与整段一致（最大差4.47e-8），该诊断不修改上游默认实现。

为解决单词自动路径误差过小可能掩盖错位置的疑问，第二模型把softmax Q/K随机权重放大40倍：直接记录默认续算position0而应为8，误差0.00157124；显式诊断2.24e-8。两样本重排后，因线性状态未跟随移动，显式正确位置下仍差0.00734825。放大权重是合成诊断，无训练/生产权重结论。

内置reorder只动softmax，reset保留旧线性状态；batch_repeat/select因尾部softmax的线性槽位不存在而各报IndexError。crop有意不支持且明确RuntimeError。真实发布配置加载成功；保留rotary_dim64但原生RoPE实际cos宽128，与旧类部分旋转不同。未读权重转换器、未验证发布权重语义，因此只记配置消费差异。

[完整小模型结果](../minimax01-code-v1/native-check.json)、[针对性诊断](../minimax01-code-v1/cache-stress.json)、[逐步结果](../minimax01-code-v1/native-progress.jsonl)及独立traceback可追溯。首跑小配置的整数0被严格float字段拒绝，随后改0.0；详[执行经过](../minimax01-code-v1/verification-history.md)。真实发布配置总加载2次（失败首跑也已经加载），不能把首跑算成模型前向。

## 写作与数值口径

[模型候选](../minimax01-code-v1/model-candidate.md)与[缓存伴读](../minimax01-code-v1/code-study.md)各8节6个展开答案。原报告候选保持原批校验值，新的补充通过互链连接。资源数字是明确公式估算：70×64×128×128×4字节=280MiB；10个softmax层的2份KV、8头×128维×2字节，在2^20词元时40GiB，2^22时160GiB。456B×2字节=912GB≈849.37GiB。均不包含其他存储，不冒称显存实测。

不将旧推理代码训练分支缺失扩大成架构不能训练；内置小模型反向证明所测实现的梯度路径可走，未证明收敛。原生代码不是简单“新版修好全部”，其缓存边界如实保留。原生RoPE差异不直接证明模型转换质量下降。

## 许可、环境与未完成项

旧MiniMax代码MIT，文本差异片段随[来源许可](../minimax01-code-v1/SOURCES-LICENSE.md)保留声明；模型权重是此前已读独立协议，不能称权重MIT。Transformers代码文件头为Apache-2.0，只引用与执行ignored归档，不提交原文件。

仅新增einops0.8.1单个包到ignored target，旧虚拟环境不变；沿Torch2.9.1+cpu和既有固定Transformers/依赖。0GPU、0默认云费用、0新代理、0分词/图像处理运行。原有251MiniMax缓存及4个采用的Transformers文件复核未改。没有站点构建/浏览器/搜索新验收，本批不改docs/labs/tests，正式仍294内容+7导航。

下一步读VL图像处理器、处理器/模型视觉合并及采用的视觉编码范围；核MR-NIAH真实数据与响应适配；完成Lab136训练/资源设计和包，再正式页/交互验收。M1/CISPO及各现代版本、多模态、其他家族、Datawhale实际阅读与整书验收范围完整保留。B音频听核沿用户确认，无需重问。所有命令终态后持续私有commit/push，不公开、不启Pages、不标complete。
