"""Pack a standard-library recount of CPU time and sampled working sets. No checkpoints."""
from pathlib import Path
import json
from part16_reader_archive import pack

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / "labs/110-diffusion-transformer"
DATA = HERE / "part16-lab110"
PUBLIC = ROOT / "docs/public/labs/dit-resume"
GUIDE = """Lab110 · 同样 24 个样本，整批和分批各花多久？

进入同时含有 labs 和 research 的目录。用 Python 3.12 标准库复算，无需联网、安装训练框架或加载模型。

python -B -S -X utf8 labs/110-diffusion-transformer/d_read_windows.py
python -B -S -X utf8 labs/110-diffusion-transformer/d_read_windows.py --model AE --csv my-windows.csv

两条命令都检查全部 96 个窗口，输出所选网络的两种分批。第二条额外写出所有窗口，请用尚不存在的文件名。已有表在 research/first-edition-review/part16-lab110/d05-summary/windows.csv。

从同目录的 d05-v2/D05-D64-L4-P2--B-cpu-full--fp32/repeat-1 开始。rank0.jsonl 前十行是热身，余下五十行每行记录一次成功更新。把这五十行的 valid 相加，再除以 timings.json 里 measured.wall_ns 换算成的秒数。每条记录里的 micro 是一次前向送入的样本数。累积时每 12 次微批更新一次参数，同一批的 24 个样本只数一遍。每个网络的每种分法独立开三次进程，median_samples_per_second 取三次吞吐量按大小排序后居中的那个值。

measured_sample_peak_bytes 只在第 11 到 60 次更新结束处，对训练进程的工作集取最大值。rank_peak_bytes 来自操作系统报告的进程历史峰值，取到保存检查点之后的最后一次查询为止。combined_sample_peak_bytes 是采样时协调、启动和训练进程的工作集之和的最大值，可能重复计算共享页。三者的时间范围与计数对象不同。除以 1048576 得 MiB。lower_bytes 按张量形状计算，不包含中间激活和运行环境。

seconds 是五十次更新的整段计时。它包含准备输入、训练、日志、资源采样及容量检查。validation_seconds 只计窗口后的固定诊断前向等操作，save_seconds 计发布检查点，不包含随后重读验证。冷启动、热身和这些额外操作都不在 seconds 里。

本包只做原记录复算。清单中提到的运行身份、模型检查点及其提交文件留在完整仓库，不随包分发。独立复核还会从种子重建输入、核对断点并读回全部检查点。这里没有重新计时，也没有测模型质量、GPU 或多机训练。
"""


if __name__ == "__main__":
    summary = DATA / "d05-summary"
    jobs = json.loads((summary/"audit.json").read_bytes())["jobs"]
    assert len(jobs) == 32
    files = [ROOT/"LICENSE.md", ROOT/"THIRD_PARTY_NOTICES.md", summary/"windows.csv", summary/"audit.json"]
    files.extend(LAB/f for f in ("d_read_windows.py", "d-plan-v1.json", "d-resources-v1.json"))
    for name in jobs:
        folder = DATA / "d05-v2" / name
        files.extend(folder/f for f in ("manifest.json", "plan.json", "result.json", "resources.json"))
        for i in (1, 2, 3):
            files.extend(folder/f"repeat-{i}"/f for f in ("rank0.jsonl", "resources.json", "timings.json"))
    assert len(files) == len(set(files)) == 423
    pack("dit-profile", PUBLIC/"dit-profile.zip", files, GUIDE, HERE/"part16-lab110-profile-bundle.json")
