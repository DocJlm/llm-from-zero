# Systems reading checkpoint 49

新增21：Yi四正文/训练脚本；YuanM32三正文/README；Yuan2五正文/三完整NB/README；100条数据全集/两GPU图。累计1376记录/525独立全文，2835下载SHA通过；剩1709（P1=83/P2=1125/P3=501）。记录systems-batch49-self01.jsonl。

本书资源/数据/微调可用观察：
- Yuan2约6GB训练对应作者100条、max384、batch4accum1、LoRAr8七线性投影。BF16 NB28cell 75step21.937秒；FP16 NB30cell 75step25.0739秒，可训9,043,968/all2,097,768,448。无heldout，loss显示0是拟合观察。FP16可训adapter转FP32后model.dtype仍FP16，适合讲不同参数dtype；推理cell反而加载BF16，不能直接用于其宣称的无BF16设备。
- 关键版本证据：两NB保存ds[:2]为“你是谁/你好”，固定dataset/huanhuan-100.json实际首两条“娘娘/是皇上有心”且全100条没有“你好”。100条已全部逐项读过，96唯一，重复你是谁4次、皇上驾到同答2次；因此作者日志不能当此数据版本的复现实证。
- 作者GPU图3090瞬时5188MiB/0%利用、2080Ti4873MiB/38%；不是训练全程峰值。不能由此保证任意2B六GB可训，也不能从BF16原权重推必须某GPU型号（可转dtype）。
- Yuan2 vLLM20cell完整，单prompt.4749s/两prompt.6165s是作者generate墙钟，CUDAgraph在计时前；两prompt生成C++裸return缺表达式/分号。服务通≠生成程序正确。
- M32量化fork外部未固定；cat safetensors*只有字节分割件才可拼，不是通用HF权重分片合并方法，且可能匹配已有目标。总40B/激活3.7B等由README转述，原报告尚缺。
- Yi真正包含完整RAG数据流（500字符块/150重叠/MiniLM/Chroma），不等同仅LLM封装；需检查embedding截断、源文档展示和证据忠实性。Yi LoRA q_attn与常见q_proj需实查目标，训练/推理模板不一致，checkpoint600最好无验证指标。

只做静态全文、数据去重和原图阅读；无上游执行/GPU/API，不改课程站点。继续Index与设备相关正文；其余翻译/应用Notebook及众多图片/配套源文件仍在队列，不称全仓通读。
