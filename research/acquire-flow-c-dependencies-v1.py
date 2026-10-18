"""Acquire selected tokenizer assets and metric source, never model weight bodies."""
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/multimodal-flow/c-dependencies-v1"
OUT = ROOT / "research/manifests/multimodal-flow-c-dependencies-v1.json"


def main():
    assert not BASE.exists() and not OUT.exists()
    BASE.mkdir(parents=True)
    report = {"started_at": datetime.now(timezone.utc).isoformat(), "files": [], "models": [], "complete": False,
              "scope": "tokenizer assets and metric source only; acquisition is not reading", "weights_or_image_datasets_downloaded": 0}
    def save(name, raw, url):
        p = BASE / name
        assert not p.exists()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(raw)
        item = {"path": p.relative_to(ROOT).as_posix(), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                "url": url, "reading_state": "acquired_not_read"}
        report["files"].append(item)
        print(json.dumps({"file": name, "bytes": len(raw)}), flush=True)
        return raw
    def get(url, name):
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "llm-from-zero-source-research/1.0"}), timeout=40) as response:
            raw = response.read(5*1024*1024+1)
        assert len(raw) <= 5*1024*1024
        return save(name, raw, url)
    try:
        for short, repo in (("clip-tokenizer", "openai/clip-vit-large-patch14"), ("t5-tokenizer", "google/t5-v1_1-xxl")):
            meta = json.loads(get(f"https://huggingface.co/api/models/{repo}?blobs=true", short+"/api.json"))
            rev = meta["sha"]
            selected = [x for x in meta["siblings"] if x["rfilename"] in ("README.md", "LICENSE", "LICENSE.md", "tokenizer_config.json", "special_tokens_map.json", "tokenizer.json", "vocab.json", "merges.txt", "spiece.model")]
            report["models"].append({"repo": repo, "revision": rev, "selected_paths": [x["rfilename"] for x in selected], "weight_content_downloaded": False})
            for item in selected:
                name = item["rfilename"]
                assert item["size"] <= 5*1024*1024
                raw = get(f"https://huggingface.co/{repo}/resolve/{rev}/{name}", short+"/"+name)
                assert len(raw) == item["size"]
                if "lfs" in item:
                    assert hashlib.sha256(raw).hexdigest() == item["lfs"]["sha256"]
        meta = json.loads(get("https://pypi.org/pypi/tensorflow-gan/2.0.0/json", "tfgan-pypi.json"))
        wheel = next(x for x in meta["urls"] if x["filename"].endswith(".whl"))
        raw = get(wheel["url"], wheel["filename"])
        assert hashlib.sha256(raw).hexdigest() == wheel["digests"]["sha256"]
        archive = zipfile.ZipFile(io.BytesIO(raw))
        for name in archive.namelist():
            if name.endswith(("python/eval/classifier_metrics.py", ".dist-info/LICENSE", ".dist-info/METADATA")):
                save("tfgan/"+name, archive.read(name), wheel["url"]+"#"+name)
        report["complete"] = True
    finally:
        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf8", newline="\n")
        print(json.dumps({"complete": report["complete"], "files": len(report["files"])}), flush=True)


if __name__ == "__main__":
    main()
