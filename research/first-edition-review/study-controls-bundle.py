"""Build a small view of measured results and a reader archive with both complete prediction files."""
import json
from pathlib import Path
from runpy import run_path
import sys
from part16_reader_archive import ROOT,pack

LABS = ROOT/"labs"
AUDIO = ROOT/"docs/public/labs/study-controls"
VIEW = ROOT/"docs/.vitepress/theme/data/study-controls.json"
FIRST = LABS/"32-training-upgrade"
F = LABS/"41-architecture-scaling/forecast"
R = LABS/"191-answer-routing"
W = LABS/"104-audio-inputs/overlap.py"


def charts():
    forecast = run_path(str(F/"forecast.py"))
    forecast["verify"](F/"predicted.json",F/"observed.json")
    read = forecast["read"]
    pred,obs = read(F/"predicted.json"),read(F/"observed.json")
    series = []
    for row,end in zip(pred["runs"],obs["runs"],strict=True):
        ev = end["final"]["evaluations"][1:]
        assert [e["step"] for e in ev]==list(range(16,129,16))
        assert all(e["development"]["unk_targets"]==54 for e in ev)
        series.append(dict(seeds=row["prefix"]["seeds"],measurements=[e["development"]["mean_nll"] for e in ev],
                           estimates={k:v["predicted"] for k,v in row["estimates"].items()}))
    clips = run_path(str(W))["measure"](AUDIO)
    sys.path.insert(0,str(R))
    routes = run_path(str(R/"missing_scores.py"))
    assert routes["ten"]("ABJ")["histogram"] == [1,21,63,35]
    return dict(series=series,mae=obs["mae"],clips=clips,assignments=routes["saved"]())


if __name__=="__main__":
    result = charts()
    VIEW.write_bytes((json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode())
    members=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",VIEW,W]
    members += [FIRST/k for k in ["training_upgrade.py","configs/context32.json","data/notes-development.jsonl"]]
    members += [F/k for k in ["forecast.py","plan.json","DESIGN.md","predicted.json","observed.json"]]
    members += [R/k for k in ["route.py","missing_scores.py","rows.json","plan.json"]]
    members += [AUDIO/(key+".wav") for key in "ABC"]
    instructions = """本实验包使用书内小模型、学习笔记和原创双声道提示音。打开解压后的 study-controls 目录，确认能看到 labs，再在这里运行命令。前三组只需 Python 3.10 或更高版本的标准库。

一、听音与时间位置
python -B -S -X utf8 labs/104-audio-inputs/overlap.py
打开 docs/public/labs/study-controls 里的 A、B、C 三个 WAV。每个声道按 10 毫秒分段，查哪些段内至少有一个非零样本。所有起止点都落在分段边界。ms 是重合毫秒，frames 是同时活跃的这些分段覆盖的采样帧数。不能把这条零值规则直接用于人声检测。
要从公式重建文件，给命令加 --make new-tones，指定一个尚不存在的文件夹。

二、三道题走长路
python -B -S -X utf8 labs/191-answer-routing/missing_scores.py --long ABC
把 ABC 改为 ABJ，或换成 A 到 J 之间任意三个不同的大写字母。例子规定 A 到 G 都答对，先只看各题实际选择的分支。all_short 和 all_long 是收起这条规定后，若所有题都交给同一个分支，它可能答对的最少和最多题数。
python -B -S -X utf8 labs/191-answer-routing/missing_scores.py --saved
保存的 392 个开发目标都有两份真实预测。先只留实际分到的一路，再从另一半恢复完整计数。8 和 32 分别是上下文上限。原始分数表可运行同目录的 route.py 重算。

三、先做预测，再查误差
python -B -S -X utf8 labs/41-architecture-scaling/forecast/forecast.py check labs/41-architecture-scaling/forecast
核对原有结果中的预测与观测绑定，重算每个公式、误差和五组的平均绝对误差。完整计划在同目录 DESIGN.md。预测、观测和脚本三个文件彼此有关，保留原件。

可选的 CPU 训练
在已有 CPU 版 PyTorch 的独立环境中执行下面的两条命令。本次训练用 Python 3.13.7 与 torch 2.9.1+cpu。原 Lab32 的训练文件在包内。使用 CPU 和 float32，不下载权重或语料，不启用网络服务。
python -B -X utf8 labs/41-architecture-scaling/forecast/forecast.py predict my-run
先阅读 my-run/predicted.json，另存一份副本。确定要检验这份预测时再运行下一步。
python -B -X utf8 labs/41-architecture-scaling/forecast/forecast.py score my-run
程序重新执行每一组的前 64 步。运行条件、历史、评估和权重摘要都相同才会从内存恢复，运行到 128 步。两次请用同一环境与设备。跨平台或版本不保证得到相同浮点值。要另做一次，换新目录，不要覆盖旧结果。
"""
    pack("study-controls",AUDIO/"study-controls.zip",members,instructions,Path(__file__).with_suffix(".json"))
