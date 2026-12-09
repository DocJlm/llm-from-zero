"""Compare text-only edits with changes to numeric probes. Never modify the frozen cases."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

BASE = Path(__file__).resolve().parent
LOCK = {"reporting_v1.py":"280f62cc882cc4fbfb851d11917e91e1f53445c628bed70e908c4285769b8630",
        "source-lock-v1.json":"6977652f434010eb5e83b38e02c0a1ce65316f9b8750931158c3c3fbb7bc1aa1",
        "claims-v1.json":"1798e0b466bb1e1c34e898fdaed969dd950c5fa26e511dbf08f6bfd579c8b7bb"}


def variants(original):
    examples = []
    def new(name, cid):
        copy = deepcopy(original)
        examples.append((name,cid,copy))
        return next(c for c in copy["claims"] if c["id"]==cid)
    new("original","C06")
    new("original_shorter_list","C12")
    new("broader_claim","C06")["text"] += "因此所有自然课堂中的助手回答都更可靠。"
    row = new("wrong_text_number","C06")
    row["text"] = row["text"].replace("11.11111111111111","16.66666666666667")
    new("wrong_probe","C06")["probes"][-1]["expected"] = 16.66666666666667
    row = new("different_split","C06")
    row["probes"][-1] = {"fact":"confirmation_evidence_pp","expected":16.66666666666667}
    new("probes_removed","C06")["probes"] = []
    new("zero_as_rate","C10")
    new("fix_probe_only","C10")["probes"][-1]["expected"] = None
    correction = "在旧开发复制题上，基座答对 0 道，原正确题的保持率没有定义。"
    new("fix_text_only","C10")["text"] = correction
    row = new("fix_both","C10")
    row["text"] = correction
    row["probes"][-1]["expected"] = None
    new("unknown_as_zero","C11")["probes"][0]["expected"] = 0
    new("boolean_as_integer","C01")["probes"][1]["expected"] = 1
    return examples


def compare(out):
    for name,expected in LOCK.items():
        if sha256((BASE/name).read_bytes()).hexdigest() != expected:
            raise ValueError("unexpected original file: "+name)
    source = (BASE/"claims-v1.json").read_bytes()
    original = json.loads(source)
    out.mkdir(parents=True,exist_ok=False)
    report = []
    for name,key,copy in variants(original):
        folder = out/name
        folder.mkdir()
        path = folder/"input.json"
        # Python compares True and 1 as equal. Compare serialized values so type-only edits survive.
        same = json.dumps(copy,ensure_ascii=False) == json.dumps(original,ensure_ascii=False)
        raw = source if same else json.dumps(copy,ensure_ascii=False,indent=2).encode()
        path.write_bytes(raw)
        target = folder/"result"
        subprocess.run([sys.executable,"-I","-S","-B","-X","utf8",BASE/"reporting_v1.py",
                        "--cases",path,"--out",target],capture_output=True,check=True)
        result = json.loads((target/"report.json").read_bytes())
        row, = [c for c in result["claims"] if c["id"]==key]
        orig, = [c for c in original["claims"] if c["id"]==key]
        current, = [c for c in copy["claims"] if c["id"]==key]
        expected = [(p["fact"],json.dumps(p["expected"])) for p in current["probes"]]
        actual = [(p["fact"],json.dumps(p["expected"])) for p in row["checks"]]
        if expected!=actual or row["text"]!=current["text"] or result["cases_sha256"]!=sha256(raw).hexdigest():
            raise ValueError("incremental change missing")
        if result["model_calls"]!=0 or result["source_files_verified"]!=9 or row["semantic_status"]!="not_evaluated":
            raise ValueError("unexpected scope")
        report.append(dict(example=name,text_changed=current["text"]!=orig["text"],
                           probes_changed=json.dumps(current["probes"])!=json.dumps(orig["probes"]),
                           cases_sha256=result["cases_sha256"],**row))
    with (out/"comparison.json").open("x",encoding="utf8",newline="\n") as f:
        print(json.dumps(report,ensure_ascii=False,indent=2),file=f)
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True,help="new directory")
    for row in compare(parser.parse_args().out.resolve()):
        print(row["example"],row["id"],len(row["checks"]),row["numeric_status"],row["semantic_status"])
