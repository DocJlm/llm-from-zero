# Lab 38：Gemma 3n 机制算术

原创 CPU 小张量实验，不下载权重、不调用 API、不训练完整模型。`mechanisms.py` 是教学子集，省略完整 Attention/FFN 主干、图像/音频编码器、学习后的权重和生产缓存。

在仓库根目录运行：

```bash
python labs/38-gemma3n/checks.py
python labs/38-gemma3n/run_lab.py --output labs/38-gemma3n/results/my-run.json
```

依赖 Python 3.10+、PyTorch；参考运行 Python3.12.10、torch2.8.0+cpu。无 NumPy、transformers 依赖。新环境可安装：

```bash
python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
```

从别的工作目录运行时，给 `run_lab.py` 与 `--output` 完整路径即可。输出父目录会创建，已有输出文件会拒绝覆盖。结果含代码 SHA256 与环境，输入全部在 `experiment()` 中明确构造，CPU float64，无随机数据。参考 JSON 是实际运行保存，不是手工编辑日志。

覆盖：门控FFN前缀与尾列mask对照；PLE查表/入口投影/当前hidden门控；经典AltUp与Gemma式输入相关变体；低秩因子和初始化梯度；共享KV的来源、局部读取、逻辑字节与view存储。27项测试含独立标量GELU/AltUp oracle、手算答案、有限差分、异常输入与因果可见性检查。

论文与发布实现不同：MatFormer v2每步抽一个宽度；经典AltUp吃旧活动输入，Gemma式吃预测活动输入；LAuReL裸低秩与加RMSNorm的Gemma式支路分开；PLE只注入非活动路。小实验Norm gain固定1、AltUp两路（实际默认四路）、活动路0、推理系数路径不模拟训练期weight clip。用简单函数代表昂贵主干，不能据此估计模型质量、手机延迟或训练节省。

来源与精读范围见 `research/reading/gemma3n-topic-mechanism-primary.md`、`gemma3n-topic-source-records.jsonl`。完整公式/练习见本书模型、带读与实验三页。
