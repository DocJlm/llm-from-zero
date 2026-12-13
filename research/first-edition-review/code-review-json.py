"""Re-read JSON and JSON Lines from the previews, then run the examples in lesson 1503 through the packaged Lab85."""
from collections import Counter
from importlib import import_module
from importlib.metadata import version
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from part17_reader_zip import HERE,ROOT,digest,read,write

blocks=import_module("reader-code-blocks")
current=import_module("code-review-blocks")
LAB="labs/85-structured-output"
ZIP=ROOT/"docs/public/labs/application-retrieval/application-retrieval.zip"


def check(work):
    identities=read(HERE/"reader-code-blocks.json")
    catalog=json.loads(blocks.git("show",current.HEAD+":"+blocks.CAT))
    paths={r["id"]:r["slug"] for r in catalog}
    plan=read(work/"normal-copy-input.json")
    assert plan["baseline"]==current.HEAD
    stamps={mode:digest(work/f"{mode}-preview.json") for mode in ("normal","pages")}
    assert all(read(work/f"{mode}-preview.json")["commit"]==current.HEAD for mode in stamps)
    pages={r["id"]:r["blocks"] for r in plan["rows"]}
    # The set of fence languages and their sequence is unchanged across the repairs.
    counts=Counter()
    malformed=[]
    examined=[]
    for page in identities["rows"]:
        key=page["id"]
        if not any(b["language"] in ("json","jsonl") for b in page["blocks"]):
            continue
        path="zh-cn/"+paths[key]+".html"
        one,two=[blocks.ssr(work/mode/path) for mode in ("normal","pages")]
        assert one==two
        for (lang,text),entry in zip(one,pages[key],strict=True):
            if lang not in ("json","jsonl") and not (key=="course-structured-output" and lang=="text" and
                                                      text=='{"updated_w":4,"updated_w":5,}'):
                continue
            assert lang==entry["language"] and blocks.digest(text.encode())==entry["copied"]
            row=dict(id=key,line=entry["first"],language=lang,sha256=entry["copied"])
            if lang=="text":
                malformed.append((row,text))
                continue
            counts[lang]+=1
            objects=text.splitlines() if lang=="jsonl" else [text]
            assert objects
            row["records"]=len(objects)
            errors=[]
            for line,value in enumerate(objects,1):
                duplicates=[]
                def pairs(items):
                    counter=Counter(k for k,_ in items)
                    duplicates.extend(k for k,v in counter.items() if v>1)
                    return dict(items)
                def finite(raw):
                    n=float(raw)
                    assert math.isfinite(n)
                    return n
                json.loads(value,object_pairs_hook=pairs,parse_float=finite,parse_constant=finite)
                if duplicates:
                    assert duplicates==["updated_w"] and key=="course-structured-output"
                    errors.append(dict(line=line,key=duplicates[0]))
                    malformed.append((row,value))
            row["duplicates"]=errors
            examined.append(row)
    assert counts==dict(json=123,jsonl=4)
    assert len(malformed)==5 and Counter(r["language"] for r,_ in malformed)=={"json":4,"text":1}
    cases=[]
    with ZipFile(ZIP) as z, TemporaryDirectory(prefix="llm-json-") as temp:
        folder=Path(temp)
        local={}
        for name in ("requirements.txt","validate.py","test_validate.py","schema.json","task.json","fixtures.jsonl","expectations.json"):
            data=z.read(f"application-retrieval/{LAB}/{name}")
            assert data==(ROOT/LAB/name).read_bytes()
            (folder/name).write_bytes(data)
            local[name]=blocks.digest(data)
        sys.path.insert(0,str(folder))
        lab=import_module("validate")
        assert Path(lab.__file__)==folder/"validate.py"
        packages={k:version(k) for k in lab.PACKAGES}
        assert packages==lab.PACKAGES
        _,task,validator,fixtures=lab.load_sources(folder)
        for row,text in malformed:
            result=lab.inspect_answer(text.encode(),"stop",validator,task)
            layers=result["layers"]
            assert result["application_state"]=="content_rejected" and not result["deliverable"]
            if row["language"]=="text":
                assert layers["json_syntax"]["status"]=="failed" and layers["duplicate_keys"]["status"]=="not_checked"
            else:
                assert layers["json_syntax"]["status"]=="passed" and layers["duplicate_keys"]["status"]=="failed"
                location=layers["duplicate_keys"]["errors"][0]["location"]
                assert location==dict(kind="object_members",instance_path=[],member_name="updated_w",first_index=0,repeated_index=1)
            cases.append(dict(line=row["line"],sha256=row["sha256"],syntax=layers["json_syntax"],duplicates=layers["duplicate_keys"]))
        saved=[]
        for row in fixtures:
            cid=row["case_id"]
            stored=json.loads(z.read(f"application-retrieval/{LAB}/results/reference-v1/cases/{cid}.json"))
            got=lab.inspect_answer(row["raw_text"].encode(),row["protocol_event"],validator,task)
            assert got=={k:v for k,v in stored.items() if k not in ("case_id","origin","raw")},cid
            saved.append(dict(id=cid,state=got["application_state"],sha256=blocks.digest(lab.json_bytes(got))))
        test=subprocess.run([sys.executable,"-B","-X","utf8","-E","-s","-m","unittest","test_validate"],
                           cwd=folder,capture_output=True,timeout=80)
        assert test.returncode==0 and b"Ran 6 tests" in test.stderr and test.stderr.rstrip().endswith(b"OK"),test.stderr[-880:]
    return dict(commit=current.HEAD,stamps=stamps,driver=digest(Path(__file__)),bundle=digest(ZIP),
                python=sys.version.split()[0],packages=packages,files=local,counts=counts,rows=examined,
                articles=len({r["id"] for r in examined}),jsonl_records=sum(r["records"] for r in examined if r["language"]=="jsonl"),
                examples=cases,fixtures=saved,unittest=6,scope="JSON syntax, decoded member names and finite numbers. No general schema or factual verification. Lab85 uses authored examples, no model requests.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    report=check(Path(sys.argv[1]))
    write(HERE/"code-review-json.json",report)
    print(report["counts"],report["articles"],report["jsonl_records"],len(report["fixtures"]),report["unittest"])
