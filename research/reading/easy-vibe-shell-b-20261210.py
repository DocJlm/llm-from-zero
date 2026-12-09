"""Align the remaining shell editions. No file selection or terminal controls are executed."""
from pathlib import Path
import json
import re
import runpy
import unicodedata

HERE=Path(__file__).resolve().parent
FIRST=runpy.run_path(str(HERE/"easy-vibe-shell-a-20261210.py"))


def verify():
    manifest=json.loads((HERE.parent/"manifests/datawhalechina--easy-vibe.json").read_bytes())
    blobs={x["path"]:x["blob_sha"] for x in manifest["files"]}
    docs=FIRST["texts"]()
    canonical=docs[0]
    for line in Path(__file__).with_suffix(".jsonl").read_text("utf8").splitlines():
        row=json.loads(line)
        path=row["path"]
        assert manifest["commit"]==row["commit"] and blobs[path]==row["blob_sha"]
        assert canonical["path"]==row["canonical_path"] and canonical["blob"]==row["canonical_blob_sha"]
        docs.append(FIRST["read_file"](path,blobs[path]))
    assert len({x["path"] for x in docs})==10
    for doc in docs:
        text=(FIRST["BASE"]/doc["path"]).read_text("utf8")
        assert doc["widgets"]==canonical["widgets"] and len(doc["controls"])==2
        assert len(doc["headings"])==12 and "how-terminals-work.vercel.app" in text
        doc["subhead_numbers"]=re.findall(r"^### (\d+\.\d+)",text,re.M)
        demo=next(x for x in text.splitlines() if "Glyph" in x or "字形" in x)
        doc["example"]=re.findall(chr(96)+"(.)"+chr(96),demo)[1]
        doc["example_utf8"]=doc["example"].encode("utf8").hex()
        doc["example_size"]=len(doc["example"].encode("utf8"))
        doc["file_filter_line"]=next(n for n,s in enumerate(text.splitlines(),1) if "PNG" in s)
    return docs


def examples():
    # Compare constructed values only, using a decimal unit for this demonstration.
    n=5_000_000
    values=[n-1,n,n+1]
    above=[x for x in values if x>n]
    at_least=[x for x in values if x>=n]
    assert set(at_least)-set(above)=={n}
    forms=["ñ","n\u0303"]
    assert unicodedata.normalize("NFC",forms[1])==forms[0]
    escaped="\033[31m"
    literal=r"\033[31m"
    assert escaped.encode().hex()=="1b5b33316d" and literal.encode().hex()=="5c3033335b33316d"
    return dict(inputs=values,above=above,at_least=at_least,
                utf8=[dict(codepoints=len(s),hex=s.encode().hex()) for s in forms],
                interpreted_hex=escaped.encode().hex(),literal_hex=literal.encode().hex())


if __name__=="__main__":
    assert __debug__
    result=dict(versions=verify(),examples=examples(),
                reference="https://man7.org/linux/man-pages/man3/termios.3.html",
                scope="合并简中旧记录、本日第一组与本组七篇的版本信息。另核 termios 的 ISIG、ECHO、ICANON 和非规范读取相关段落。脚本只核合成数值和字节，不测试终端显示、信号、文件操作或组件。")
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print([(v["path"].split("/")[1],v["example"],v["example_size"]) for v in result["versions"]])
