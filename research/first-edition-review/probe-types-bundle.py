"""New supplement. Keep the original probe-controls download byte-for-byte intact."""
from pathlib import Path
from part16_reader_archive import ROOT,pack

NAME="probe-types"
if __name__=="__main__":
    paths=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",ROOT/"research/manifests/probe-controls-20261211.json"]
    paths.extend(ROOT/"research/reading"/f"{s}-20261211.{ext}" for s in ("probe-controls","probe-types") for ext in ("py","json"))
    start="""按位置计分，还是每个词形一票

解压进入含 research 的目录。可先直接阅读 research/reading/probe-types-20261211.json。
truth 是真实词性，control 是按种子 17、29 固定的控制标签。dev 和 test 分开保存。all 包含全部位置，seen 与 unseen 按训练中是否出现分组。seen 另分为训练中只出现一种真实词性和出现多种词性的两组。
position_acc 统计答对位置占比。type_acc 先求每个词形自己的答对占比，再给每个词形同一份权重。perfect_types 只计所有位置都答对的词形，不能直接拿它除以 types 作为真实词性的 type_acc。

要从原件重算，在装有 PyTorch 与 NumPy 的 Python 环境运行。固定记录使用 PyTorch 2.8.0+cpu 与 NumPy 2.5.3。
python -B -X utf8 research/reading/probe-types-20261211.py --fetch --out fresh.json
python -B -X utf8 research/reading/probe-types-20261211.py --out offline.json

第一条命令缺文件时从清单获取三份 EWT 标注和一份作者代码，约 18 MB。按字节和 SHA-256 核对后载入所需的词性控制类。第二条只读缓存。两次输出都需要新文件名。旧版标签映射、分组命中数和总数必须对上才能写出结果。
参考 https://github.com/john-hewitt/control-tasks/tree/be70d7f42324797dcf2bb5360a94d8e64100fea8
语料 https://github.com/UniversalDependencies/UD_English-EWT/tree/4c89b5833a70aa5ed3a00bad2f23f57992cc7df8
作者代码为 Apache 2.0，EWT 标注和数据库权利按 CC BY-SA 4.0，原文另有权利人。包内只含本书复算程序、数值摘要、来源清单和许可说明。
"""
    pack(NAME,ROOT/f"docs/public/labs/{NAME}/{NAME}.zip",paths,start,Path(__file__).with_suffix(".json"))
