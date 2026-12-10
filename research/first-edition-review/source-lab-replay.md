# 从实验页的源码入口复跑 16 个例子

普通生产站的 109 个实验页均有源码入口，其中 71 个打开文件，38 个打开目录。逐页提取渲染后的地址，与对应提交中的 Git 对象类型、路径和硬件说明核对。93 页还直接提供 ZIP；本次实际运行其余 16 页指向的源码。每个例子复制到单独目录，只带该实验中受 Git 跟踪的文件。[109 个入口及逐次运行记录](source-lab-replay-20261211.json)

| 使用环境 | 实跑实验 |
| --- | --- |
| Python 3.12.16 标准库，环境中安装的第三方包为零 | Lab18 MiMo、19 MiMo-V2-Flash、22 宪法式反馈、24 Qwen3、42 Gemini 评测 |
| NumPy 2.5.3 | Lab14 DeepSeek 机制 |
| PyTorch 2.8.0 CPU | Lab31 Kimi Linear、33 Kimi K2、35 Kimi K3、36 Gemma 历史、38 Gemma 3n、40 Gemma 4、45 Llama 监督、46 Llama 路由、47 OLMo 训练、48 OLMo 强化学习 |

换一个干净目录，把相同的例子与检查再做一遍。每轮通过 326 个单元测试，Lab47 的主程序内另有 18 项具名检查，Lab48 另从磁盘重新读取已生成的报告。在两个目录实际写出的 18 份文件逐字节一致，包括 Lab48 保存的队列检查点和校验清单。对照 12 份已入库的历史报告，Lab47 整份文件相同；另外 11 份各只有一个 Python 补丁版本字段从 3.12.10 变为 3.12.16，其余 JSON 内容精确一致。[两轮输出及历史报告的逐项比较](source-lab-compare-20261211.json)

- **缓存预算。** Lab14 给一个请求取 61 层、131,072 个位置，每个位置保存 512 个潜变量和 64 个旋转位置分量。每个数两字节，合计 9,210,691,584 字节，即 8.578125 GiB。程序在 CPU 上计算这笔预算，另用小矩阵核验缓存计算顺序。[Lab14 程序](../../labs/14-deepseek-mechanisms/mechanisms.py)
- **分块与续算。** Lab31 中六个位置、键宽 2、值宽 3。分块和逐步算法的最大输出差约为 $4.44\times10^{-16}$。在中途保存状态并继续，输出与末状态的最大差都为 0。[Lab31 入口](../../labs/31-kimi-linear/run_lab.py)
- **从保存结果重新核对。** Lab48 的独立脚本从刚写入磁盘的报告读回 10 个有效目标，复算损失为 −0.06795，并核对两批各两条记录的队列次序。这次只运行原创小数组、固定输入和条件预算。[Lab48 复核入口](../../labs/48-olmo-rl/verify_saved.py)

复现时为实验准备两个 Python 3.12 环境。一个保持空环境，另一个安装 NumPy 2.5.3 和 PyTorch 2.8.0 CPU 版。两次运行分别传入新工作目录，第二次用 `--report` 指向另一份回执；再将两个回执、两个工作目录交给比较脚本。依赖仅用于本地运行，原包和权重未随本次提交分发。[运行程序](source-lab-replay.py) · [比较程序](source-lab-compare.py) · [PyTorch 历史版本安装说明](https://pytorch.org/get-started/previous-versions/)

维护者可从仓库根目录重放。先生成这一版本的普通生产站，使 `docs/.vitepress/dist` 与已记录的下载清单相配。下面假设两个解释器分别位于 `.venv-cpu`、`.venv-plain`，并把两轮回执也写到临时目录。

```powershell
$cpu = '.venv-cpu/Scripts/python.exe'
$plain = '.venv-plain/Scripts/python.exe'
$review = 'research/first-edition-review'
python "$review/source-lab-replay.py" $cpu $plain tmp/source-run-a --report tmp/source-a.json
python "$review/source-lab-replay.py" $cpu $plain tmp/source-run-b --report tmp/source-b.json
python "$review/source-lab-compare.py" tmp/source-a.json tmp/source-b.json tmp/source-run-a tmp/source-run-b --report tmp/source-comparison.json
```
