"""Check the weekday and direct relative targets in a pinned set of HTTP examples."""
import datetime
import hashlib
import json
from pathlib import Path
import re

root = Path(".references/datawhalechina/easy-vibe")
manifest = json.loads(Path("research/manifests/datawhalechina--easy-vibe.json").read_bytes())
files = {f["path"]:f for f in manifest["files"]}
out = []
for lang in ("en", "fr-fr", "de-de", "ja-jp", "ko-kr"):
    path = f"docs/{lang}/appendix/1-computer-fundamentals/computer-networks.md"
    raw = (root/path).read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    assert blob == files[path]["blob_sha"]
    dates, targets = [], []
    for n, line in enumerate(raw.decode("utf8").splitlines(),1):
        if m := re.match(r"Date: (\w+), (\d+) May (\d{4}) ", line):
            dt = datetime.date(int(m[3]), 5, int(m[2]))
            dates.append(dict(line=n, date=dt.isoformat(), shown=m[1],
                              expected="Mon Tue Wed Thu Fri Sat Sun".split()[dt.weekday()]))
        for link in re.findall(r"\]\((\./[-a-z0-9]+\.md)\)",line):
            candidate = (Path(path).parent / link).as_posix()
            targets.append(dict(line=n,target=link,direct_file_in_manifest=candidate in files))
    assert len(dates)==1 and len(targets)==4
    out.append(dict(path=path,blob=blob,dates=dates,links=targets))
report=dict(commit=manifest["commit"], rows=out,
            scope="仅看示例日期与四处相对文件名。未检查线上重定向、构建重写或别名，不能据此判断网页一定失效。通读范围另记。")
Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
for item in out:
    print(item["path"].split("/")[1],item["dates"],sum(x["direct_file_in_manifest"] for x in item["links"]))
