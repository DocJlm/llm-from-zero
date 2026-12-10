"""Inspect the literal ID / byte pairs with the pinned local BPE table. No upstream code."""
from hashlib import sha1, sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import tempfile
import tiktoken
from easy_vibe_ops_review import AI, source

URL = "https://openaipublic.blob.core.windows.net/encodings/cl100k_base.tiktoken"
SHA = "223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7"
TOPIC = "llm-principles"


def inspect(enc,lang):
    meta,rows,_,layout=source(TOPIC,lang)
    start,stop,kind=layout["fences"][0]
    assert kind=="text"
    n,=[n for n,s in rows.items() if n<start and "brown fox" in s]
    raw = rows[n].split(chr(96))[1]
    value = json.loads(raw)
    assert raw[1:-1] == value.replace("\n",r"\n") and " \n" in value
    pairs=[]
    for j in range(start+1,stop):
        m=re.match(r"index=(\d+),\s+string='([^']*)'",rows[j])
        token=int(m[1])
        stated=m[2].replace(r"\n","\n").encode()
        actual=enc.decode_single_token_bytes(token)
        pairs.append(dict(line=j,id=token,matches=actual==stated,actual_hex=actual.hex(),stated_hex=stated.hex()))
    assert len(pairs)==16
    table_ids=[p['id'] for p in pairs]
    joined=b''.join(bytes.fromhex(p['stated_hex']) for p in pairs)
    runs={}
    for mode,text in [('newline',value),('literal',raw[1:-1]),('no_space',value.replace(" \n","\n"))]:
        ids=enc.encode_ordinary(text)
        chunks=[enc.decode_single_token_bytes(x) for x in ids]
        assert b''.join(chunks)==text.encode() and enc.decode(ids,errors="strict")==text
        runs[mode]=dict(input_sha256=sha256(text.encode()).hexdigest(),ids=ids,count=len(ids),
                        same_ids=ids==table_ids,same_stated_text=joined==text.encode())
    return dict(source=meta["sha256"],input_line=n,pairs=pairs,
                wrong=[p["line"] for p in pairs if not p["matches"]],runs=runs)


def main():
    assert version("tiktoken")=="0.12.0"
    cache=Path(os.environ.get("TIKTOKEN_CACHE_DIR",os.path.join(tempfile.gettempdir(),"data-gym-cache")))
    assert sha256((cache/sha1(URL.encode()).hexdigest()).read_bytes()).hexdigest()==SHA
    os.environ["TIKTOKEN_CACHE_DIR"]=str(cache)
    assert tiktoken.encoding_name_for_model("gpt-4")=="cl100k_base"
    enc=tiktoken.get_encoding("cl100k_base")
    versions={lang:inspect(enc,lang) for lang in ['zh-cn']+AI[TOPIC][2]}
    assert len({tuple(p["id"] for p in v["pairs"]) for v in versions.values()})==1
    assert all(v["wrong"] and not any(r["same_ids"] for r in v["runs"].values()) for v in versions.values())
    for l,v in versions.items():
        print(l,v["wrong"],[(r["count"],r["same_stated_text"])for r in v["runs"].values()])
    example=enc.encode_ordinary("今")
    print("今",example)
    return dict(runner=sha256(Path(__file__).read_bytes()).hexdigest(),package=version("tiktoken"),
                encoding=enc.name,table=URL,sha256=SHA,editions=versions,
                separate_example=dict(actual=example,hypothetical_hex=[enc.decode_single_token_bytes(i).hex() for i in (1001,2002)]),
                scope="只核指定分词器和表。按 JSON 转义、保留字面反斜线与 n、去掉换行前一个空格三种输入分别回译。不推断线上模型、API 计费或别的编码。")


if __name__=="__main__":
    assert __debug__
    result=main()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
