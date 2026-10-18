"""Read and verify saved Lab111 reports, including historical failures. Never rerun them."""
import argparse
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent


def main(argv=None):
    parser=argparse.ArgumentParser(description="读取并核对已有报告，不运行模型或重跑历史检查")
    parser.add_argument("--group",help="选择组；不指定则列出全部组")
    parser.add_argument("--case",type=int,help="组内编号，从1开始")
    parser.add_argument("--failures-only",action="store_true",help="只显示原记录中passed=false的条目")
    args=parser.parse_args(argv)
    try:
        index=json.loads((HERE/"a-evidence-index-v1.json").read_text(encoding="utf8"))
        groups={x["id"]:x for x in index["groups"]}
        if args.group is not None and args.group not in groups: raise ValueError("未知组；请先不带参数运行，查看组名")
        if args.case is not None and (args.group is None or args.failures_only): raise ValueError("--case需要--group，且不能与--failures-only同时使用")
        reports={}
        for name,record in groups.items():
            path=(HERE/record["report"]).resolve()
            if not path.is_relative_to((HERE/"results").resolve()): raise ValueError("报告路径必须位于本实验results目录")
            raw=path.read_bytes()
            if len(raw)!=record["bytes"] or hashlib.sha256(raw).hexdigest()!=record["sha256"]:
                raise ValueError(f"报告身份不匹配：{name}；请核查文件，不重新运行旧脚本覆盖它")
            reports[name]=json.loads(raw)
        output={"mode":"read_saved_evidence","verified_report_files":len(reports),"new_checks_run":0,"models_run":0,"files_written":0}
        if args.group is None:
            output["groups"]=[{k:r[k] for k in ("id","cases","recorded_passed","recorded_failed")} for r in index["groups"]]
            if args.failures_only: output["groups"]=[r for r in output["groups"] if r["recorded_failed"]]
        else:
            record=groups[args.group];report=reports[args.group]
            cases=report[record["cases_key"]] if record["cases_key"] is not None else [report]
            output.update(group=args.group,saved_scope=record["scope"],report=record["report"])
            if args.case is not None:
                if not 1<=args.case<=len(cases): raise ValueError(f"case编号须在1至{len(cases)}之间")
                output.update(case_number=args.case,saved_case=cases[args.case-1])
            elif args.failures_only:
                output["saved_failed_cases"]=[{"case_number":i+1,"saved_case":c} for i,c in enumerate(cases) if c.get("passed") is False]
            else:
                output["cases"]=[{"case_number":i+1,"name":c.get("name",args.group),"recorded_passed":c.get("passed")} for i,c in enumerate(cases)]
        print(json.dumps(output,ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,OSError,KeyError) as exc:
        parser.error(str(exc))


if __name__=="__main__":main()
