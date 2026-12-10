"""Package the original images, point lists and independent scoring program."""
from pathlib import Path
from part16_reader_archive import ROOT, pack

if __name__ == "__main__":
    lab = ROOT / "labs/194-card-points"
    files = [ROOT/"LICENSE.md", ROOT/"THIRD_PARTY_NOTICES.md"]
    files.extend(lab/name for name in ("README.md","scene.json","cards.png","empty.png","results.json","score_cards.py"))
    pack("card-points", ROOT/"docs/public/labs/card-points/card-points.zip", files,
         "进入 labs/194-card-points，打开 README.md 并运行 score_cards.py。\n",
         Path(__file__).with_name("card-points-bundle.json"))
