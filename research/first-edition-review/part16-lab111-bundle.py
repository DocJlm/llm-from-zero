"""Export a small flow exercise. Historical reports stay in the full repository."""
from pathlib import Path
import json
import subprocess
import sys

from part16_reader_archive import pack

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / "labs/111-flow-matching"
STORY = ROOT / "docs/.vitepress/theme/data/flow-cancellation.json"
GUIDE = """Lab111 · 走得更准，离原目标却更远

从同时含有 labs 和 docs 的目录开始。用 Python 3.10 或更新版本的标准库。无需联网，不训练模型。

python -B -X utf8 labs/111-flow-matching/a_playground.py pair
python -B -X utf8 labs/111-flow-matching/a_playground.py budget --nfe 16
python -B -X utf8 labs/111-flow-matching/a_playground.py gaussian --method euler --start 1 --mean 2 --bias 0.2 --nfe 5
python -B -X utf8 labs/111-flow-matching/a_playground.py gaussian --method euler --start 1 --mean 2 --bias 0.2 --nfe 64

第一条计算四个坐标的位置、速度和下一步。第二条给三种方法每种 16 次速度计算机会。后两条只看一个坐标。先找 numerical_endpoint，再找 solver_error_vector 和 endpoint_error_vector。给定的速度偏差是 +0.2，造成终点偏移约 +0.24929。起点为 1 时，五步的求解误差碰巧抵消了大部分终点偏移。换成 --start -1，再运行后两条，注意求解误差的符号。

python -B -X utf8 labs/111-flow-matching/a_cancellation.py

最后一条重算九个起点、五种步数共 45 种情况，核对两种独立算法，输出可与 docs/.vitepress/theme/data/flow-cancellation.json 对读。脚本中 centered 坐标等于 x 减去 2t。分数算法从斜率 1 和截距 0 开始，按每步的线性关系更新斜率与截距，末尾再加回 2。对照算法直接对原坐标调用速度函数。解析偏移以浮点数计算，换平台时末位舍入可能不同。

本包覆盖第 8.1 至 8.4 节的数值操作和额外的误差对照。第 8.5 节的历史报告和只读入口留在完整仓库。输出中的人为偏差用于演示，没有估计任何已训练模型的误差。
"""


if __name__ == "__main__":
    script = LAB/"a_cancellation.py"
    result = json.loads(subprocess.check_output([sys.executable,"-B","-S","-X","utf8",str(script)]))
    assert len(result["cases"]) == 45 and result["checked_calls"] == 873
    STORY.write_bytes((json.dumps(result,indent=2,allow_nan=False)+"\n").encode())
    files = [ROOT/"LICENSE.md", ROOT/"THIRD_PARTY_NOTICES.md", LAB/"a_playground.py", script, STORY]
    pack("flow-errors", ROOT/"docs/public/labs/flow-errors/flow-errors.zip", files, GUIDE, HERE/"part16-lab111-bundle.json")
