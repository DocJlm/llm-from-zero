"""Pack the reader's offline KV page exercise, original computation and source identifiers."""
from pathlib import Path
from part16_reader_archive import ROOT, pack

if __name__=="__main__":
    lab=ROOT/"labs/196-lookahead-kv"
    files=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",lab/"README.md",lab/"replay_pages.py",lab/"trace.json",
           ROOT/"research/reading/minimax-m4-pages-20261211.py",ROOT/"research/manifests/minimax-m4-storage-20261211.json"]
    pack("lookahead-kv",ROOT/"docs/public/labs/lookahead-kv/lookahead-kv.zip",files,
         "从包根目录运行 python -B -I -S labs/196-lookahead-kv/replay_pages.py。\n",
         Path(__file__).with_name("m4-cache-bundle.json"))
