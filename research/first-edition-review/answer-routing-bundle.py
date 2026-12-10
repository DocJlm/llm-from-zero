"""Make the stand-alone reader package using frozen predictions from the two original checkpoints."""
from pathlib import Path

from part16_reader_archive import ROOT, pack

NAME="answer-routing"
LAB=ROOT/"labs/191-answer-routing"
HERE=Path(__file__).resolve().parent
START="""先进入 labs/191-answer-routing，按 README.md 运行 route.py。
rows.json 是已保存的真实 CPU 前向记录；默认重算四种路由只用标准库。
若要重新生成 rows，请按 README.md 另取第七编训练包和其 CPU 依赖。
"""

if __name__=="__main__":
    paths=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md"]
    paths.extend(LAB/name for name in ("README.md","route.py","rebuild.py","rows.json","plan.json"))
    pack(NAME,ROOT/"docs/public/labs"/NAME/(NAME+".zip"),paths,START,HERE/"answer-routing-bundle.json")
