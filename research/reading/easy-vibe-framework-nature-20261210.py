"""Check the recorded reading scope against the pinned ten Markdown sources."""
from hashlib import sha1, sha256
from pathlib import Path
import json
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SNAP = ROOT/".references/datawhalechina/easy-vibe"
SOURCE = HERE/"easy-vibe-root-31.jsonl"
NOTE = Path(__file__).with_suffix(".jsonl")
SUFFIX = "/appendix/3-browser-and-frontend/frontend-framework-nature.md"


def document(entry):
    raw = (SNAP/entry["path"]).read_bytes()
    assert len(raw) == entry["bytes"] and sha256(raw).hexdigest() == entry["sha256"]
    assert sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == entry["blob_sha"]
    lines = raw.decode("utf8").splitlines()
    rows = [(n, s.strip()) for n, s in enumerate(lines, 1) if s.strip()]
    starts = lambda prefix: [n for n, s in rows if s.startswith(prefix)]
    widgets = [(n, s) for n, s in rows if re.fullmatch(r"<\w+Demo\s*/>", s)]
    fences = starts(chr(96)*3)
    assert len(starts("## ")) == 9 and len(starts("### ")) == 19
    assert len(widgets) == 11 and len(fences) == 18 and len(starts("|")) == 35
    assert len(rows) == 299 and rows[-1][1].startswith("| **Compiler**")
    return rows, dict(path=entry["path"], sha256=entry["sha256"], lines=len(lines),
                      last=rows[-1][0], nonempty=len(rows), headings=starts("## "),
                      widgets=widgets, blocks=list(zip(fences[::2], fences[1::2], strict=True)))


def verify():
    manifest = json.loads((HERE.parent/"manifests/datawhalechina--easy-vibe.json").read_bytes())
    entries = {r["path"]: r for r in manifest["files"] if r["path"].endswith(SUFFIX)}
    root = json.loads(SOURCE.read_text("utf-8-sig").splitlines()[2])
    assert root["path"] == "docs/zh-cn" + SUFFIX and root["status"] == "full_text_read"
    assert all(root[k] == manifest[k] for k in ("repository", "commit"))
    original = entries.pop(root["path"])
    _, canonical = document(original)
    notes = [json.loads(s) for s in NOTE.read_text("utf8").splitlines()]
    assert len(notes) == len(entries) == 9 and [r["path"].split("/")[1] for r in notes[:2]] == ["en","zh-tw"]
    editions, lookup = [], {}
    for i, note in enumerate(notes):
        entry = entries.pop(note["path"])
        rows, doc = document(entry)
        lang = note["path"].split("/")[1]
        assert all(note[k] == manifest[k] for k in ("repository","commit"))
        assert all(note[k] == entry[k] for k in ("path","bytes","blob_sha"))
        assert note["canonical_path"] == root["path"] and note["canonical_blob_sha"] == original["blob_sha"]
        assert note["canonical_reading"] == SOURCE.relative_to(ROOT).as_posix()+"#L3"
        assert note["status"] == "duplicate" and note["type"] == "localized_translation"
        assert note["verification"] == NOTE.with_suffix(".json").relative_to(ROOT).as_posix()
        assert note["observation"] and set(note["observation_lines"]) <= dict(rows).keys()
        assert f'第 1 至 {doc["last"]} 行' in note["read_scope"]
        assert [s for _, s in doc["widgets"]] == [s for _, s in canonical["widgets"]]
        shared = {}
        for j,(n,s) in enumerate(rows):
            if s in lookup:
                ref,pos,_ = min(lookup[s], key=lambda x:abs(x[2]-j))
                shared[n] = f"{ref}:{pos}"
        assert len(shared) == note["matched_nonempty_lines"]
        if i < 2:
            for j,(n,s) in enumerate(rows):
                if n not in shared:
                    lookup.setdefault(s,[]).append((lang,n,j))
        editions.append(dict(**doc, shared=shared, read_separately=len(rows)-len(shared)))
    assert not entries
    total = sum(d["nonempty"] for d in editions)
    shared = sum(len(d["shared"]) for d in editions)
    return dict(commit=manifest["commit"], notes_sha256=sha256(NOTE.read_bytes()).hexdigest(),
                canonical=canonical, editions=editions, translation_lines=total, mapped=shared,
                read_separately=total-shared,
                scope="按行去除两端空白后精确相等才映射，字母、标点与行内空白不折叠。译文记录不新增原作篇数。脚本仅核对快照、行号、映射与结构，不能代替正文阅读。")


if __name__ == "__main__":
    assert __debug__
    report = verify()
    NOTE.with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(report["translation_lines"],report["mapped"],report["read_separately"])
