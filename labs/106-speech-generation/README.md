# Lab106：从声学目标到持续播放

2026-10-16。当前完成A1的13组作者算术/CPU算子核对，首次执行1cd8c6全部通过；报告和原数组保存在results/condition-duration-v1。A2码本序列、B持续播放/中断、C质量覆盖和D真实模型完整资源设计仍待，不能把A1通过称为整个语音章节或模型验收。

## A1实际做了什么

执行前规格CONDITION_DURATION_SPEC_V1.md与authored-inputs-v1.json在c72e8886冻结。condition_duration.py是原创有限维算术，condition_duration_probe.py提供独立循环、闭式、中心差分和CPU Torch对照。没有调用上游TTS、MFA、WORLD、CWT或声码器。

| 检查 | 本次结果 |
|---|---|
| 条件均值与混合密度 | 两目标固定均值/固定第一种/已知条件的MSE为1/2/0；双高斯p(0)≈0.107982、p(±1)≈0.399076。x=1000直接密度下溢0，log域仍有限 |
| 时长展开和错位 | [2,0,3,1]展开6帧、归属[0,0,2,2,2,3]；改[1,1,3,1]总长不变却有一帧错位，平方和145 |
| 展开反向 | loss16/12；解析/独立scatter/CPU Torch梯度一致，中心差分最大差1.397779669787269e-10；零时长行在直接展开路径梯度0 |
| 批次分母 | 2×8×2存储、有效长度6/3；全有效均值23/18，逐非空样本均值1.25；误除存储分母0.71875，不mask为4288.65625，padding梯度0 |
| 时长整数化 | 作者半上取整与遇半取偶不同；原时长×0.5逐项取整总长4，不等整句长度×0.5的3 |
| F0/能量 | 未观测F0/null和voiced分开，插值不改变标记；已观测基频倍频为+12半音；幅度[3,4]的L2/平方和/均方为5/25/12.5 |
| 历史与停止 | 作者递推teacher forcing MSE0.04，自由递推14/75；停止严格>0.5，达到上限单列truncated |
| 空目标及入口 | 全空有效平均为null；空样本不增加全有效/宏平均分母，保留排除数；35个非法/越界输入逐项拒绝 |

这些值来自作者向量、分布、时长和条件，不是真实音频的识别率、自然度、合成速度或听者评分。冻结v1规格中“无声”指未采用基频的voiced=false状态，措辞过宽；它也可对应听得见的清音，不证明静音。当前正文已明确区分，输入/算法/原结果未改，详见research/reading/multimodal-speech-generation-condition-duration-check-v1.md。高斯混合不是Tacotron2的logistic混合；半上取整不是对原FastSpeech2实现的承诺。

## 输出与原件

本次report.json为36291B，SHA-256为020c1da5cbe1bde63eb9390c7255271ba93f7b89a1eb89dc5bdf22fc463002c6。它绑定规格/输入、两个实现文件和两个产物的身份。authored-inputs.json保留冻结输入原字节；arrays.npz保留R、帧归属、展开值、三种梯度、批次预测/目标/mask/梯度。

首次运行环境：Python3.13.7、NumPy2.3.5、Torch2.9.1+cpu，float64，Torch1线程，无CUDA build。中断恢复后f87741重新核原文件身份，没有重跑实验。

每项完整观察在report.json的checks中。G13逐例保留参数和错误；NaN/Infinity只作为有名称的异常材料或显式字符串写入报告，不输出非法JSON数字。

## 自己运行

下面是可选择的独立环境示例，不会自动下载模型。CPU wheel是否适用于自己的解释器和操作系统，应以实际安装结果为准。

```powershell
python -m venv .venv-speech-generation
.\.venv-speech-generation\Scripts\Activate.ps1
python -m pip install numpy==2.3.5
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python labs/106-speech-generation/condition_duration_probe.py --output labs/106-speech-generation/results/my-condition-duration-run
```

输出目录必须位于当前仓库内且尚不存在；已有目录会拒绝。程序会先核输入/规格与提交收据的一致性，因此修改输入后应明确建立新实验版本，不能悄悄沿用v1标签。脚本不运行训练或发出外部模型请求。

只想看一个函数时，可以阅读condition_duration.py。注意这是最多64展开帧的教学入口；其限制和拒绝政策不是NumPy、PyTorch或任何上游TTS的完整能力声明。

## 来源与后续

Tacotron2 arXiv v2五页、FastSpeech2 arXiv v8十五页全文/原图的身份与实际观察在research/manifests/multimodal-speech-generation-classical-v1.json及reading同名记录。FS2正式会议版对照仍待；原文小波逆式的疑点不由本A1实验解决。

VALL-E arXiv v1十六页文字与原页图已读，记录见research/reading/multimodal-speech-generation-valle-v1.md及同名JSONL。Moshi v2的67页全文与原页图也已读，观察见research/reading/multimodal-speech-generation-moshi-v2.md/.jsonl，当前身份/状态在research/manifests/multimodal-speech-generation-moshi-v2.json；原codec-lm-v1 manifest保留下载时Moshi未读的历史状态。

后续各层先补具体采用源，再冻结其完整输入、预期和运行条件。完整章节拟为1610《模型怎样发出声音并参与对话》，当前第1—4节仍是候选；第4节的4×3声码表是作者手算例，A2未冻结或执行。并非已公开的成品站点。
