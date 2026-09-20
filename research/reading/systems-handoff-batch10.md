# 系统与应用资料通读：批次 10

固定版本沿对应 manifests；本批 50 条记录，累计 511 条、171 篇独立技术正文。重复与同章变体不计新增独立篇。2659 个已下载文件 SHA256 全部一致，续读队列 2499 项。阅读不等于复现，没有运行上游 API、训练、安装或 Notebook。

## 实际范围

- llm-universe：C2–C5 Notebook 镜像及差异；C7 五篇进阶正文与两个分块评测 Notebook；DW 高校行/SCNet 两套 RAG 示例全教学正文；导航；九份知识库 prompt 教程映射到 llm-cookbook 原文去重。
- llm-cookbook：C1 全部 docs 教学文字和中英代码输出；content 同课所有载体的精确相同部分复用已读范围、差异完整补读；ChatGLM 对照附录 75 单元全文。C1 指南旧 Notebook 在早期批次读，本批重新通读不同的 docs 版本。
- 逐块来源证据：systems-notebook-mirror-evidence.json、systems-dw-scnet-mirror-evidence.json、systems-cookbook-c1-mirror-evidence.json。

## 重要审校点

1. C7 查询改写保存输出把倒三角符号改为 arctan，后文仍称正确；难例子集的基线与总体不同，提升不能推广到整个测试集。
2. C7 Embedding 微调 contrastive label 说明与公式方向反了；负例选择、旧 DataLoader 变量和验证阈值口径详见台账。分块评测的字符串赋值没修改 Document；同默认 Chroma collection 可能串库，仅静态疑点。
3. C5 BLEU Markdown 缺参考列表外层，Notebook 已修为 [true_answers]，保存结果未同步；按载体分开，不能整体说全都缺该层。
4. DW/SCNet 示例切片 [:dimension] 切的是 batch 维；CUDA 硬编码。SCNet Notebook 局部 client/全局 client 混用，Zhipu 检索器未定义且与入库 Embedding 不同；部分练习空缺另标 incomplete_upstream。
5. C1 提示原则 L400 把华为 GT Watch 当虚构产品，官方 WATCH GT 资料反证此例不可靠。官网检索仅核查存在、发布年月与规格字段，未冒充全文阅读。链接在记录。
6. C1 推断 docs 使用 eval(model_output)，Notebook 同章使用 split 并没有 eval；中文当地政府标签两载体不同。不能把一份载体的问题套到全部。
7. C1 文字转换 Notebook cell59 润色凭空增加 12 英寸、感谢信、优惠券。ChatGLM 附录将错译/错品牌仍评为正确；模型比较未控制解码参数与版本，不能支持家族强弱。
8. C1 订餐 Markdown 的 JSON 摘要返回菜单而非订单，英文金额也对不上；Notebook 中杯雪碧错误标大杯价，中文版又换大杯。应将菜单字段和计算独立核验。

## 未完成与后续

图片像素、外链 PDF/原视频不计已读；聊天 Notebook 自动 Bokeh JS 载入资源未审阅，不属于已读教学源码。llm-cookbook C2 及后续课程、self-llm 长尾、hello-agents 实例代码等继续队列。所有批次均为检查点，不代表全语料完成。
