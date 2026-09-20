"""Verify saved Lab60 inputs, metadata and numerics with standard-library algebra."""
import argparse
import json
from pathlib import Path
import oracle


def verify(directory):
    directory=Path(directory).resolve()
    if (directory/"failure.json").exists():
        raise ValueError("failed run is not a complete passed report")
    report=json.loads((directory/"report.json").read_text(encoding="utf-8"))
    identity=json.loads((directory/"identity.json").read_text(encoding="utf-8"))
    expected_fields={"schema","status","identity","fixture","observations","finite_differences","core_checks","execution"}
    if set(report)!=expected_fields or report["schema"]!="lab60-report-v1" or report["status"]!="passed":
        raise ValueError("unsupported or incomplete report schema/status")
    actual_identity=oracle.identity_bundle()
    if identity!=actual_identity or report["identity"]!=identity:
        raise ValueError("source/software/roles/reduction identity mismatch")
    fixture=oracle.load_fixture()
    if report["fixture"]!=fixture:
        raise ValueError("ordered fixture/configuration mismatch")
    expected=oracle.expected(fixture)
    oracle.compare(report["observations"],expected,atol=1e-12)
    fd=oracle.difference_records(fixture,report["observations"])
    oracle.compare(report["finite_differences"],fd,atol=1e-12)
    results=oracle.core_checks(report["observations"],expected,fd)
    if report["core_checks"]!=results:
        raise ValueError("core check records mismatch")
    required_execution={"autograd_calls":15,"distinct_difference_coordinates":6,
                        "difference_scalar_evaluations":12,"optimizer_steps":0,
                        "critic_updates":0,"random_draws":0}
    if report["execution"]!=required_execution:
        raise ValueError("execution scope mismatch")
    return {"status":"verified","core_checks":len(results),"saved_autograd_calls":15,
            "autograd_calls_in_verifier":0,"training_or_sampling":False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir")
    args=parser.parse_args()
    print(json.dumps(verify(args.output_dir)))


if __name__=="__main__":
    main()
