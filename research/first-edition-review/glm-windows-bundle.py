"""The programs, frozen plan, data and earlier protocols needed by the three lab pages."""
from pathlib import Path
import sys
from part16_reader_archive import pack
from part17_reader_zip import ROOT,HERE,digest,write,read

lab=ROOT/"labs/126-glm-blank-infilling/short_cpu"
sys.path.insert(0,str(lab))
from read_runs import summary, TRAIN, PAIR, CACHE, PLAN

if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    views=summary()
    path=ROOT/"docs/.vitepress/theme/data/glm-windows.json"
    write(path,views)
    files=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",TRAIN,PAIR,CACHE,PLAN,
           ROOT/"labs/128-chatglm-context-budget/cache_steps.py"]
    files.extend(lab/s for s in ("infilling.py","short_train.py","two_replicas.py","verify_plan.py","read_runs.py"))
    files.extend(ROOT/"labs"/name/"RESEARCH-DESIGN-V1.md" for name in read(PLAN)["design_sha256"])
    start="""解压后进入 glm-windows，其中有 labs 和 research 两个目录。

第一步只读保存的实验。使用 Python 3.10 或以上版本的标准库，无须安装 PyTorch。
python -B -I -S labs/126-glm-blank-infilling/short_cpu/read_runs.py --seed 17 --window 1

第一行列出两端的有效目标数。第二行展示错误可见规则下四层输出对未来位置的反应。下面三行依次是原条件、只缩输入梯度、只调输入步长。每行四个数为词表梯度范数、裁后范数、词表变化范数和全局裁剪系数。最后给出四组小型解码的编号。
plan.json 内是原创短句、缺口和顺序。按 UTF-8 字节、从零开始编号，不含首尾标记。每四段合成一个更新窗口。重建输入计划时，从解压根目录用 Python 3.13.7 运行 labs/126-glm-blank-infilling/short_cpu/verify_plan.py。

第二步可实际运行。以下三条命令相互独立，分别指定未使用的文件名。只用 CPU，不联网下载模型或数据。
python -B -X utf8 labs/126-glm-blank-infilling/short_cpu/short_train.py --out my-train.json
python -B -X utf8 labs/128-chatglm-context-budget/cache_steps.py --out my-cache.json
python -B -X utf8 labs/126-glm-blank-infilling/short_cpu/two_replicas.py --out my-pair.json

保存结果的 Python 为 3.13.7。训练和缓存使用 PyTorch 2.9.1+cpu 与 NumPy 2.3.5。训练会在临时目录保存十五个中途状态，另起进程逐一恢复并校对，完成后仅保留报告。双进程对照单独使用支持 Gloo 的 PyTorch 2.7.1+cpu 与 NumPy 1.26.4。已有合适环境时可分开运行。不同软件与设备的浮点结果可能不同。
python -B -I -S labs/126-glm-blank-infilling/short_cpu/read_runs.py --train my-train.json --cache my-cache.json --pair my-pair.json --seed 29 --window 8
只重跑一项时只传入对应的参数，其余读取包内记录。此命令检查计数、份额和数值关系。训练程序在同一环境内对照连续运行和断点恢复。

三份 RESEARCH-DESIGN-V1.md 保留原方案及当时的状态。本包只实现其中的小规模检查，缓存部分为自写的两层模型。没有运行完整语料训练、原版 GLM 模型、GPU 或在线服务。未收录上游代码、权重、数据和软件依赖。
"""
    pack("glm-windows",ROOT/"docs/public/labs/glm-windows/glm-windows.zip",files,start,Path(__file__).with_suffix(".json"))
    write(HERE/"glm-windows-data.json",dict(view=digest(path),reader=digest(lab/"read_runs.py"),
          sources={p.name:digest(p) for p in (TRAIN,PAIR,CACHE)},plan=digest(PLAN)))
