"""Build the reader's offline copy of the fixed update and the optional memory observer."""
from pathlib import Path
from part16_reader_archive import ROOT,pack


if __name__=="__main__":
    lab=ROOT/"labs/72-data-parallel-training"
    history=lab/"results/reference-linux-v1"
    files=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",lab/"MEMORY_PROBE.md",lab/"memory_probe.py",
           lab/"model.py",lab/"config.json",history/"reference-A_unequal_targets.json",history/"reference-B_empty_rank.json"]
    pack("update-memory",ROOT/"docs/public/labs/update-memory/update-memory.zip",files,
         "先读 labs/72-data-parallel-training/MEMORY_PROBE.md。在包根目录用已安装 PyTorch 的 Python 环境运行：\n"
         "python -B -X utf8 labs/72-data-parallel-training/memory_probe.py --optimizer adamw\n",
         Path(__file__).with_name("update-memory-bundle.json"))
