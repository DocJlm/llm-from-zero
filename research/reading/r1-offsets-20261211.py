"""Read fixed normalization and compare original spans in three tokenizer backends."""
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import unicodedata

import tokenizers
from tokenizers import Tokenizer

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
REF=ROOT/".references"
PLAN=ROOT/"research/manifests/answer-units-20261211.json"
CHAPTER="docs/chapter8/02_data_processing.md"


def read(p):
    return json.loads(p.read_bytes())


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def normalized():
    chapter=REF/"datawhalechina/base-llm"/CHAPTER
    original=read(HERE/"base-llm-ner-offsets-20261210.json")
    assert sha(chapter)==original["files"][CHAPTER]["sha256"]=="52178534cbca51a0715ea939b030c30808584a66ca3c71abb220029140577284"
    lines=chapter.read_text("utf8").splitlines()
    tree=ast.parse("\n".join(lines[297:305]))
    assert len(tree.body)==1 and tree.body[0].name=="normalize_text"
    ns={}
    exec(compile(tree,"normalize_text from reviewed chapter 8","exec"),{"__builtins__":{"str":str}},ns)
    demo="Ａ⑩，站"
    forms={"raw":demo,"tutorial":ns["normalize_text"](demo),
           "NFC":unicodedata.normalize("NFC",demo),"NFKC":unicodedata.normalize("NFKC",demo)}
    assert forms=={"raw":demo,"tutorial":"A⑩,站","NFC":demo,"NFKC":"A10,站"}
    assert "end = entity['end_idx']" in lines[451] and "tags[end]" in lines[459]
    return dict(commit=original["commit"],chapter=CHAPTER,sha256=sha(chapter),lines=[[298,305],[436,462]],
                examples=forms,last_station={k:s.index("站") for k,s in forms.items()})


def probe(tok,s):
    enc=tok.encode(s,add_special_tokens=False)
    segments=[s[a:b] for a,b in enc.offsets]
    freq=Counter(i for a,b in enc.offsets for i in range(a,b))
    assert all(0<=a<=b<=len(s) for a,b in enc.offsets)
    return dict(ids=enc.ids,offsets=enc.offsets,parts=segments,uses=[freq[i] for i in range(len(s))],
                joined="".join(segments),read_back=tok.decode(enc.ids,skip_special_tokens=False))


def run():
    example=normalized()
    rules=read(PLAN)
    texts=["A\u0301站","Á站","🛶站","把书放回架上。",*dict.fromkeys(example["examples"].values())]
    assert len(texts)==len(set(texts))==7
    results={}
    for name in ("teacher","student","base"):
        path=REF/"answer-units-20261211"/(name+".json")
        assert sha(path)==rules[path.name]["sha256"]
        tok=Tokenizer.from_file(str(path))
        results[name]=[probe(tok,s) for s in texts]
    t,s,b=(results[k] for k in ("teacher","student","base"))
    assert s==b
    assert s[0]["ids"]==s[1]["ids"] and s[0]["offsets"]==[(0,1),(2,3)] and s[1]["offsets"]==[(0,1),(1,2)]
    assert s[0]["joined"]=="A站" and s[0]["read_back"]=="Á站"
    assert t[0]["uses"]==[1,1,1] and s[0]["uses"]==[1,0,1]
    assert t[2]["uses"]==[3,1] and s[2]["uses"]==[1,1]
    assert t[3]["offsets"][-2:]==[(4,6),(6,7)] and s[3]["offsets"][-3:]==[(4,5),(5,6),(6,7)]
    assert all(results[k][4]["uses"]==[1,2,1,1] for k in results)
    return dict(tokenizers=tokenizers.__version__,unicode=unicodedata.unidata_version,chapter=example,
                plan=sha(PLAN),cases=[dict(text=txt,codepoints=[f"U+{ord(x):04X}" for x in txt],
                results={k:results[k][i] for k in results}) for i,txt in enumerate(texts)])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    report=run()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(report["tokenizers"],len(report["cases"]),report["chapter"]["last_station"])
