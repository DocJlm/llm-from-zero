from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/reading/adaptation-editor-review-freeze.json"
PRODUCTS = ["research/reading/adaptation-editor-review-independent.md",
            "research/reading/adaptation-editor-review-checks.json",
            "research/adaptation-editor-review-check.py",
            "research/adaptation-editor-review-freeze.py"]
SOURCES = ["research/reading/adaptation-drafts/lora-low-rank-updates.md",
           "research/reading/adaptation-drafts/qlora-quantized-base.md",
           "research/reading/adaptation-primary-qlora.md",
           ".references/adaptation-primary/lora-v2/page-004.txt",
           ".references/adaptation-primary/lora-v2/page-004.png",
           ".references/adaptation-primary/bitsandbytes-foundation/bitsandbytes/bitsandbytes/functional.py",
           ".references/adaptation-primary/bitsandbytes-foundation/bitsandbytes/bitsandbytes/autograd/_functions.py",
           ".references/adaptation-primary/microsoft/LoRA/loralib/layers.py"]
SOURCES += [f".references/adaptation-primary/qlora-v1/page-{i:03}.txt" for i in [4,5,8,9,10,15,24]]
SOURCES += [f".references/adaptation-primary/qlora-v1/page-{i:03}.png" for i in [8,10,24]]


def identity(relative):
    data = (ROOT / relative).read_bytes()
    return {"path": relative, "bytes": len(data), "sha256": sha256(data).hexdigest()}


if __name__ == "__main__":
    if sys.argv[1:] == ["--verify"]:
        report = json.loads(OUT.read_text(encoding="utf-8"))
        for key in ["products", "sources"]:
            for row in report[key]:
                assert identity(row["path"]) == row, row["path"]
        print(json.dumps({"verified":True,"products":len(report["products"]),"sources":len(report["sources"]),
                          "freeze_sha256":sha256(OUT.read_bytes()).hexdigest()}))
    else:
        assert not sys.argv[1:] and not OUT.exists(), "Use --verify; preserve existing freeze."
        checked = json.loads((ROOT / PRODUCTS[1]).read_text(encoding="utf-8"))
        for row in checked["chapters"]:
            assert identity(row["path"])["sha256"] == row["sha256"], "Reviewed draft changed."
        report={"schema":"adaptation-editor-review-v1","status":"bounded_review_complete_with_wording_suggestions",
                "products":[identity(p) for p in PRODUCTS],"sources":[identity(p) for p in SOURCES],
                "actual_scope":"See independent.md: two full candidates, seven QLoRA TXT pages/three PNG this review, selected code ranges, previously read LoRA p4; hash of a source does not mean full reading.",
                "checks":"22 passed; 3 executed printed Python blocks. No Lab53 suite/335 FD/GPU/website checks."}
        OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({"created":True,"freeze_sha256":sha256(OUT.read_bytes()).hexdigest()}))
