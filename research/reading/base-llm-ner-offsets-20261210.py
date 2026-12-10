"""Identify the four original figures and run the tutorial's fixed one-character translation on a span."""
import ast
from hashlib import sha1, sha256
import json
from pathlib import Path
import struct
import unicodedata

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT/".references/datawhalechina/base-llm"
CHAPTER = "docs/chapter8/02_data_processing.md"
SERVICE = "docs/chapter14/03_docker_deploy.md"
FIGURES = {
    "docs/chapter8/images/8_2_1.png":(266,2024,1371),
    "docs/chapter8/images/8_2_2.png":(271,1914,1215),
    "docs/chapter14/images/14_3_8.png":(456,2163,1185),
    "docs/chapter14/images/14_3_9.png":(456,2169,1188),
}


def verify():
    manifest = json.loads((ROOT/"research/manifests/datawhalechina--base-llm.json").read_bytes())
    tracked = {row["path"]:row for row in manifest["files"]}
    files = {}
    for name in [CHAPTER,SERVICE,*FIGURES]:
        raw = (BASE/name).read_bytes()
        blob = sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        assert blob == tracked[name]["blob_sha"]
        files[name] = dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),git_blob=blob)
        if name in FIGURES:
            page,w,h=FIGURES[name]
            assert raw[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",raw[16:24])==(w,h)
            files[name].update(physical_page=page,width=w,height=h)
    text=(BASE/CHAPTER).read_text(encoding="utf8")
    start=text.index("def normalize_text(text):")
    code=text[start:text.index("def create_char_vocab(",start)]
    tree=ast.parse(code)
    assert len(tree.body)==1 and isinstance(tree.body[0],ast.FunctionDef)
    scope={}
    exec(compile(tree,"fixed-tutorial-normalize","exec"),{"__builtins__":{"str":str}},scope)
    raw="Ａ⑩，站"
    normalized=scope["normalize_text"](raw)
    nfkc=unicodedata.normalize("NFKC",raw)
    assert normalized=="A⑩,站" and nfkc=="A10,站"
    assert raw[3]==normalized[3]=="站" and nfkc[3]=="," and nfkc[4]=="站"
    assert "end = entity['end_idx']  # 闭区间结束索引" in text and "tags[end] = f'E-{entity_type}'" in text
    displayed="患者自述发热、咳嗽，伴有轻微头痛。"
    # Only two response rows are fully visible in figure 14-24.
    visible=[("发热",4,6),("咳嗽",7,9)]
    for word,a,b in visible:
        assert displayed[a:b]==word and displayed[a:b+1]!=word
    return dict(repository=manifest["repository"],commit=manifest["commit"],files=files,
                source_lines=dict(normalize=[298,305],tagging=[439,462],api_figures=[262,275]),
                translated_example=dict(raw=raw,table=normalized,nfkc=nfkc,raw_index=3,nfkc_index=4),
                visible_response_intervals=[[a,b] for _,a,b in visible],
                response_scope="two complete entity entries; a third entry starts in view; scroll content below the screenshot is unknown.",
                new_tutorials=0)


if __name__=="__main__":
    result=verify()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(result["translated_example"],result["visible_response_intervals"])
