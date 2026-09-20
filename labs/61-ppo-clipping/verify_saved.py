"""Rebuild saved formulas and verify identities with stdlib; no backward/steps."""
import argparse
import copy
import json
from pathlib import Path
import protocol

LEGACY_TOOL={"path":"labs/61-ppo-clipping/verify_saved.py","bytes":1316,
             "sha256":"beafe261bfcd035e582186ef03eb4c8115d6997c858c8dc72c838c68a94096bc"}
ARCHIVE=protocol.HERE/"archived-source"/"cpu-formal-v1"/"verify_saved.py"


def verify_generation(report):
    """Map only the exact historical verifier; numerical sources stay unchanged."""
    current=protocol.identity(Path(__file__).resolve())
    mapped=copy.deepcopy(report)
    rows=mapped.get("sources")
    if type(rows) is not list or len(rows)!=len(protocol.SOURCE_NAMES):
        raise ValueError("Exact source inventory required before archive mapping")
    generated=rows[-1]
    archive=None
    if protocol.canonical(generated)==protocol.canonical(LEGACY_TOOL):
        archive=protocol.identity(ARCHIVE)
        if archive["bytes"]!=LEGACY_TOOL["bytes"] or archive["sha256"]!=LEGACY_TOOL["sha256"]:
            raise ValueError("Historical verifier archive identity")
        mapped["sources"][-1]=current
    elif protocol.canonical(generated)!=protocol.canonical(current):
        raise ValueError("Unknown generating verifier identity")
    verified=protocol.verify(mapped)
    return verified,{"generating_verifier":generated,"current_verifier":current,
                     "historical_archive":archive,"report_rewritten":False}


def main():
    p=argparse.ArgumentParser();p.add_argument("output_dir",type=Path);args=p.parse_args()
    output=args.output_dir.resolve()
    path=output/"report.json"
    report=json.loads(path.read_text(encoding="utf-8"))
    checks,mapping=verify_generation(report)
    storage=json.loads((output/"storage-checks.json").read_text(encoding="utf-8"))
    if set(storage)!={"status","checks","check_count","report","counter"}:raise ValueError("Storage schema")
    if storage["status"]!="passed" or storage["check_count"]!=9:raise ValueError("Storage check count")
    if [row["name"] for row in storage["checks"]]!=checks["checks"][23:]:raise ValueError("Storage check names")
    if any(row["status"]!="passed" for row in storage["checks"]):raise ValueError("Storage not passed")
    if storage["report"]!=protocol.identity(path) or storage["counter"]!={"autograd_calls":5}:raise ValueError("Storage report identity")
    print(json.dumps({"status":"verified","report":protocol.identity(path),"mechanism_checks":checks["check_count"],
                      "mode":"stdlib-formula-reconstruction-no-backward","new_optimizer_steps":0,
                      "verifier_identity":mapping},ensure_ascii=False))


if __name__=="__main__":main()
