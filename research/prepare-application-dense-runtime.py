"""Resolve official CPU wheel and tokenizer bytes before installing/executing anything."""
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-dense-runtime"
BASE.mkdir(exist_ok=True)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "book-reproducibility-research"})
    with urllib.request.urlopen(req, timeout=40) as response:
        return response.read()


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.append(dict(attrs))


index_url = "https://download.pytorch.org/whl/cpu/torch/"
index_path = BASE / "torch-cpu-index.html"
raw_index = index_path.read_bytes() if index_path.exists() else fetch(index_url)
if not index_path.exists():
    index_path.write_bytes(raw_index)
parser = Links()
parser.feed(raw_index.decode())
wanted = "torch-2.9.1+cpu-cp313-cp313-win_amd64.whl"
matches = [row for row in parser.links if urllib.parse.unquote(
    urllib.parse.urlparse(row.get("href", "")).path).endswith("/" + wanted)]
assert len(matches) == 1, f"Expected one official wheel, found {len(matches)}"
wheel_url = urllib.parse.urljoin(index_url, matches[0]["href"])
assert urllib.parse.urlparse(wheel_url).hostname in {"download.pytorch.org", "download-r2.pytorch.org"}
wheel_hash = urllib.parse.parse_qs(urllib.parse.urlparse(wheel_url).fragment)["sha256"][0]

packages = [("transformers", "4.57.3"), ("tokenizers", "0.22.1"),
            ("huggingface-hub", "0.36.0"), ("safetensors", "0.7.0"), ("numpy", "2.3.5")]
pypi = []
for name, version in packages:
    url = f"https://pypi.org/pypi/{name}/{version}/json"
    raw = fetch(url)
    (BASE / f"pypi-{name}-{version}.json").write_bytes(raw)
    metadata = json.loads(raw)
    pypi.append({"name": name, "version": metadata["info"]["version"], "url": url,
                 "metadata_sha256": hashlib.sha256(raw).hexdigest(),
                 "requires_python": metadata["info"]["requires_python"],
                 "requires_dist": metadata["info"]["requires_dist"],
                 "wheel_count": sum(row["packagetype"] == "bdist_wheel" for row in metadata["urls"])})

source_base = ROOT / ".references/application-dense-sources"
metadata = json.loads((source_base / "bge-model-metadata.json").read_text(encoding="utf-8"))
commit = metadata["sha"]
tree = {row["rfilename"]: row for row in metadata["siblings"]}
tokenizer_files = []
for name in ["tokenizer.json", "vocab.txt"]:
    url = f"https://huggingface.co/BAAI/bge-small-zh-v1.5/resolve/{commit}/{name}"
    target = source_base / "bge-small-zh-v1.5" / name
    assert not target.exists(), "Do not replace a source snapshot"
    raw = fetch(url)
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    assert blob == tree[name]["blobId"] and len(raw) == tree[name]["size"], name
    target.write_bytes(raw)
    tokenizer_files.append({"path": target.relative_to(ROOT).as_posix(), "url": url,
                            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                            "git_blob_sha1": blob, "status": "acquired_not_full_text_read"})

requirements = [f"torch @ {wheel_url}", *[f"{name}=={version}" for name, version in packages],
                "jsonschema==4.26.0", "markdown-it-py==4.2.0", "mdurl==0.1.2"]
(BASE / "requirements-request.txt").write_bytes(("\n".join(requirements) + "\n").encode())
record = {"recorded_utc": datetime.now(timezone.utc).isoformat(),
          "runtime_target": "CPython3.13 Windows x64 CPU; not claimed portable lock",
          "torch_wheel": {"filename": wanted, "url": wheel_url, "sha256": wheel_hash,
                          "index_url": index_url, "index_sha256": hashlib.sha256(raw_index).hexdigest()},
          "pypi": pypi, "tokenizer_files": tokenizer_files, "model_commit": commit,
          "installed": False, "weights_downloaded": False, "model_executed": False}
with (BASE / "preparation-v1.json").open("xb") as stream:
    stream.write((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode())
print(json.dumps({"wheel": wanted, "wheel_sha256": wheel_hash,
                  "packages": [{k:row[k] for k in ["name","version","requires_python","wheel_count"]} for row in pypi],
                  "tokenizer_files": tokenizer_files}, ensure_ascii=False))
