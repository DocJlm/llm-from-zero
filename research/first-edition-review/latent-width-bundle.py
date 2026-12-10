"""Build the offline standard-library exercise for the Nemotron chapter."""
from pathlib import Path
from part16_reader_archive import ROOT, pack

if __name__ == "__main__":
    source = ROOT / "labs/179-strip-block-search/latent_routes.py"
    pack("latent-width", ROOT / "docs/public/labs/latent-width/latent-width.zip",
         [source, ROOT / "LICENSE.md", ROOT / "THIRD_PARTY_NOTICES.md"],
         "在包根目录运行 python -I -S -B labs/179-strip-block-search/latent_routes.py\n"
         "将第三个数与第一个数比较，观察专家编号。再只改第四个数，比较共享支路的输出。\n",
         Path(__file__).with_suffix(".json"))
