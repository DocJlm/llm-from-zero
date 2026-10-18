"""Index existing frozen evidence without rerunning any historical experiment."""
from pathlib import Path
import hashlib
import json
import subprocess

ROOT=Path(__file__).resolve().parents[1]
HERE=ROOT/"labs/111-flow-matching"
GROUPS=[("foundations","a-foundations-v1.json","checks"), ("paths","a-paths-reflow-v1.json","cases"),
        ("solvers","a-solvers-sd3-v1.json","cases"), ("likelihood-fp32","a-likelihood-fp32-v1.json",None),
        ("materials","materials-first-v1/report.json","checks"), ("b-design","b-design-check-v1.json","checks"),
        ("b-time","b-time-boundary-v1.json",None), ("c-interfaces","c-interfaces-v1.json","checks"),
        ("c-design","c-design-check-v1.json","checks"), ("c-dtype","c-dtype-probe-v1.json",None),
        ("d-mechanisms","d-mechanisms-v1/report.json","checks"), ("d-design","d-design-check-v1.json","checks")]


def main():
    output=HERE/"a-evidence-index-v1.json";assert not output.exists()
    rows=[]
    for name,path,key in GROUPS:
        p=HERE/"results"/path;b=p.read_bytes();report=json.loads(b)
        cases=report[key] if key is not None else [report]
        rows.append({"id":name,"report":"results/"+path,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),
                     "cases_key":key,"cases":len(cases),"recorded_passed":sum(x.get("passed") is True for x in cases),
                     "recorded_failed":sum(x.get("passed") is False for x in cases),"scope":report.get("scope",report.get("status","see saved report"))})
    data={"version":"lab111-reader-evidence-v1","baseline_commit":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT).decode().strip(),
          "scope":"read-only identity index; hashes do not imply authenticity/signatures or complete model validation",
          "groups":rows,"historical_calculations_rerun":False,"upstream_cache_required_to_read":False}
    output.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(json.dumps({"groups":len(rows),"saved_cases":sum(x["cases"] for x in rows),"saved_failures":sum(x["recorded_failed"] for x in rows)}))


if __name__=="__main__":main()
