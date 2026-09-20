"""Author checks against a frozen run; all mutations remain in memory."""
from pathlib import Path
from copy import deepcopy
import json
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
lab = root / "labs/52-diffusion-language"
run = lab / "runs/cpu-fixed-v1"
sys.path.insert(0, str(lab))
import verify_saved

report = json.loads((run / "report.json").read_text(encoding="utf-8"))
fixture = json.loads((run / "fixture.json").read_text(encoding="utf-8"))
verified = verify_saved.verify_directory(run)
assert "torch" not in sys.modules
tampered = []
def reject(name, change_report=None, change_fixture=None):
    r, f = deepcopy(report), deepcopy(fixture)
    if change_report:
        change_report(r)
    if change_fixture:
        change_fixture(f)
    try:
        verify_saved.verify_payload(r, f)
    except (ValueError, TypeError, KeyError) as error:
        tampered.append({"name": name, "rejected": True, "reason": str(error)})
    else:
        raise AssertionError(name + " mutation accepted")

reject("unknown_report_field", lambda r: r.update(extra=1))
reject("missing_configuration_field", lambda r: r["configuration"].pop("gradient_coordinates"))
reject("changed_configuration_count", lambda r: r["configuration"].update(main_parameters=99))
reject("source_identity", lambda r: r["provenance"]["sources"]["oracle.py"].update(sha256="0" * 64))
reject("check_names", lambda r: r["checks"].pop())
reject("fixture_tape", change_fixture=lambda f: f["decoding"]["uniform_tapes"]["candidate_tokens"][0][0].__setitem__(1, .999))
reject("forward_value", lambda r: r["training"][0]["values"].update(loss=0.0))
reject("gradient_value", lambda r: r["training"][0]["gradients"]["E"].__setitem__(0, 1.0))
reject("unknown_training_field", lambda r: r["training"][0].update(other=True))
reject("jacobian_shape", lambda r: r["jacobians"][0].update(shape=[7, 5, 2, 7, 3]))
reject("joint_oracle_probability", lambda r: r["exact_oracles"]["confidence"].update(tv="0"))
reject("trajectory_candidate", lambda r: r["trajectories"][0]["steps"][0]["candidates"][0].__setitem__(4, 2))
reject("trajectory_budget", lambda r: r["trajectories"][0]["steps"][0]["budgets"].__setitem__(1, 2))
reject("trajectory_fixed_eos", lambda r: r["trajectories"][0]["final_ids"][1].__setitem__(5, 0))
reject("secondary_parameter", lambda r: r["secondary"]["fixture"]["parameters"]["Wq"]["values_row_major"].__setitem__(0, 1.0))

outside = subprocess.run([sys.executable, "-B", "-X", "utf8", str(lab / "run.py")], cwd=root.parent, text=True, encoding="utf-8", capture_output=True)
assert outside.returncode == 0, outside.stderr
refusal = subprocess.run([sys.executable, "-B", "-X", "utf8", str(lab / "run.py"), "--output", str(run)], cwd=root.parent, text=True, encoding="utf-8", capture_output=True)
assert refusal.returncode != 0 and "Refusing to overwrite" in refusal.stderr
output = root / "research/reading/diffusion-language-drafts/lab52-author-checks.json"
output.parent.mkdir(parents=True, exist_ok=True)
if output.exists():
    raise FileExistsError(output)
output.write_text(json.dumps({"status": "passed", "saved_replay": verified, "verifier_imported_torch": False,
                              "tamper_rejections": tampered, "outside_cwd": json.loads(outside.stdout),
                              "existing_run_refused": True, "mutation_scope": "deep copies in memory only; frozen run not edited"}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"saved_replay": verified, "tamper_cases": len(tampered), "outside_cwd": "passed", "existing_run_refused": True}, ensure_ascii=False))
