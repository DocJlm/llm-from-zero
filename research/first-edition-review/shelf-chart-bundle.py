"""Package the shelf reader, its original pixel inputs and measured answers."""
from pathlib import Path
from part16_reader_archive import ROOT, pack

if __name__=="__main__":
    lab=ROOT/"labs/192-chart-evidence"
    paths=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md"]
    paths.extend(lab/name for name in ("README.md","design.json","make_charts.py","read_chart.py","results.json"))
    paths.extend(sorted((lab/"charts").glob("*.png")))
    pack("shelf-chart",ROOT/"docs/public/labs/shelf-chart/shelf-chart.zip",paths,
         "进入 labs/192-chart-evidence，按 README.md 打开图像、读取像素并复算。\n",
         Path(__file__).with_name("shelf-chart-bundle.json"))
