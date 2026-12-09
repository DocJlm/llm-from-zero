"""Compare six actual readings to the fixed original and check two course denominators."""
from fractions import Fraction
from hashlib import sha1,sha256
import json
import re
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/".references/datawhalechina/easy-vibe"
MANIFEST=json.loads((ROOT/"research/manifests/datawhalechina--easy-vibe.json").read_bytes())
FILES={f["path"]:f["blob_sha"] for f in MANIFEST["files"]}


def scan(path):
    raw=(BASE/path).read_bytes()
    blob=sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    assert FILES[path]==blob
    text=raw.decode("utf8")
    clean=re.sub(r"^```.*?^```","",text,flags=re.M|re.S)
    return dict(path=path,blob=blob,lines=len(text.splitlines()),
                sections=re.findall(r"^## (\d+)\.",text,re.M),
                parts=re.findall(r"^### (\d+\.\d+)",text,re.M),
                components=re.findall(r"^<(\w+) */>",text,re.M),
                table_rows=len(re.findall(r"^\|.*\|[ \t]*$",clean,re.M)),
                blocks=text.count("```")//2,
                afternoon=[i for i,l in enumerate(text.splitlines(),1) if re.match(r"^14(:|h)00",l)],
                indicator_line=max(i for i,l in enumerate(text.split("### 6.2")[0].splitlines(),1)
                                   if l.startswith("|")))


def check():
    canon=json.loads((ROOT/"research/reading/easy-vibe-root-11.jsonl").read_text("utf-8-sig").splitlines()[1])
    orig=scan(canon["path"])
    assert canon["status"]=="full_text_read" and canon["commit"]==MANIFEST["commit"]
    versions=[]
    for s in Path(__file__).with_suffix(".jsonl").read_text("utf8").splitlines():
        row=json.loads(s)
        doc=scan(row["path"])
        assert doc["blob"]==row["blob_sha"] and row["commit"]==canon["commit"]
        assert row["canonical_path"]==canon["path"] and row["canonical_blob_sha"]==orig["blob"]
        for key in ("sections","parts","components","table_rows","blocks"):
            assert doc[key]==orig[key],(doc["path"],key)
        assert len(doc["afternoon"])==3
        versions.append(doc)
    assert len({v["path"] for v in versions})==6
    return orig,versions


def counts():
    sys.path.insert(0,str(ROOT/"labs/10-evaluation"))
    import evaluation as e
    a=ROOT/"docs/zh-cn/course/01-understanding-models/evidence-and-evaluation.md"
    b=ROOT/"docs/zh-cn/course/03-math-ml/classification-metrics-and-thresholds.md"
    assert "90 条普通反馈、10 条" in a.read_text("utf8") and "12 条，其中 8 条" in a.read_text("utf8")
    rows=re.findall(r"^\| (\d+) \| ([01]) \| ([01]) \| ",b.read_text("utf8").split("把这些记录放进")[0],re.M)
    assert [int(r[0]) for r in rows]==list(range(1,11))
    y=[int(r[1]) for r in rows]
    p=[int(r[2]) for r in rows]
    assert y==e.HAND_TRUE and p==e.HAND_PREDICTED
    results={}
    for case,truth,pred in [
        ("107_negative",[1]*10+[0]*90,[0]*100),
        ("107_flagged",[1]*10+[0]*90,[1]*8+[0]*2+[1]*4+[0]*86),
        ("313_table",y,p)]:
        actual={i for i,x in enumerate(truth) if x}
        guessed={i for i,x in enumerate(pred) if x}
        hit=len(actual&guessed)
        ratios=dict(accuracy=Fraction(len(truth)-len(actual^guessed),len(truth)),
                    precision=Fraction(hit,len(guessed)) if guessed else None,
                    recall=Fraction(hit,len(actual)))
        lab=e.binary_metrics(truth,pred)
        assert all(lab[k]==(None if v is None else float(v)) for k,v in ratios.items())
        results[case]={k:(str(v) if v is not None else None) for k,v in ratios.items()}
    return dict(cases=results,inputs={p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest()
                                   for p in [a,b,Path(e.__file__)]})


if __name__=="__main__":
    assert __debug__
    orig,versions=check()
    result=dict(original=orig,translations=versions,course=counts(),
                scope="表格行统计排除代码围栏，版本相似性另以逐篇阅读和笔记为据。107 按构造计数排成等价序列，313 解析十行原表。无模型调用，未加载上游组件。")
    Path(__file__).with_suffix(".json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(len(versions),result["course"]["cases"])
