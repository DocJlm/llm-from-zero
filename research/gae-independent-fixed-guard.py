"""Four approved identity-only checks of root's fix; no author numerical suite."""
import ast
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/"labs/59-advantage-estimators"


def identity(path):
    b=path.read_bytes()
    return {"path":path.relative_to(ROOT).as_posix(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}


def main():
    path=LAB/"verify_saved.py"
    assert identity(path)["sha256"]=="560c1b68bf2ea578293d59905553b0bd609823eab17b7ee95e373b3912ba125a"
    old=ROOT/"research/reading/gae-independent-author-verifier-v1.py"
    assert identity(old)["sha256"]=="467aa84748369f862613e1418f6e93a087296f2047ffa58b2bee5bf0f277c230"
    report_path=LAB/"outputs/cpu-formal-v2/report.json"
    assert identity(report_path)["sha256"]=="2b601124b150a6fa5baa60438757ba7e6cdd91144f80655f23513d6ae298308b"
    design=ROOT/"research/reading/gae-independent-fixed-guard-design.md"
    assert identity(design)["sha256"]=="5f9e9176f3df527251ced213a3bf3c6e4c22b4d09ac290e9dd55a1412d32d102"
    output=ROOT/"research/reading/gae-independent-fixed-guard-results.json"
    assert not output.exists(),"Refuse to overwrite review result"
    report=json.loads(report_path.read_text(encoding="utf-8"))
    tree=ast.parse(path.read_text(encoding="utf-8"))
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="verify_identity")
    module=ast.Module(body=[node],type_ignores=[])
    namespace={"ROOT":ROOT,"HERE":LAB,"json":json,"hashlib":hashlib}
    exec(compile(ast.fix_missing_locations(module),str(path),"exec"),namespace)
    cases=[]
    cases.append(("original-positive-control",copy.deepcopy(report),True))
    changed=copy.deepcopy(report)
    changed.update(device="cuda",dtype="float16",threads=9)
    cases.append(("runtime-metadata-rejected",changed,False))
    changed=copy.deepcopy(report)
    changed["provenance"]={}
    cases.append(("missing-provenance-rejected",changed,False))
    changed=copy.deepcopy(report)
    i=next(i for i,row in enumerate(changed["sources"]) if Path(row["path"]).name=="mechanisms.py")
    changed["sources"][i]=identity(LAB/"outputs/cpu-formal-v1/sources/mechanisms.py")
    cases.append(("known-v1-source-rebinding-rejected",changed,False))
    rows=[]
    for name,variant,expected in cases:
        assert variant["results"]==report["results"] and variant["verification"]==report["verification"]
        try:
            namespace["verify_identity"](variant)
            observed={"accepted":True}
        except ValueError as error:
            observed={"accepted":False,"exception":"ValueError","message":str(error)}
        rows.append({"name":name,"expected_accept":expected,**observed,
                     "status":"passed" if observed["accepted"]==expected else "failed"})
    result={"schema":"gae-independent-fixed-guard-v1","created_utc":datetime.now(timezone.utc).isoformat(),
        "status":"passed" if all(row["status"]=="passed" for row in rows) else "failed",
        "design":identity(design),"script":identity(Path(__file__).resolve()),
        "fixed_verifier":identity(path),"historical_verifier":identity(old),"report":identity(report_path),
        "executed_function":"verify_identity","executed_lines":[node.lineno,node.end_lineno],
        "checks":rows,"check_count":4,
        "budget":{"sgd":0,"critic_fit":0,"backward":0,"author_suite_runs":0},
        "limits":["Only the four approved original variants; no general malicious-schema audit.",
                  "Complete 44-check saved-verification run reported by root, not repeated here."]}
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(result,file,ensure_ascii=False,indent=2);file.write("\n")
    print(json.dumps({"status":result["status"],"check_count":4,"output":identity(output)},ensure_ascii=False))
    assert result["status"]=="passed",rows


if __name__=="__main__":main()
