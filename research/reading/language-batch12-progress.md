# llm-algo-leetcode 阅读进度

## 检查点：基础 Notebook 01—20

20份Notebook完整教学文字与代码已逐单元阅读，共有328个单元。没有运行上游代码；SVG图像和链接另留核验范围。累计808路径：{'non_tutorial': 131, 'full_text_read': 624, 'duplicate': 47, 'partial': 6}。

关键发现：13页多次重建TinyNet后仍复用旧Linear的optimizer，模型不更新；10页持久化仅加载回自身，没有文件保存恢复；16页Attention shape契约误要求Q/K序列等长，未检查K/V长度和Q/K特征；15页BatchNorm有偏batch方差直接EMA不等同PyTorch running_var；19页未注册Tensor也可能正确获梯度，不能将参数注册遗漏等同断图。

教学借鉴：小整数矩阵/逐位置标签断言有效；统一模板和字符串决策器过多，可能看似有代码却没验证真实机制。后续继续分组入口、硬件章节，再算法主线与配套代码；站点镜像须逐文件核对后映射去重。


## 检查点：硬件Notebook 01—20

再20份独立Notebook完整教学文字、公式、表格、代码/Mermaid已读；03首单元输出截断后单独补齐。另完整读6份基础导航、对照26份基础站点镜像的全部规范化文本差异并去重，差异保存language-part00-mirror-diff.txt。累计860路径：{'non_tutorial': 137, 'full_text_read': 644, 'duplicate': 73, 'partial': 6}。

资源关键疑点：Adam12bytes隐含FP32主权重，辅助函数又加一次4bytes；FP32状态账本也重复计。KV公式一处漏dtype字节数；MFU低不能仅归因通信IO；64/900Gbps例值易混淆实际GB/s规格。机制代理问题：graph_cost融合后中间张量反增、总代价恒定；lane利用率误称occupancy；重叠计算同步项抵消；流量与时间相减、任意布尔加分等不具物理意义。所有这些未当作实测或可靠结论。继续硬件21—33及算法主线。

## 第四个20份全文检查点

完成硬件21–33和算法00–06全部Notebook正文/教学代码，新增20份全文；另6导航完整核对、39硬件镜像逐文件差异核查后去重。台账language-batch12r—12za，镜像证据language-part01-mirror-diff.txt。SVG图仍仅图注，未执行上游代码。

重点缺陷：Llama示范labels双重shift成为预测t+2；DummyAttention/RMSNorm不能验证完整Llama；MoE全局softmax→topk→重归一化与topk logits→softmax数学等价，原文陷阱论证错误；RoPE维度配对描述和代码矛盾；checkpoint频率模型未计回滚；stream估计忽略依赖；TCO采购加折旧可能重复计费。继续算法07起主线，之后源码/镜像差异，保留大PDF和diy翻译待读。
