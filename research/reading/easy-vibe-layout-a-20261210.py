"""Check line identity in the layout translations. Evaluate original literal arithmetic only."""
from pathlib import Path
import hashlib
import json
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def verify():
    manifest = json.loads((HERE.parent / "manifests/datawhalechina--easy-vibe.json").read_bytes())
    entries = {entry["path"]: entry for entry in manifest["files"]}
    original = json.loads((HERE / "easy-vibe-root-36.jsonl").read_text("utf-8-sig").splitlines()[1])
    assert original["status"] == "full_text_read" and original["commit"] == manifest["commit"]
    notes = [json.loads(s) for s in Path(__file__).with_suffix(".jsonl").read_text("utf8").splitlines()]
    assert [s["path"].split("/")[1] for s in notes] == ["en", "zh-tw"]
    reports = []
    for entry in [original] + notes:
        path = entry["path"]
        item = entries[path]
        raw = (ROOT / ".references/datawhalechina/easy-vibe" / path).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == item["sha256"] and len(raw) == item["bytes"]
        assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == item["blob_sha"]
        report = dict(path=path, sha256=item["sha256"])
        reports.append(report)
        if entry is original:
            continue
        assert entry["canonical_path"] == original["path"]
        assert entry["canonical_blob_sha"] == entries[original["path"]]["blob_sha"]
        assert entry["commit"] == manifest["commit"] and entry["repository"] == manifest["repository"]
        assert entry["blob_sha"] == item["blob_sha"] and entry["bytes"] == item["bytes"]
        assert entry["status"] == "duplicate" and entry["type"] == "localized_translation"
        lines = [s.strip() for s in raw.decode().splitlines()]
        if entry == notes[0]:
            english = lines
        shared = [n for n, s in enumerate(lines, 1) if s and entry != notes[0] and s == english[n-1]]
        nonempty = sum(bool(s) for s in lines)
        fences = [n for n, s in enumerate(lines, 1) if s.startswith(chr(96)*3)]
        assert (len(lines), nonempty, len(fences)) == (1609, 1211, 126)
        assert len(shared) == entry["matched_nonempty_lines"]
        assert "sticky" in lines[879] and "1005" in lines[1294]
        assert [lines[n-1] for n in (45, 403, 424, 1122)] == [
            "<WebTechTriad />", "<CssBoxModel />", "<CssFlexbox />", "<DomManipulator />"]
        report.update(nonempty=nonempty, same_line_in_en=shared, read_separately=nonempty-len(shared), fences=fences)
    # Do not pass source text to an interpreter.
    expr = "JSON.stringify([[100,5],['100',5],[100,'5']].map(([a,b])=>({a,b,prod:a*b,sum:a+b})))"
    values = json.loads(subprocess.check_output(["node", "-p", expr]))
    assert [r["prod"] for r in values] == [500, 500, 500]
    assert [r["sum"] for r in values] == [105, "1005", "1005"]
    fail = json.loads((HERE.parent / "first-edition-review/part13-dock-first.json").read_bytes())
    first = fail["positions"][0]
    assert first["width"] == 320 and first["inNav"] and first["ring"][1] < 0 and not first["reachable"]
    return dict(files=reports, node=subprocess.check_output(["node", "-v"]).decode().strip(),
                arithmetic=values, site_commit=fail["commit"], first=first,
                references=["https://www.w3.org/TR/css-position-3/#sticky-pos",
                            "https://www.w3.org/TR/css-overflow-3/#overflow-propagation",
                            "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Operators/Multiplication"],
                scope="对照最近滚动区域、根元素与视口的溢出传播规则与乘法说明。仅验证本项目的导航样本和独立数值对照。")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    data = verify()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode())
    print(data["arithmetic"], data["first"])
