"""Read the literal default named in the fixed DPO configuration, without weights."""
import hashlib
import json
from pathlib import Path
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
COMMIT = "f8b8c0f49dc92a430bae41585f9d467d3618fe2f"
NAME = "config/model/blank_model_fp32.yaml"
url = f"https://raw.githubusercontent.com/eric-mitchell/direct-preference-optimization/{COMMIT}/{NAME}"
request = urllib.request.Request(url, headers={"User-Agent": "research-reading"})
record = {"date": "2026-09-20", "commit": COMMIT, "upstream_path": NAME, "url": url}
try:
    payload = urllib.request.urlopen(request, timeout=40).read()
except urllib.error.HTTPError as error:
    record.update(status="unavailable", http_status=error.code)
else:
    path = ROOT / ".references/preference-primary/direct-preference-optimization" / NAME
    with path.open("xb") as handle:
        handle.write(payload)
    record.update(status="acquired_not_read", path=path.relative_to(ROOT).as_posix(),
                  bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest())
with (ROOT / "research/manifests/preference-primary-extra-config.json").open("x", encoding="utf-8") as handle:
    json.dump(record, handle, ensure_ascii=False, indent=2)
print(json.dumps(record))
