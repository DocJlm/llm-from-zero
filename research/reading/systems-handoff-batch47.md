# Systems reading checkpoint 47

新增21条：Qwen2-VL关键训练/OCR原图9、Coder正文6与Notebook2、Coder关键图4。累计1334记录/501独立全文，2831下载SHA通过；剩1749（P1=112/P2=1134/P3=503）。记录systems-batch47-self01..03.jsonl。

对本书的价值：
- 代码模型微调必须说清任务：甄嬛角色或法律QA适配不等编程能力提升；需加入代码任务保留评测。Coder普通MD加载Qwen2但NB实际Coder；法律NB在tokenizer初始化之前map，fresh kernel静态存在未定义变量问题。均未执行。
- Coder普通NB23cell含完整69条loss与TrainOutput699step/1418.2557sec/epoch2.99678；推理checkpoint690。法律NB17cell无输出，另有作者截图312step/1062.5894sec/epoch1；两份实验不能拼成同一训练复现。
- vLLM正文此版正确apply_chat_template，但max_model_len形参未用、stop IDs待核；8vs5.64 req/s实际约41.84%而不是写的34%。本目录缺对应benchmark脚本，只链浮动main，因此不能沿用另一目录计时口径。生成MNIST程序未测试，512token截断不是完整代码。
- 猜拳代码图片完整读过，固定3轮允许平局/1:0胜出，并非严格2胜；运行图只展示第一局且含源码不存在的当前比分行，不能算一致程序完整验证。此观察仅服务代码生成评测，不扩大产品审计。
- Qwen2VL图05-5梯度范数总体下降，与正文说上升相反；06-9/10公式主要可见项吻合，但06-11原图trires、06-12输出tries丢r，不能把四例称为完美OCR。完整标签语义仍待原数据，未执行OCR/物理公式验证。

所有数值是作者保存输出或明确算术核对，无模型/API运行。本轮不改网站、不发布。继续self-llm剩余正文/Notebook。
