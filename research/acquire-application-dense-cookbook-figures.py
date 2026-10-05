"""Fill only the seven missing, explicitly referenced figures at the known commit."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
from urllib.parse import quote
import urllib.request

root=Path(__file__).resolve().parents[1]
manifest=json.loads((root/"research/manifests/datawhalechina--llm-cookbook.json").read_text(encoding="utf-8"))
prefix="content/选修-Large Language Models with Semantic Search/images/"
wanted={prefix+f"3-{i}.png" for i in range(1,6)} | {prefix+f"4-{i}.png" for i in range(1,3)}
entries=[row for row in manifest["files"] if row["path"] in wanted]
assert len(entries)==7


def fetch(row):
    relative=row["path"]
    target=root/".references/datawhalechina/llm-cookbook"/relative
    url=f"https://raw.githubusercontent.com/datawhalechina/llm-cookbook/{manifest['commit']}/"+quote(relative,safe="/")
    existed=target.exists()
    if existed:
        raw=target.read_bytes()
    else:
        with urllib.request.urlopen(url,timeout=30) as response:
            raw=response.read()
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    assert len(raw)==row["bytes"] and blob==row["blob_sha"],relative
    detected=("PNG" if raw.startswith(b"\x89PNG") else "JPEG" if raw.startswith(b"\xff\xd8")
              else "WebP" if raw.startswith(b"RIFF") and raw[8:12]==b"WEBP"
              else "GIF" if raw.startswith((b"GIF87a",b"GIF89a")) else "unrecognized")
    if not existed:
        with target.open("xb") as stream:
            stream.write(raw)
    return {"upstream_path":relative,"repository":manifest["repository"],"commit":manifest["commit"],
            "url":url,"path":target.relative_to(root).as_posix(),"bytes":len(raw),
            "sha256":hashlib.sha256(raw).hexdigest(),"git_blob_sha1":blob,"status":"acquired_not_viewed",
            "detected_format":detected,"acquisition":"verified_existing_partial_attempt" if existed else "downloaded",
            "initial_attempt_note":"f1c546 incorrectly assumed .png filenames guarantee PNG bytes; same-commit blob identity remains required."}


with ThreadPoolExecutor(max_workers=4) as pool:
    rows=list(pool.map(fetch,entries))
target=root/".references/application-dense-sources/cookbook-figures-acquisition.json"
with target.open("xb") as stream:
    stream.write((json.dumps(rows,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps([{k:row[k] for k in ["upstream_path","bytes","sha256","detected_format","acquisition"]} for row in rows],ensure_ascii=False))
