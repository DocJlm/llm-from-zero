# Lab106 D10：Moshi固定运行接点

2026-10-17。D10使用当前固定代码e6a55d2722a65870ef52a6c9f6ecfc0e90f38362，版本声明0.2.13；模型固定kyutai/moshiko-pytorch-bf16@2bfc9ae6e89079a5cc7ed2a68436010d91a3d289。历史1fbbf36用于前文实现分析，不能在本运行记录里省略版本区别。当前读取的文件范围在duplex-resources-v1台账，并未审阅整个新版本。

## 资产与加载

duplex-assets-v1.json列出主权重15375500136B、Mimi384644900B、文字tokenizer552778B，总15760697814B。均为上游LFS元数据，没有下载或本地二进制校验。模型卡标明英语与CC-BY4.0；Python代码为MIT，沿用Kyutai/AudioCraft来源归属。模型许可不自动给出其他训练素材、声音或第三方组件的全部权利。

当前代码与旧模型仓库兼容入口仍在，但仓库没有config.json。CheckpointInfo.from_hf_repo即使收到三个本地资产路径，也先尝试取配置；默认服务器还会另下载未固定的dist.tgz。离线设计直接构造CheckpointInfo，明确使用固定代码里的原始Moshi默认配置，再以本地Path加载三项资产。若选择CLI，必须先准备与之相同的本地配置，并给出静态目录或--static none，不能把缺失配置后的网络回退算离线。

代码入口如下，表示加载步骤，不是本批已经执行的命令：

```python
from pathlib import Path
import torch
from moshi.models.loaders import CheckpointInfo
from moshi.models.lm import LMGen

asset_dir = Path("assets/moshiko-fixed")  # 先校验该目录三文件的SHA
info = CheckpointInfo(
    moshi_weights=asset_dir / "model.safetensors",
    mimi_weights=asset_dir / "tokenizer-e351c8d8-checkpoint125.safetensors",
    tokenizer=asset_dir / "tokenizer_spm_32k_3.model",
    lm_config=None,
    mimi_config=None,
    model_type="moshi",
)
mimi = info.get_mimi(device="cuda")
lm = info.get_moshi(device="cuda", dtype=torch.bfloat16)
generator = LMGen(lm, cfg_coef=1.0, check=True, temp=0.8,
                  temp_text=0.7, top_k=250, top_k_text=25)
```

模型/前端依赖闭包与实际加载仍待执行门槛核验；本片段不包含录音、网络服务或计时。参考server.warmup无条件调用torch.cuda.synchronize，因此不把其--device cpu选项当已验证CPU服务支持。CPU缓存小检查与这条GPU模型路线是不同范围。

## 当前流式边界

固定配置24kHz、12.5Hz，每帧1920样本；Mimi活动码本8，LM总音频输入16组，其中用户8组由外部提供，生成自身8组并带文字。step要求一次一帧，Depth上下文每个联合步重新进入；不能把输入17流当每步生成17流。

默认max_delay=1，首步返回None；有可解码输出后，tokens[:,0]为文字，tokens[:,1:]为八组同物理帧音频码。固定服务器还明确忽略第一个用户声学帧并重置Mimi，故D10的首个1920样本是已登记的初始化静音，不是真实问句的开头。

没有从当前step或服务器关闭路径得到完整有限输入flush保证。剩余源PCM、Opus编码缓冲、解码PCM、Mimi不足帧与LM延迟分别计数；补零政策需在计划中声明。最后输入后的观察窗结束叫horizon_reached，不倒推模型自然EOS。

参考服务器整会话由一个lock保护，握手在取得lock后发送，不能把一个模型实例当已支持多会话并行。当前web.run_app已使用host参数，D10仍显式绑定127.0.0.1；本批不启动任何服务、公开隧道或站点。种子在原程序启动时只设一次，实验每项的预热→reset→reseed应由作者适配实现，不沿用原服务器启动值冒作每项种子。

kind0/1/2是握手/音频/文字消息。原协议没有本书的取消确认和generation字段；关闭旧连接后以新连接ID隔离迟到回调是作者控制政策。模型算出但未播放的语音不能记作用户听过，静音也不等GPU计算取消。

## 环形位置的小检查

旧1fbbf36的delta==0疑点在新的源码中已改为基于last_offset及delta<=0计算位置。0a2ea1先冻结三组作者输入，0db4c7全文检查88行程序并首次运行3/3通过，14个追加步，含一次reset。只提取执行KVCacheResult和RingKVCache两个已读类，CPU/float64、batch1/head1/dim1、每次T1，无任何Moshi权重。

满容量3时，前三次位置为[0,-1,-1]、[0,1,-1]、[0,1,2]，第四次为[3,1,2]；核物理槽中的key/value与这些位置对应。reset后旧内存仍可能在槽内，但无效位置必须被屏蔽。检查同时覆盖respect_exec_mask为真/假的单流正常执行，不含异步batch暂停、多token追加、完整注意力、GPU、Mimi或LM生成。

结果在results/duplex-cache-v1。它支持这组明确的缓存位置结论，不是完整双工系统验收，也不改写上一轮Gloo失败记录。
