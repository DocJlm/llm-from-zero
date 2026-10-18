"""Acquire small public C source/metadata files only; never model/dataset bodies."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/multimodal-flow/c-sources-v1"
OUT = ROOT / "research/manifests/multimodal-flow-c-sources-v1.json"


def main():
    assert not OUT.exists() and not BASE.exists()
    BASE.mkdir(parents=True)
    report = {"started_at": datetime.now(timezone.utc).isoformat(), "scope": "small public source and metadata acquisition only",
              "files": [], "unavailable": [], "model_or_dataset_downloads": 0, "reading_credit": False, "complete": False}
    def get(url, name, optional=False):
        p = BASE / name
        assert not p.exists()
        p.parent.mkdir(parents=True, exist_ok=True)
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "llm-from-zero-source-research/1.0"})
            with urllib.request.urlopen(request, timeout=40) as response:
                raw = response.read(4*1024*1024+1)
                assert len(raw) <= 4*1024*1024, "unexpected large response"
                status, final_url = response.status, response.url
            raw.decode("utf8")
            p.write_bytes(raw)
            report["files"].append({"path": p.relative_to(ROOT).as_posix(), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                                    "url": url, "final_url": final_url, "http_status": status, "lines": len(raw.decode("utf8").splitlines()),
                                    "reading_state": "acquired_not_read"})
            print(json.dumps({"file": name, "bytes": len(raw)}), flush=True)
            return raw
        except urllib.error.HTTPError as exc:
            report["unavailable"].append({"url": url, "status": exc.code, "path_not_written": name, "optional": optional})
            print(json.dumps({"unavailable": name, "status": exc.code}), flush=True)
            if not optional:
                raise
            return None
    try:
        sd3 = "883b836841679d8791a5e346c861dd914fbb618d"
        rf = "5a1fd4dd3ea7db764ce370a84ce35f9c8b15fde6"
        report["sd3_code_commit"], report["rf_code_commit"] = sd3, rf
        get(f"https://raw.githubusercontent.com/Stability-AI/sd3-ref/{sd3}/other_impls.py", "sd3-ref/other_impls.py")
        for name in ("run_lib_rectified_flow.py", "evaluation.py", "datasets.py", "utils.py", "models/utils.py", "models/ncsnpp.py", "models/ema.py"):
            get(f"https://raw.githubusercontent.com/gnobitab/RectifiedFlow/{rf}/ImageGeneration/{name}", "rf/"+name, optional=True)
        model = "stabilityai/stable-diffusion-3-medium"
        meta = json.loads(get(f"https://huggingface.co/api/models/{model}?blobs=true", "sd3-model-api.json"))
        revision = meta["sha"]
        report["sd3_weight_repo_revision"] = revision
        for name in ("README.md", "LICENSE", "text_encoders/README.md"):
            get(f"https://huggingface.co/{model}/raw/{revision}/{name}", "sd3-model/"+name, optional=True)
        get("https://huggingface.co/docs/transformers/v4.46.3/en/main_classes/tokenizer", "transformers-tokenizer-doc.html", optional=True)
        report["complete"] = True
    finally:
        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf8", newline="\n")
        print(json.dumps({"complete": report["complete"], "files": len(report["files"]), "unavailable": report["unavailable"]}), flush=True)


if __name__ == "__main__":
    main()
