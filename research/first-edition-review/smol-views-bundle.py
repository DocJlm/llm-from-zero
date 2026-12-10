"""Pack the authored scenes, measured processor views, token records and local-only generator."""
from pathlib import Path
from part16_reader_archive import ROOT, pack

if __name__=="__main__":
    lab=ROOT/"labs/195-smolvlm-views"
    paths=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",lab/"README.md",lab/"pixels.json",lab/"inspect_views.py"]
    paths.extend(sorted((lab/"images").glob("*.png")))
    paths.extend(ROOT/"labs/194-card-points"/n for n in ("scene.json","cards.png","empty.png"))
    paths.extend(ROOT/"research/reading"/n for n in (
        "smolvlm-cards-plan-20261210.json","smolvlm-cards-20261210.json","smolvlm-cards-20261210.py"))
    paths.append(ROOT/"research/manifests/part16-smolvlm-256m-instruct.json")
    pack("smolvlm-views",ROOT/"docs/public/labs/smolvlm-views/smolvlm-views.zip",paths,
         "在含 labs 和 research 的包根目录运行 labs/195-smolvlm-views/README.md 中的命令。\n",
         Path(__file__).with_name("smol-views-bundle.json"))
