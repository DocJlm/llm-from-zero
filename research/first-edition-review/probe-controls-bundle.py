"""Package the readout checker and the numerical evidence without any treebank text or weights."""
from pathlib import Path
from part16_reader_archive import ROOT,pack


if __name__=="__main__":
    paths=["LICENSE.md","THIRD_PARTY_NOTICES.md","research/reading/probe-controls-20261211.py",
           "research/reading/probe-controls-20261211.json","research/manifests/probe-controls-20261211.json"]
    pack("probe-controls",ROOT/"docs/public/labs/probe-controls/probe-controls.zip",[ROOT/p for p in paths],
         "词类型控制任务的查表实验\n\n在包根目录用装有 NumPy、PyTorch 的 Python 环境执行：\n"
         "python -B -X utf8 research/reading/probe-controls-20261211.py --fetch --report my-results.json\n"
         "首次从清单中的固定地址取得作者标签代码和三份 CoNLL-U，约 18 MB。再次使用本地输入可省略 --fetch。\n"
         "将 my-results.json 的 linguistic 和 control 两项与 research/reading/probe-controls-20261211.json 比较。\n"
         "实测 NumPy 2.5.3、PyTorch 2.8.0+cpu。包内只有本书程序、计数和来源清单，无原语料、表示或模型权重。\n"
         "原作者代码为 Apache-2.0；UD English EWT 的标注和数据库权利为 CC BY-SA 4.0，原文另有权利人。\n",
         Path(__file__).with_name("probe-controls-bundle.json"))
