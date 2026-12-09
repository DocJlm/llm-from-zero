"""Check the specific full-stack readings and the denominators of a previously reviewed textual example."""
from pathlib import Path
from hashlib import sha1,sha256
from fractions import Fraction
import dis
import json
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
MANIFEST=json.loads((ROOT/"research/manifests/datawhalechina--easy-vibe.json").read_bytes())
BLOBS={r["path"]:r["blob_sha"] for r in MANIFEST["files"]}


def layout(path):
    raw=(ROOT/".references/datawhalechina/easy-vibe"/path).read_bytes()
    blob=sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    assert blob==BLOBS[path]
    s=raw.decode("utf8")
    return dict(path=path,blob=blob,lines=len(s.splitlines()),
                sections=re.findall(r"^## (\d+)\.",s,re.M),
                subsections=re.findall(r"^### (\d+\.\d+)",s,re.M),
                tables=len(re.findall(r"^\|",s,re.M)),
                widgets=re.findall(r"^<(\w+) */>",s,re.M),fences=s.count("```")//2,
                skill_year=s.count("2025"))


def ratios():
    folder=ROOT/"labs/114-multimodal-evidence/material-b-v1"
    text=folder/"speech-scripts.json"
    review=folder/"material-review-v2.json"
    a,b=[i["intended_text"] for i in json.loads(text.read_bytes())["items"]]
    assert "十二个问题" in a and "九个给出了回答，六个有充分依据" in a
    assert "六改为七" in b and "总问题数十二和已回答数九不变" in b
    assert json.loads(review.read_bytes())["auditory_review"]=="user_confirmed_complete_clear_and_matches_script"
    def score(supported,answered,total):
        if not 0<answered<=total or not 0<=supported<=answered:
            raise ValueError("inconsistent counts")
        return dict(supported=supported,answered=answered,total=total,unanswered=total-answered,
                    among_answers=str(Fraction(supported,answered)),over_all=str(Fraction(supported,total)))
    values=[score(i,9,12) for i in (6,7)]
    assert [(v["among_answers"],v["over_all"]) for v in values]==[("2/3","1/2"),("7/9","7/12")]
    assert all(v["unanswered"]==3 for v in values)
    return dict(inputs={p.name:sha256(p.read_bytes()).hexdigest() for p in [text,review]},
                results=values,scope="手工核文字脚本和既有人听核记录。只复算分母，不读音频，不做新听核。")


def main():
    records=[json.loads(s) for s in Path(__file__).with_suffix(".jsonl").read_text("utf8").splitlines()]
    note=json.loads((ROOT/"research/reading/easy-vibe-root-11.jsonl").read_text("utf-8-sig").splitlines()[1])
    assert note["status"]=="full_text_read" and note["commit"]==MANIFEST["commit"]
    main=layout(note["path"])
    results=[]
    for row in records:
        doc=layout(row["path"])
        assert row["commit"]==MANIFEST["commit"] and row["blob_sha"]==doc["blob"]
        assert row["canonical_path"]==main["path"] and row["canonical_blob_sha"]==main["blob"]
        assert doc["sections"]==main["sections"]==list("012345678")
        assert len(doc["widgets"])==12 and doc["widgets"]==main["widgets"]
        doc["missing_numbers"]=[n for n in main["subsections"] if n not in doc["subsections"]]
        brief="/zh-tw/" in doc["path"]
        assert (len(doc["missing_numbers"]),doc["tables"],doc["fences"])==((13,49,2) if brief else (0,83,6))
        results.append(doc)
    assert len(results)==3
    # Locally authored straight-line arithmetic. Inspect one concrete interpreter only.
    def missed(total,answered):
        return total-answered
    instructions=[i.opname for i in dis.get_instructions(missed)]
    assert missed(12,9)==3 and instructions
    return dict(source=main,translations=results,lab=ratios(),implementation=sys.implementation.name,
                python=sys.version.split()[0],instructions=instructions,
                scope="只对读三份译文，tables 记竖线开头的表格行数。自写函数的指令不代表所有实现或速度。")


if __name__=="__main__":
    assert __debug__
    report=main()
    Path(__file__).with_suffix(".json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(len(report["translations"]),report["lab"]["results"],report["instructions"])
