"""Verify only the selected pipeline and access-time examples, not a hardware measurement."""
import hashlib
import json
import re
from fractions import Fraction
from pathlib import Path

manifest=json.loads(Path("research/manifests/datawhalechina--easy-vibe.json").read_bytes())
root=Path(".references/datawhalechina/easy-vibe")
files={f["path"]:f["blob_sha"] for f in manifest["files"]}
rows=[]
for locale in ["zh-cn","en","de-de","es-es","fr-fr","ja-jp","ko-kr","ar-sa","vi-vn"]:
    path=f"docs/{locale}/appendix/1-computer-fundamentals/computer-organization.md"
    raw=(root/path).read_bytes()
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    assert blob==files[path]
    lines=raw.decode("utf8").splitlines()
    at=[i for i,s in enumerate(lines) if "IF→ID→EX→MEM→WB" in s]
    assert len(at)==6
    a,b=[list(map(int,re.findall(r"\d+",lines[i-1]))) for i in [at[0],at[3]]]
    assert a==[5,15] and b==[5,9]
    hit,=[i for i,s in enumerate(lines,1) if "×" in s and "=" in s and "+" in s]
    rows.append(dict(locale=locale,path=path,blob=blob,lines=len(lines),sequential_line=at[0],
                     pipeline_line=at[3],sequential=a,pipeline=b,average_access_line=hit))

# Assume one tick per stage and no stalls. The final tick is counted.
sequential=[[5*i+j+1 for j in range(5)] for i in range(5)]
overlap=[[i+j+1 for j in range(5)] for i in range(5)]
assert sequential[-1][-1]==25 and overlap[-1][-1]==9
# Classroom example in arbitrary cycles. The miss term in a weighted mean must be end-to-end.
hit_rate=Fraction(9,10)
probe,extra=2,30
correct=probe+(1-hit_rate)*extra
assert correct==hit_rate*probe+(1-hit_rate)*(probe+extra)==5
wrong=hit_rate*probe+(1-hit_rate)*extra
assert wrong==Fraction(24,5)
record=dict(commit=manifest["commit"],rows=rows,
            scope="九份固定片段。阶段各占一拍，单发射，无停顿，仅做示意算术。每份的通读状态以相应阅读记录为准。",
            finish_cycles=dict(serial=sequential,overlap=overlap,cpi_for_five=9/5),
            example=dict(hit_rate=float(hit_rate),lookup=probe,extra=extra,miss_total=probe+extra,
                         mean=float(correct),if_miss_cost_confused_with_extra=float(wrong)),
            references=["https://notes.cs61c.org/content/pipeline/five-stage-pipeline/",
                        "https://notes.cs61c.org/content/caches-intro/amat/",
                        "https://kernel.org/doc/html/v6.15/driver-api/dmaengine/client.html"])
Path(__file__).with_suffix(".json").write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+"\n").encode())
print(len(rows),sequential[-1][-1],overlap[-1][-1],record["example"])
