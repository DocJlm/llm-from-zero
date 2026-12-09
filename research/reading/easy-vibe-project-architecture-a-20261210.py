"""Map the first two translations by line number, keeping tutorial examples separate from tests."""
from hashlib import sha1, sha256
from pathlib import Path
import json
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NOTE = Path(__file__).with_suffix(".jsonl")
SOURCE = HERE/"easy-vibe-root-21.jsonl"
SUFFIX = "/appendix/3-browser-and-frontend/frontend-project-architecture.md"


def check():
    manifest = json.loads((HERE.parent/"manifests/datawhalechina--easy-vibe.json").read_bytes())
    entries = {r["path"]:r for r in manifest["files"] if r["path"].endswith(SUFFIX)}
    original = json.loads(SOURCE.read_text("utf-8-sig").splitlines()[1])
    notes = [json.loads(s) for s in NOTE.read_text("utf8").splitlines()]
    assert original["status"]=="full_text_read" and len(notes)==2 and len(entries)==10
    docs = {}
    for lang,row in zip(["zh-cn","en","zh-tw"],[original,*notes],strict=True):
        assert row["path"] == "docs/"+lang+SUFFIX
        assert all(row[k]==manifest[k] for k in ("repository","commit"))
        entry = entries[row["path"]]
        raw = (ROOT/".references/datawhalechina/easy-vibe"/entry["path"]).read_bytes()
        assert len(raw)==entry["bytes"] and sha256(raw).hexdigest()==entry["sha256"]
        assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==entry["blob_sha"]
        lines = raw.decode("utf8").splitlines()
        body = {n:s.strip() for n,s in enumerate(lines,1) if s.strip()}
        assert len(lines)==max(body)==554 and len(body)==456
        widgets = {n:s for n,s in body.items() if re.fullmatch(r"<\w+Demo\s*/>",s)}
        blocks = {n:s for n,s in body.items() if s.startswith(chr(96)*3)}
        heads = [n for n,s in body.items() if s.startswith("## ")]
        assert len(heads)==8 and not widgets and len(blocks)==26
        assert sum(s.startswith("|") for s in body.values())==23
        shared = []
        if lang=="en":
            base = body
        if lang=="zh-tw":
            assert body.keys()==base.keys()
            shared = [n for n,s in body.items() if s==base[n]]
            assert len(shared)==210
        if lang!="zh-cn":
            assert row["verification"]==NOTE.with_suffix(".json").relative_to(ROOT).as_posix()
            assert row["type"]=="localized_translation"
            assert row["canonical_path"]==original["path"]
            assert row["canonical_reading"]==SOURCE.relative_to(ROOT).as_posix()+"#L2"
            assert row["canonical_blob_sha"]==entries[original["path"]]["blob_sha"]
            assert row["status"]=="duplicate" and row["matched_nonempty_lines"]==len(shared)
            assert row["observation"] and set(row["observation_lines"])<=body.keys()
            assert "554 行" in row["read_scope"] and all(row[k]==entry[k] for k in ("bytes","blob_sha"))
            assert docs["zh-cn"]["widgets"]==widgets and docs["zh-cn"]["fences"]==blocks
        docs[lang]=dict(path=entry["path"],sha256=entry["sha256"],headings=heads,
                        widgets=widgets,fences=blocks,nonempty=len(body),shared_with_en_at_same_line=shared)
    return dict(commit=manifest["commit"],documents=docs,notes_sha256=sha256(NOTE.read_bytes()).hexdigest(),
                scope="仅核英文、繁中与已读简中的快照、结构和共享行。英译与繁中均为重复版本，不增加原作计数。")


if __name__=="__main__":
    assert __debug__
    report=check()
    NOTE.with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(len(report["documents"]["zh-tw"]["shared_with_en_at_same_line"]))
