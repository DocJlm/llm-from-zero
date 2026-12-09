"""Verify seven localized editions against the pinned sources and the first pair of notes."""
from hashlib import sha1, sha256
from importlib import import_module
from pathlib import Path
import json
import re

FIRST = import_module("easy-vibe-frameworks-a-20261210")
HERE = Path(__file__).resolve().parent
NOTE = Path(__file__).with_suffix(".jsonl")
ROOT = HERE.parents[1]


def body(entry):
    raw = (ROOT/".references/datawhalechina/easy-vibe"/entry["path"]).read_bytes()
    assert len(raw)==entry["bytes"] and sha256(raw).hexdigest()==entry["sha256"]
    assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==entry["blob_sha"]
    lines = raw.decode("utf8").splitlines()
    rows = [(n,s.strip()) for n,s in enumerate(lines,1) if s.strip()]
    assert len(rows)==488 and len(lines)==rows[-1][0]
    return rows


def check():
    # JSON converts numeric line-number keys to strings on disk.
    previous = json.loads(json.dumps(FIRST.check()))
    assert previous == json.loads(FIRST.NOTE.with_suffix(".json").read_bytes())
    manifest = json.loads((HERE.parent/"manifests/datawhalechina--easy-vibe.json").read_bytes())
    entries = {r["path"]:r for r in manifest["files"] if r["path"].endswith(FIRST.SUFFIX)}
    original = entries.pop("docs/zh-cn"+FIRST.SUFFIX)
    reference = {lang:body(entries.pop("docs/"+lang+FIRST.SUFFIX)) for lang in ("en","zh-tw")}
    seen = {t for rows in reference.values() for _,t in rows}
    canonical = previous["documents"]["zh-cn"]
    notes = [json.loads(s) for s in NOTE.read_text("utf8").splitlines()]
    assert len(notes)==len(entries)==7
    docs = {}
    for note in notes:
        entry = entries.pop(note["path"])
        lang = entry["path"].split("/")[1]
        rows = body(entry)
        assert all(note[k]==manifest[k] for k in ("repository","commit"))
        assert all(note[k]==entry[k] for k in ("path","blob_sha","bytes"))
        assert note["canonical_path"]==original["path"] and note["canonical_blob_sha"]==original["blob_sha"]
        assert note["canonical_reading"]==FIRST.SOURCE.relative_to(ROOT).as_posix()+"#L2"
        assert note["status"]=="duplicate" and note["type"]=="localized_translation"
        assert note["observation"] and set(note["observation_lines"]) <= dict(rows).keys()
        assert note["verification"]==NOTE.with_suffix(".json").relative_to(ROOT).as_posix()
        assert f"第 1 至 {rows[-1][0]} 行" in note["read_scope"]
        widgets = [(n,t) for n,t in rows if re.fullmatch(r"<\w+Demo\s*/>",t)]
        fences = [(n,t) for n,t in rows if t.startswith(chr(96)*3)]
        heads = [n for n,t in rows if t.startswith("## ")]
        assert [t for _,t in widgets]==list(canonical["widgets"].values())
        assert [t for _,t in fences]==list(canonical["fences"].values())
        assert len(heads)==11 and sum(t.startswith("### ") for _,t in rows)==22
        assert sum(t.startswith("|") for _,t in rows)==60
        shared = {}
        for j,(n,s) in enumerate(rows):
            if s in seen:
                ref = next(k for k,v in reference.items() if v[j][1]==s)
                shared[n] = f"{ref}:{reference[ref][j][0]}"
        assert len(shared)==note["matched_nonempty_lines"]
        assert f"其余 {len(rows)-len(shared)} 行" in note["read_scope"]
        docs[lang]=dict(path=entry["path"],sha256=entry["sha256"],last=rows[-1][0],
                        nonempty=len(rows),headings=heads,widget_lines=[n for n,_ in widgets],
                        fence_lines=[n for n,_ in fences],shared=shared,read_separately=len(rows)-len(shared))
    assert not entries
    return dict(commit=manifest["commit"],notes_sha256=sha256(NOTE.read_bytes()).hexdigest(),
                editions=docs,mapped=sum(len(d["shared"]) for d in docs.values()),
                read_separately=sum(d["read_separately"] for d in docs.values()),
                scope="先验证简中及英译、繁中，再按非空行序号核七份译本。仅去行首尾空白，行内空白和标点必须匹配。译本不重复计作原作。行映射不能证明阅读或代码运行。")


if __name__=="__main__":
    assert __debug__
    report=check()
    NOTE.with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(len(report["editions"]),report["mapped"],report["read_separately"])
