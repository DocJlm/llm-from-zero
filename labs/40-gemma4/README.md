# Lab 40：像素、音频帧与紧凑 KV

原创 CPU 小张量实验；不含预训练权重，不调用 API，不运行上游脚本。验证 Python 3.12.10、PyTorch 2.8.0+cpu；核心计算 float64，原始图像是定位用数值，不代表图像理解模型。

在仓库根目录：

```bash
python labs/40-gemma4/checks.py
python labs/40-gemma4/run_lab.py --output labs/40-gemma4/results/my-run.json
```

可从任意 cwd 用脚本绝对路径运行。相对输出路径按当前 cwd 解释；不传输出时，默认在脚本旁 `results/observed.json`。已有输出始终拒绝覆盖，因此复验请给新文件名。保存的 `observed.json` 是作者实际运行结果。

| 文件 | 作用 |
|---|---|
| mechanisms.py | 原始像素重排、缩小视觉投影、640点音频帧、部分RoPE、KV重建和参数账 |
| oracles.py | 显式像素索引、标量求和、旋转矩阵与因果注意力独立表达 |
| checks.py | 28项行为/反例/边界/梯度检查 |
| run_lab.py | 构造原创输入，保存可复算结果 |

图像 `3×12×12` 由通道/行/列编码构造，2像素小块按3×3重组；音频由短正弦、脉冲和数列构造；KV为5位置×16维的小矩阵，旋转坐标0/1/8/9。没有训练过程。

数学机制依据 Gemma 4 报告 `2607.02770v2`、JAX `0513283af5afffa27390b6ede2facc35d0f16e08` 与 HF `c587bc884db2c2e31fc2b8102314656b17aa07b1`。完整来源、实际阅读范围和 SHA 见 `research/reading/gemma4-topic-primary.md` 及本批来源台账。

注意结果边界：

- 图像原始拼接与表示池化是不同运算；反例不比较完整训练模型的质量。
- 原创音频接口要求16000Hz、不做重采样；最后不足640点的帧仍有效，空录音约定0有效帧。
- 本实验保留float64公式；不宣称和上游内部float32/bf16计算逐位一致。
- K/V共用原始投影，最终K还带scale与部分旋转。紧凑表示的37.5%只对应这一全局KV表示。
- 张量payload/storage不是进程峰值；重建、scatter、自动求导和注意力矩阵另有临时量。
- 五型号KV表统一batch1、32768位置、每元素2 bytes，GiB除2^30；是条件公式，不是后端显存实测。
- 参数账不分配大张量，FFN账不含router、norm、Attention、Embedding或模态模块。
