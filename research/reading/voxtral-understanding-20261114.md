# Voxtral 音频理解的输入长度从哪里来

2026-11-14 阅读 Mini 3B 与 Small 24B 初代发布快照各三份完整 JSON，另读报告 v1 第 5.1–5.3 节的文字与图注。图 7–9 的曲线未逐点读数，报告其余部分仍待精读。[报告第 5 节](https://arxiv.org/html/2507.13264v1#S5) · [版本及字节清单](../manifests/voxtral-understanding-config-20261114.json)

两个处理器都采用每秒 16000 个采样点，每次分析 400 个点，相邻窗口起点相距 160 个点。这对应 25 毫秒窗、10 毫秒步长。30 秒原始声音有 480000 点。处理器配置给每个 30 秒块 3000 个时间帧、每帧 128 个梅尔频带。第 5.2 节给编码器输出 50 Hz；适配器每四个位置合为一个，交给解码器时每秒 12.5 个位置。因此整块依次是 3000、1500、375 个时间位置。这个手算针对完整 30 秒块。短音频填充后，最后留下多少有效语言模型位置，要再核处理器对音频长度的计算和掩码。[Mini 处理器](https://huggingface.co/mistralai/Voxtral-Mini-3B-2507/blob/3060fe34b35ba5d44202ce9ff3c097642914f8f3/preprocessor_config.json) · [Small 原生配置](https://huggingface.co/mistralai/Voxtral-Small-24B-2507/blob/da5b42409f279fdd92febee0511a6c32828569c1/params.json)

两份原生配置里的编码器都是 32 层、宽 1280、20 个查询头。语言端则分别是 30 层宽 3072 和 40 层宽 5120。两者原生文件的最大位置字段都写 32768，但转换配置里的 text_config.max_position_embeddings 写 131072。后续应查发布方的实际使用范围、处理器和推理实现。单凭转换文件无法给出一个经过验证的最大可用录音时长。[Mini 原生配置](https://huggingface.co/mistralai/Voxtral-Mini-3B-2507/blob/3060fe34b35ba5d44202ce9ff3c097642914f8f3/params.json) · [Mini 转换配置](https://huggingface.co/mistralai/Voxtral-Mini-3B-2507/blob/3060fe34b35ba5d44202ce9ff3c097642914f8f3/config.json)

报告用两个问题区分“听出来”和“听懂了多少”。第 5.1 节保留 Whisper 的 30 秒填充时，法语识别受益，问答的两条曲线按作者描述接近。正文交叉引用图 8，紧邻填充实验的图注实际编号为 7。第 5.2 节改动进入解码器的时间分辨率，在 6.25 Hz 时法语词错率受损，作者选用 12.5 Hz。第 5.3 节只用跨模态续写训练时，三样例识别的词错率接近 60%；只用复述训练时，Llama QA 得分接近零。应分别保留识别和问答的任务、提示和分母，进一步核图与原始评测数据。上述结果来自作者描述。此次核对只处理配置、字节及时间单位，没有运行权重。[消融实验正文](https://arxiv.org/html/2507.13264v1#S5)
