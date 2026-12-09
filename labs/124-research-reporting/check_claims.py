"""Preflight the whole claim file, then use the unchanged frozen arithmetic on the same bytes."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

BASE = Path(__file__).resolve().parent
ENGINE = BASE/"reporting_v1.py"
ENGINE_SHA = "280f62cc882cc4fbfb851d11917e91e1f53445c628bed70e908c4285769b8630"
SOURCE_SHA = "6977652f434010eb5e83b38e02c0a1ce65316f9b8750931158c3c3fbb7bc1aa1"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def preflight(raw):
    def object_pairs(items):
        result = dict(items)
        require(len(result)==len(items), "duplicate key")
        return result

    def number(value):
        n = float(value)
        require(math.isfinite(n), "nonfinite or overflowing number")
        return n

    def integer(value):
        n = int(value)
        # The downstream comparison uses math.isfinite and math.isclose on numeric probes.
        require(math.isfinite(float(n)), "integer outside comparison range")
        return n

    doc = json.loads(raw.decode("utf8"),object_pairs_hook=object_pairs,
                     parse_float=number,parse_constant=number,parse_int=integer)
    require(isinstance(doc,dict) and doc.get("schema")=="lab124-authored-claims-v1", "claim schema")
    require(isinstance(doc.get("claims"),list) and doc["claims"], "expected at least one claim")
    seen = set()
    for claim in doc["claims"]:
        require(isinstance(claim,dict), "claim must be an object")
        for key in ("id","text"):
            require(isinstance(claim.get(key),str) and claim[key].strip(), "missing claim ID or text")
        require(claim["id"] not in seen, "duplicate claim ID")
        seen.add(claim["id"])
        require(isinstance(claim.get("probes"),list), "expected probes list")
        for probe in claim["probes"]:
            require(isinstance(probe,dict) and isinstance(probe.get("fact"),str) and probe["fact"].strip(),
                    "expected fact name")
            require("expected" in probe and type(probe["expected"]) in (int,float,bool,type(None)),
                    "expected a number, boolean or null")
    return len(doc["claims"])


def run(cases,out):
    require(not out.exists(), "choose a new output directory")
    require(sha256(ENGINE.read_bytes()).hexdigest()==ENGINE_SHA, "unexpected check program")
    require(sha256((BASE/"source-lock-v1.json").read_bytes()).hexdigest()==SOURCE_SHA, "unexpected source lock")
    raw = cases.read_bytes()
    n = preflight(raw)
    with TemporaryDirectory() as td:
        sample = Path(td)/"claims.json"
        sample.write_bytes(raw)
        folder = Path(td)/"checked"
        proc = subprocess.run([sys.executable,"-I","-S","-B","-X","utf8",ENGINE,
                               "--cases",sample,"--out",folder],capture_output=True,timeout=60)
        require(proc.returncode==0,proc.stderr.decode("utf8","replace").strip())
        result = json.loads((folder/"report.json").read_bytes())
        require(result["cases_sha256"]==sha256(raw).hexdigest() and len(result["claims"])==n,"wrong input")
        require(result["source_lock_sha256"]==SOURCE_SHA and
                sha256((folder/"reporting_v1.py").read_bytes()).hexdigest()==ENGINE_SHA,"engine identity changed")
        out.mkdir(parents=True,exist_ok=False)
        for name in ("claims-input.json","reporting_v1.py","report.json"):
            (out/name).write_bytes((folder/name).read_bytes())
        (out/"check_claims.py").write_bytes(Path(__file__).read_bytes())
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases",type=Path,default=BASE/"claims-v1.json")
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    try:
        report=run(args.cases,args.out)
    except (OSError,ValueError,OverflowError,RecursionError,subprocess.TimeoutExpired) as exc:
        print(str(exc),file=sys.stderr)
        raise SystemExit(2)
    print(json.dumps(dict(claims=len(report["claims"]),semantic_status="not_evaluated",
                          matched=sum(r["numeric_status"]=="matched" for r in report["claims"]))))
