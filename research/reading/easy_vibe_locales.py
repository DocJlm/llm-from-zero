"""Bind reading notes to the fixed easy-vibe source. No upstream code is run."""
from difflib import SequenceMatcher
from hashlib import sha1,sha256
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def match(source,rows):
    sm=SequenceMatcher(None,[s for i,s in source],[s for i,s in rows],autojunk=False)
    return {rows[b+k][0]:source[a+k][0] for a,b,n in sm.get_matching_blocks() for k in range(n)}


def verify(file,original,at,suffix,langs,inspect):
    assert __debug__
    note=Path(file).with_suffix(".jsonl")
    original=HERE/original
    manifest=json.loads((HERE.parent/"manifests/datawhalechina--easy-vibe.json").read_bytes())
    docs={r["path"]:r for r in manifest["files"] if r["path"].endswith("/"+suffix)}
    notes=[json.loads(s) for s in note.read_text("utf8").splitlines()]
    cn=json.loads(original.read_text("utf-8-sig").splitlines()[at-1])
    assert cn["status"]=="full_text_read" and cn["path"]=="docs/zh-cn/"+suffix
    assert len(docs)==10 and [r["path"].split("/")[1] for r in notes]==langs
    editions={}
    for n in [cn,*notes]:
        path=n["path"]
        rec=docs[path]
        lang=path.split("/")[1]
        assert all(n[k]==manifest[k] for k in ("repository","commit"))
        raw=(ROOT/".references/datawhalechina/easy-vibe"/path).read_bytes()
        assert len(raw)==rec["bytes"] and sha256(raw).hexdigest()==rec["sha256"]
        assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==rec["blob_sha"]
        lines=raw.decode("utf8").splitlines()
        rows=[(i,t.strip()) for i,t in enumerate(lines,1) if t.strip()]
        widgets={i:t for i,t in rows if re.fullmatch(r"<[A-Z]\w+\s*/>",t)}
        fences=[(i,t[3:]) for i,t in rows if t.startswith(chr(96)*3)]
        if lang=="zh-cn":
            canonical=rec
            tags=list(widgets.values())
            languages=[t for i,t in fences]
            continue
        assert rows[-1][0]==len(lines) and list(widgets.values())==tags and [t for i,t in fences]==languages
        assert n["status"]=="duplicate" and n["type"]=="localized_translation"
        assert n["canonical_reading"]==original.relative_to(ROOT).as_posix()+f"#L{at}"
        assert all(n["canonical_"+k]==canonical[k] for k in ("path","blob_sha"))
        assert all(n[k]==rec[k] for k in ("bytes","blob_sha"))
        assert n["observation"] and n["observation_lines"] and set(n["observation_lines"])<=dict(rows).keys()
        assert f"第 1 至 {len(lines)} 行" in n["read_scope"]
        assert n["verification"]==note.with_suffix(".json").relative_to(ROOT).as_posix()
        if lang=="en":
            english=rows
        shared=match(english,rows) if lang!="en" else {}
        assert n["matched_nonempty_lines"]==len(shared) and n["compared_to"]==("en" if lang!="en" else None)
        assert f"逐行读 {len(rows)-len(shared)} 个非空行" in n["read_scope"]
        info=inspect(lines,rows,widgets,fences)
        editions[lang]=dict(path=path,sha256=rec["sha256"],last=len(lines),widgets=widgets,
                            shared=shared,read_separately=len(rows)-len(shared),**info)
    return dict(commit=manifest["commit"],notes_sha256=sha256(note.read_bytes()).hexdigest(),
                mapped=sum(len(e["shared"]) for e in editions.values()),
                read_separately=sum(e["read_separately"] for e in editions.values()),editions=editions)


def save(file,result):
    path=Path(file).with_suffix(".json")
    path.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print({k:v for k,v in result.items() if k not in ("editions","scope")})
