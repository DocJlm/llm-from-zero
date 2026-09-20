"""Run the approved fixed probes once. Zero optimizer/critic/sampling steps."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import platform
import sys
import traceback
import torch
import checks
import mechanisms
import protocol


def write_new(path,value):
    with path.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(value,file,ensure_ascii=False,indent=2);file.write("\n")


def main():
    p=argparse.ArgumentParser();p.add_argument("--output-dir",type=Path,required=True);args=p.parse_args()
    output=protocol.make_output(args.output_dir)
    counter={"autograd_calls":0}
    started=datetime.now(timezone.utc).isoformat()
    context={"started_utc":started,"command":sys.argv,"counter":counter}
    data=None
    try:
        cfg=protocol.fixture();sources,provenance=protocol.identities()
        context.update(fixture=cfg,sources=sources,provenance=provenance)
        data=mechanisms.compute(cfg,counter)
        verification=checks.numeric(data,cfg)
        report={"schema":"ppo-clipping-report-v1","status":"passed","started_utc":started,
            "finished_utc":datetime.now(timezone.utc).isoformat(),"command":sys.argv,
            "environment":{"python":platform.python_version(),"torch":torch.__version__,
                           "device":"cpu","dtype":"float64","threads":1},
            "sources":sources,"provenance":provenance,"fixture":cfg,"results":data,
            "verification":verification,"scope":protocol.SCOPE.copy()}
        storage=protocol.storage_checks(report,output)
        report["finished_utc"]=datetime.now(timezone.utc).isoformat()
        write_new(output/"report.json",report)
        write_new(output/"storage-checks.json",{"status":"passed","checks":storage,"check_count":len(storage),
            "report":protocol.identity(output/"report.json"),"counter":counter.copy()})
        print(json.dumps({"status":"passed","report":protocol.identity(output/"report.json"),
                          "checks":32,"autograd_calls":counter["autograd_calls"],"optimizer_steps":0,
                          "finite_difference_coordinates":6,
                          "max_finite_difference_error":verification["max_finite_difference_error"]},ensure_ascii=False))
    except Exception:
        write_new(output/"failure.json",{"status":"failed","context":context,"results":data,
            "failed_utc":datetime.now(timezone.utc).isoformat(),"traceback":traceback.format_exc()})
        raise


if __name__=="__main__":main()
