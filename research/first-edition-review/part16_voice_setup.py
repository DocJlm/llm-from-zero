"""Install the locked frontend dependencies in the caller's Kokoro Python environment."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from part16_voice_assets import prepare

HERE=Path(__file__).resolve().parent


def setup(assets):
    spec=prepare(assets)
    records=json.loads((HERE/"part16-voice-record/frontend-install.json").read_bytes())["artifacts"]
    constraints=[r["package"]+"=="+r["version"] for r in records if not r["source"].startswith("verified asset:")]
    deps=json.loads((HERE.parents[1]/"labs/106-speech-generation/frontend-assets-v1.json").read_bytes())["package_candidates"]
    files=[assets/r["name"] for r in spec["files"]]
    archives={pkg:next(p for p in files if p.name.startswith(pkg+"-") and p.suffix==".zip") for pkg in ("kokoro","misaki")}
    model=next(p for p in files if p.name.startswith("en_core_web_sm-") and p.suffix==".whl")
    with tempfile.TemporaryDirectory(prefix="lab106-requirements-") as tmp:
        path=Path(tmp)/"constraints.txt"
        path.write_text("\n".join(constraints)+"\n",encoding="utf8")
        cmd=[sys.executable,"-m","pip","install","--constraint",str(path),
             "kokoro @ "+archives["kokoro"].resolve().as_uri(),"misaki[en,zh] @ "+archives["misaki"].resolve().as_uri(),
             str(model),"torch==2.9.1","transformers==4.57.3","numpy==2.3.5",
             *[r["package"]+"=="+r["version"] for r in deps]]
        subprocess.run(cmd,check=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--assets",type=Path,required=True)
    setup(p.parse_args().assets)
