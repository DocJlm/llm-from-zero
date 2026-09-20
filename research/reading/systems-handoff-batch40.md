# Systems reading checkpoint 40

新增21条：8篇独立全文、1完整NB、1辅助README、2重复源码映射、5源码/配置、3完整图和1部分图。累计1178记录/438独立全文，2784下载SHA全过；队列1867（P1=188/P2=1173/P3=506）。全部研究未完。

路径：systems-batch40-self01..02.jsonl；systems-llama4-code-map.json。范围：Llama3.1 LoRA NB/o1-like/GGUF、Llama4正文及源码/配置/四教学图、MiniCPM五篇及train.py/train.sh/ds_config。

本书具体价值：
- 训练与保存证据：Llama3.1 NB仅113/699步，11loss行，checkpoint100重载有回答。process日期与保存解码不一致、输出双EOT；不能当当前代码3epoch完成。标题“合并”实际Peft加载未merge。
- 推理模型：o1-like是多轮JSON prompting，26步上限（>25）而非25；至少3步只在prompt、未强制。单strawberry且基线采样不同不支持准确率总体提升；总耗时含HTTP重试不等模型内部思考。
- 端侧：GGUF导出基底换unsloth须与adapter训练base匹配；没有量化命令，格式转换不等4bit；源码main与b3878二进制版本混用。GGUF展开词与Ollama仅支持GGUF等绝对说法待规范核。
- 模型：Llama4表把Llama3与3.1发布时间/405B/128K混用；程序只文本不实现视觉；17B激活与109B驻留区分，212910MB=208GB单位待正。图10M NIAH不是此eager程序实际可用10M。
- 小模型：MiniCPM2.4B是非embedding；CPU offload全量22GB是条件化作者报告。配套代码qv LoRA而正文qkvo；fp16模型加载但Trainer没--fp16，DS fp16auto是否开启待版本解析；stage2同时写offload_param不等实际卸权重。没有运行CPUAdamBuilder（模块导入即编译），仅源码阅读。

图片缺口：Llama4/images/01-4.png透明底黑字在view_image中部分不可辨；彩色/深灰标签及箭头读到，原条status=partial保留队列，不能算整图全读。01-1/2/3已完整看图。其余结果界面图与外部framework原始固定源码仍待。

未执行上游/训练/服务/安装/GPU/API。下一批接MiniCPM-o多模态/语音及Notebook，随后MiniMax等。批次是进度检查点，不是完整交付。
