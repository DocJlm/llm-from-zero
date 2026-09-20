"""One fixed dense-reference/owner-dispatch comparison, or read-only saved-array validation."""
if not __debug__:
    raise RuntimeError("Lab76 requires normal Python execution; -O is unsupported")

import argparse
import platform
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

import protocol


def now():
    return datetime.now(timezone.utc).isoformat()


def execute(output):
    directory = Path(output).resolve()
    directory.mkdir(parents=True, exist_ok=False)
    zero_fields = ("updates", "rng_calls", "router_or_topk_calls", "finite_differences",
                   "special_function_calls", "actual_communication_calls", "benchmark_calls")
    report = {"schema":"lab76-report-v1", "complete":False, "stage":"preflight", "started_at":now(),
        "environment":{"python":sys.version,"executable":sys.executable,"platform":platform.platform(),"working_directory":str(Path.cwd())},
        "meaning":"Single logical-owner fixture; real CPU numerical paths, zero real network, no throughput or quality claim.",
        "sources":{},"config":{},"reference":{},"candidate":{},"checks":[],"comparisons":[],
        "calls":{"paths":{name:{phase:{"attempted":0,"completed":0} for phase in ("forward","backward")}
                            for name in ("reference","candidate")},
                 "autograd":{"attempted":0,"completed":0}, "analytic_backward":{"attempted":0,"completed":0},
                 "zero_work":dict.fromkeys(zero_fields,0)},
        "metadata":{"X":[4,2],"W":[4,2,2],"G":[4,2],"P":[4,4],"Y":[4,2],"dX":[4,2],"dW":[4,2,2],
                    "unique_parameter_scalars":16,"original_tokens":4,"routes":8,"token_owner":[0,0,1,1],"expert_owner":[0,0,1,1],
                    "W_axes":"expert,out,in","loss_reduction":"sum, no mean denominator","router_gradient":False}}

    def persist():
        protocol.write_json(directory / "progress.json", report)

    def path_call(name, phase, function, *args):
        report["stage"] = name + ":" + phase
        calls = report["calls"]["paths"][name][phase]
        calls["attempted"] += 1
        persist()
        value = function(*args)
        calls["completed"] += 1
        persist()
        return value

    try:
        persist()
        report["sources"] = protocol.source_identities()
        config, raw = protocol.load_config()
        report["config"] = config
        report["input_identity"] = protocol.digest(raw)
        with (directory / "input.json").open("xb") as stream:
            stream.write(raw)
        import checks
        checks.configuration(config, report["checks"])
        persist()
        # Module import defines functions only. Torch is imported inside the one reference forward call.
        import reference
        import candidate
        fixture = config["fixed_routes_linear_experts"]
        state = path_call("reference", "forward", reference.forward, fixture, report["reference"], persist)
        path_call("reference", "backward", reference.backward, state, report["reference"], report["calls"]["autograd"], persist)
        del state
        path_call("candidate", "forward", candidate.forward, fixture, report["candidate"], persist)

        # One analytic backward is also one candidate backward; these are two views of the same call.
        def analytic():
            report["calls"]["analytic_backward"]["attempted"] += 1
            persist()
            candidate.backward(fixture, report["candidate"], persist)
            report["calls"]["analytic_backward"]["completed"] += 1
            persist()
        path_call("candidate", "backward", analytic)

        report["stage"] = "saved_relations_and_pairs"
        by_direction = {}
        for message in report["candidate"]["transfers"]:
            totals = by_direction.setdefault(message["direction"], {"vector":0,"weight":0,"total":0,"remote_records":0})
            totals["vector"] += message["vector_send_bytes"]
            totals["weight"] += message["weight_send_bytes"]
            totals["total"] += message["total_send_bytes"]
            totals["remote_records"] += int(message["remote"])
        report["logical_payload"] = {"by_direction":by_direction,
            "vector_bytes":sum(v["vector"] for v in by_direction.values()),
            "fixed_weight_bytes":sum(v["weight"] for v in by_direction.values()),
            "total_remote_send_bytes":sum(v["total"] for v in by_direction.values()),
            "actual_network_calls":0,"excluded":config["logical_remote_send_payload_not_network_measurement"]["excluded"]}
        persist()
        checks.postprocess(report, report["checks"], report["comparisons"], protocol.source_identities(), protocol.digest(raw))
        persist()
        report["complete"] = True
        report["stage"] = "complete"
        report["finished_at"] = now()
        persist()
        protocol.write_json(directory / "report.json", report, exclusive=True)
        protocol.require((directory / "report.json").read_bytes() == (directory / "progress.json").read_bytes(), "Final report/progress differ")
        artifacts = {name:protocol.digest((directory / name).read_bytes()) for name in ("input.json","report.json","progress.json")}
        protocol.write_json(directory / "manifest.json", {"schema":"lab76-manifest-v1","complete":True,
                            "sources":report["sources"],"artifacts":artifacts}, exclusive=True)
        return {"complete":True,"directory":str(directory),"forward":2,"backward":2,"autograd":1,
                "updates":0,"scalar_pairs":33,"logical_remote_send_bytes":report["logical_payload"]["total_remote_send_bytes"]}
    except BaseException as error:
        report["failed_stage"] = report["stage"]
        report["stage"] = "failed"
        report["complete"] = False
        report["finished_at"] = now()
        report["failure"] = {"type":type(error).__name__,"message":str(error),"stage":report["failed_stage"],
                             "calls":report["calls"],"traceback":traceback.format_exc()}
        try:
            protocol.write_json(directory / "failure.json", report["failure"])
        except BaseException as saving:
            print("Could not save failure marker: " + repr(saving), file=sys.stderr)
        try:
            persist()
        except BaseException as saving:
            print("Could not save last progress: " + repr(saving), file=sys.stderr)
        raise


def main():
    parser=argparse.ArgumentParser(description="One fixed expert-dispatch fixture; no real network or training update")
    commands=parser.add_subparsers(dest="command",required=True)
    run=commands.add_parser("run",help="Use an entirely new output directory")
    run.add_argument("--output",required=True)
    verify=commands.add_parser("verify",help="Read source identities and saved arrays; no Torch or dispatch")
    verify.add_argument("--result",required=True)
    args=parser.parse_args()
    result=execute(args.output) if args.command=="run" else protocol.verify_saved(args.result)
    print(protocol.encode(result).decode("utf-8"),end="")


if __name__=="__main__":
    main()
