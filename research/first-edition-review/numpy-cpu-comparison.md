# 装好 CPU 版 PyTorch，为什么检查模型还会报缺少 NumPy

2026-12-13。Lab133 的张量摘要用到 NumPy。沿同一条调用检查其他实验时，先从[196 份实际下载记录](gate-restart-downloads.json)定位包含 NumPy 导入或数组转换的脚本，再回到各自的安装说明。这里只对下表七处报告实际失败与对照，不据关键词断言其余包一定有或没有环境问题。

## 把环境差异缩到一个包

在 Windows x64 的 Python 3.13.7 中建立新的隔离环境。刚创建时，解释器找不到 `torch` 和 `numpy`。使用 [PyTorch 官方 CPU 轮子源](https://pytorch.org/get-started/previous-versions/)按下列方式安装。只装 PyTorch 和它要求的依赖，核对包括 PyTorch 在内的十份 wheel 的名称、版本和摘要。安装结果是 PyTorch 2.9.1+cpu，没有 NumPy。执行时移除额外的 PYTHONPATH，禁用用户包、限制 CPU 线程，不用 GPU。

```powershell
python -m venv dependencies
.\dependencies\Scripts\python.exe -I -B -m pip install --only-binary=:all: --no-compile --index-url https://download.pytorch.org/whl/cpu torch==2.9.1
```

[检查程序](numpy-cpu-cases.py)先从普通版端口 4315 下载每份旧 ZIP，校对摘要，在独立目录运行。然后仅新增 [NumPy 2.3.5](https://pypi.org/project/numpy/2.3.5/#files)，使用先前核过 SHA-256 的同一份 Windows CPython 3.13 wheel。另开空目录，再次下载并核对原 ZIP，执行原命令。对比已安装的发行包，唯一变化是新增 NumPy。第二次运行没有用第一次的缓存输出，也没有改动实验代码。

## 失败发生在哪一步

七个被检查的计算入口均从退出码 1 变为 0。失败信息相同，均为 `RuntimeError: Numpy is not available`。实际触发点都在张量转数组的代码里。数据准备等前置命令在两边分别执行成功。[具体命令、源文件行号、wheel 与原 ZIP 摘要](numpy-cpu-comparison.json)

| 实验 | 实际范围 | 加入 NumPy 后 |
| --- | --- | --- |
| 122 | 直接调用 `cpu_model_v1.tensor_digest`，输入一个含三元素张量的字典 | 摘要计算返回。没有运行微调。 |
| 139 | 生成数据，导出请求，执行 `check-model.py` | 报告与包内 model-check-v2 逐字节一致 |
| 140 | 生成数据，执行 `check-model.py` | 报告与包内 model-check-v3 逐字节一致 |
| 141 | 生成数据，执行 `check-model.py` | 报告与包内 model-check-v2 逐字节一致。没有执行额外图像渲染。 |
| 149 | 直接调用 `cache.tensor_sha`，传入三个整数 | 得到缓存张量摘要。没有训练稀疏模型。 |
| 150 | 直接调用 `checkpoint.identity`，传入三个整数 | 得到状态摘要。没有运行完整图片训练，也没有对照 Pillow。 |
| 198 | 训练取件卡的 center 布局，种子 11 | 训练完成，运行报告仅用时与包内同组结果不同。没有换其他五组。 |

《取件卡》在第一次更新前就给初始参数做字节摘要，其他几处在计算参数身份或保存状态时也走到同一个接口。检查 `import torch` 是否成功看不到这个问题。用下面一行先走一次[张量转 NumPy](https://docs.pytorch.org/docs/2.9/generated/torch.Tensor.numpy.html)，应当能打印数组 `[0 1 2]`。这行命令本身与模型权重无关。

```sh
python -c "import torch, numpy; print(torch.__version__, numpy.__version__, torch.arange(3).numpy())"
```

核查使用网页输入 `3d27a72fa` 对应的实物。Lab122 另有[配对脚本](../../labs/122-capability-project/pair_answers.py)直接核对第二版完整包的 SHA-256。改压缩包里的一个字就会影响这道练习，须保持该输入不变。保留这些结果，便于后续对照安装说明修订前后的范围。
