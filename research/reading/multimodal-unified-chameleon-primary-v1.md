# Chameleon v2原文、公开实现与发布边界

2026-10-18。对应1617候选第3节；这批研究已完成，不代表整章、完整实验或全书验收。

## 实际读过的范围

- [论文2405.09818v2](https://arxiv.org/abs/2405.09818v2)，修订日期2025-03-21。27页全部文字与110dpi Poppler页图，包括参考文献、附录样例、表8—14。PDF 25245551字节，SHA256 `a937480c856ba915e93de1419b37c5572cf8e52f6490ce6a05d8aeff389b0d18`。逐页具体观察在`multimodal-unified-chameleon-paper-v1.jsonl`，不把引用论文视为已读。
- [公开仓库固定提交](https://github.com/facebookresearch/chameleon/tree/dbbe47fdbc7a3cc4982ae931fea75e227262e70a)，提交日期2024-07-29。选定12文件全部静态阅读，共2257物理行，包含重复许可头、说明与例子，不称2257独立代码行。逐文件范围、SHA与观察在`multimodal-unified-chameleon-code-v1.jsonl`。下载时逐文件验证Git blob SHA；90452a再次核对全部阅读资产字节/SHA。
- [Meta 2024-06-18发布说明](https://ai.meta.com/blog/meta-fair-research-new-releases/)只读Chameleon段（工具turn873view0行61—65）；论文的交错输出研究模型与混合输入/文字输出发布版本分开，未声称整篇博客通读。
- [Transformers Chameleon文档](https://huggingface.co/docs/transformers/model_doc/chameleon)核读overview及使用例子行131—252（turn872view0），其中同样说明未发布图像生成模块。未读全部API页、未运行文档例子。它只作公开边界交叉核查，正文实现说明采用固定Meta提交。
- arXiv元数据、GitHub归档状态、Hugging Face门控页面与模型申请页属于发现/边界核查；没有填写申请、接受门控、取得权重或读到完整受限资产。

获取清单`research/manifests/multimodal-unified-chameleon-{primary,code}-v1.json`保留获取时`not_read`状态；实际阅读以后写到独立台账，旧发现清单不伪装成当时已经读过。上游全部放`.references`，不提交。

## 进入正文的技术结论

图像tokenizer仍存在；early fusion指离散图文序列经共享骨干早期共同处理。图码与联合词表ID须映射；统一词表不等输入输出权重绑定。每图1024码与两个边界占1026位置；三个图块在4096里留下1018位置，四个已超8，尚未计其他标记/文字。

`TextDecoder`的允许集合与图块空间阈值、`ImageDecoder`的1024步后强制EOI、`generation.py`的逐步追加历史相互印证。切换decoder会拼完整历史，但新adapter重新建缓存/prefill，不把它称为跨模态直接共享KV。源码默认`img=False`，BOI列在额外停止标记；分析保留的研究分支不等于提供解除发布限制的运行步骤，也不证明公开权重能生图。

QK LayerNorm沿每头head_dim且在RoPE前；残差分支是RMSNorm，位置是`x+N(F(x))`，不是`N(x+F(x))`。z-loss出自论文训练描述，公开推理forward没有实现该训练损失。源码中block-diagonal推理attention不能证明未公开的训练packing细节。

输入预处理的白底alpha合成/短边缩放/中心裁剪，是固定推理文件事实；论文SFT输入pad/输出crop另记。所有当前代码阅读均未执行上游模块。VQ内部、token_selector、loader、停止规则等未完整下载/阅读，不虚构整仓通读。

## 数字核查与保留疑点

此前只读正文图9时，Gemini+的41.5%胜、34.5%平只能算58.75%，与正文60.4%不一致。继续读到附录表11后，明确获得总体435/362/251与混合194/145/102计数：总体58.7786%，混合60.4308%。已在正文区分总体58.8%与混合子集60.4%；不再写“没有计数”，也不推断作者为何选择或混用了不同口径。附录表12—14总体51.6%、69.1%、61.7%可按半平局复算。

第一阶段分项2.9+1.5+0.4=4.8T，表1写4.4T，原因未解释。表10混合55.3%/文字57.7%，按441/607加权为56.6901%，也不能得到图9的55.2%。这两处保留来源差异，没有擅自修表或发明去重/过滤过程。安全段30B与表5的34B、README的30b名称也不自动合并成一个检查点身份。

`vocab.py`反向转换辅助数组将键和值分别排序，需要实际资产满足对应关系；原创非单调映射反例揭示这种假设，未据此宣称正式资产有错误。`AllowOnlyTokensInBatchIndexRangeLogitsProcessor`静态存在保留旧非法logit的疑点，但当前主生成入口没有调用这一类；未执行，不扩张为已复现产品缺陷。研究范围集中于本书采用的路径。

## 有限计算与续作

先写`research/unified-chameleon-mechanism-spec-v1.md`与输入，再写脚本。83c5ef运行9组全过，ffc741读回全部数值：Python3.13.7、torch2.9.1+cpu、1线程，零模型/权重/优化器/GPU。BF16存储例实际三数都变1024；z-loss中心差分最大绝对误差约3.2342e-10。它们是数值与格式机制检查，非训练稳定性实验或完整Lab113。

候选第3节16小节已写。下一步回到原版Janus资产配置、必要VQ/SigLIP/对话模板及CFG修复，然后读Show-o/Transfusion原文，设计完整训练与评价，完成Lab113、题解交互及全章验收。没有新Datawhale通读或独立代理信用；主站仍242内容+7导航。
