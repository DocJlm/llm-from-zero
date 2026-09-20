# Systems reading checkpoint 48

新增21：Step3.5两篇；TransNormer四篇/18cell NB；XVERSE六篇/25cell NB/七配套源码与依赖。累计1355记录/513独立全文，2832下载SHA通过；剩1728（P1=98/P2=1127/P3=503）。台账systems-batch48-self01..02.jsonl。

课程可用观察：
- TransNormer实际NormLinearAttention的qkvu_proj/out_proj与GLU l1/l2/l3，教程却填q_proj等，且MD与NB均未get_peft_model就Trainer基础模型。训练cell无输出，没有LoRA训练完成证据。MD重复trust_remote_code语法错；这类问题会把“LoRA显存”估计变成全量训练，须检查实际trainable参数。
- XVERSE MD目标c_attn/c_proj/w1/w2与NB实际七投影不同，MD缺注入，NB有注入19,988,480参数。NB完整93条loss/932step/1790.712sec/epoch3.99；MD写3epoch，NB4。原训练问题答“我知道”非独立评测。左pad而BOS标签不mask涉及shift后pad→BOS监督，需小张量核查，未执行。
- 量化脚本先完整FP16.cuda再quantize4，4bit运行占用不能代表加载峰值。history每轮重置不具多轮记忆。MoE25.8B/4.2B区分常驻和激活；固定20%额外显存不能概括KV条件，示例device未定义。模型数字仍是教程转述待原模型报告。
- Step两文工具日志都上海6℃→答案22℃并加湿度/风速，无忠实性检查；SGLang版还用eval解析arguments。模型自我介绍速度/成本/多模态不是测量或一手事实，不纳资源表。MTP3简介≠vLLM启用一个draft token；nightly/main外部未固定。GPU数量不能替代卡容量/互联选择条件。

作者日志与我们的检查分开；无训练/API/GPU或上游执行。图片尚有缺口，不称全仓通读。本书采用这些观察帮助讲模型输入、LoRA实际参数、资源与验证，不移入UI产品操作选题。继续self-llm Yi/Yuan/Index与设备相关正文。
