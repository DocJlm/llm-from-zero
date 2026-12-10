"""Package the fixed data, real CPU runs and offline scalar checker."""
from pathlib import Path
from part16_reader_archive import ROOT, pack

if __name__=="__main__":
    lab=ROOT/"labs/193-microbatch-reduction"
    paths=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md"]
    paths.extend(lab/name for name in ("README.md","plan.json","results.json","inspect_run.py","run_pipeline.py"))
    pack("microbatch-reduction",ROOT/"docs/public/labs/microbatch-reduction/microbatch-reduction.zip",paths,
         "进入 labs/193-microbatch-reduction，先按 README.md 用标准库核对结果。\n",
         Path(__file__).with_name("microbatch-bundle.json"))
