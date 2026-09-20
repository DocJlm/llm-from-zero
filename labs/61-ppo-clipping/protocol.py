"""Pinned fixture, report identities and stdlib saved reconstruction."""
import copy
import hashlib
import json
from pathlib import Path
import checks
import oracle

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FIXTURE_SHA="a3bd953f5b36fce844a7b282d5b2ecd18c72b7d0567a08af44bc434f81a00ef0"
DESIGN_SHA="7c94b3791d3da9359138a4a013c5eb789076162aa8c3af9ce1822749eb67190b"
SOURCE_NAMES=["fixture.json","mechanisms.py","oracle.py","checks.py","protocol.py","run_lab.py","verify_saved.py"]
PROVENANCE={"design":"research/reading/ppo-course-lab61-design.md",
            "fixture_design":"research/reading/ppo-course-lab61-fixture.json",
            "approval":"research/reading/ppo-course-lab61-approval.md",
            "design_freeze":"research/reading/ppo-course-design-freeze.json"}
REPORT_KEYS={"schema","status","started_utc","finished_utc","command","environment","sources",
             "provenance","fixture","results","verification","scope"}
SCOPE={"kind":"fixed-mechanism-probes-not-training","valid_actions":6,"parameter_count":2,
       "snapshots":3,"optimizer_steps":0,"critic_fit_steps":0,"rollout_samples":0,
       "autograd_calls":5,"finite_difference_coordinates":6,"named_checks":32}


def identity(path):
    path=Path(path);b=path.read_bytes()
    return {"path":path.relative_to(ROOT).as_posix(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False)


def fixture():
    path=HERE/"fixture.json"
    if identity(path)["sha256"]!=FIXTURE_SHA:raise ValueError("Fixed fixture bytes changed")
    if identity(ROOT/PROVENANCE["fixture_design"])["sha256"]!=FIXTURE_SHA:raise ValueError("Approved fixture changed")
    if identity(ROOT/PROVENANCE["design"])["sha256"]!=DESIGN_SHA:raise ValueError("Approved design changed")
    return json.loads(path.read_text(encoding="utf-8"))


def identities():
    return [identity(HERE/name) for name in SOURCE_NAMES],{k:identity(ROOT/p) for k,p in PROVENANCE.items()}


def make_output(path):
    path=Path(path).resolve()
    path.mkdir(parents=True,exist_ok=False)
    return path


def verify(report):
    if type(report) is not dict or set(report)!=REPORT_KEYS:raise ValueError("Report schema fields")
    if report["schema"]!="ppo-clipping-report-v1" or report["status"]!="passed":raise ValueError("Report schema/status")
    sources,provenance=identities()
    if canonical(report["sources"])!=canonical(sources):raise ValueError("Exact source identity/inventory")
    if canonical(report["provenance"])!=canonical(provenance):raise ValueError("Exact provenance identity/inventory")
    cfg=fixture()
    if canonical(report["fixture"])!=canonical(cfg):raise ValueError("Fixture identity/content")
    if canonical(report["scope"])!=canonical(SCOPE):raise ValueError("Scope/budget/denominator mismatch")
    env=report["environment"]
    if type(env) is not dict or set(env)!={"python","torch","device","dtype","threads"}:raise ValueError("Environment schema")
    if canonical({k:env[k] for k in ["device","dtype","threads"]})!=canonical({"device":"cpu","dtype":"float64","threads":1}):
        raise ValueError("Environment execution contract")
    if not isinstance(env["python"],str) or not env["python"].startswith("3.12."):raise ValueError("Python 3.12 required")
    if not isinstance(env["torch"],str) or not env["torch"].startswith("2.8."):raise ValueError("Torch 2.8 required")
    for key in ["started_utc","finished_utc"]:
        if not isinstance(report[key],str) or not report[key]:raise ValueError("Missing run time")
    if not isinstance(report["command"],list) or not report["command"] or not all(isinstance(x,str) for x in report["command"]):
        raise ValueError("Missing command")
    checks.close(report["results"],oracle.expected())
    verified=checks.numeric(report["results"],cfg)
    checks.close(report["verification"],verified)
    return verified


def storage_checks(report,output):
    observations=[]
    verify(report)
    observations.append({"name":checks.LABELS[23],"status":"passed"})
    def reject(index,mutate):
        changed=copy.deepcopy(report);mutate(changed)
        try:verify(changed)
        except (ValueError,AssertionError,KeyError,TypeError) as error:
            observations.append({"name":checks.LABELS[index-1],"status":"passed",
                                 "exception":type(error).__name__,"message":str(error)})
        else:raise AssertionError("Accepted changed report: "+checks.LABELS[index-1])
    reject(25,lambda r:r["fixture"]["packed"]["advantages"][0].__setitem__(0,3))
    reject(26,lambda r:r["results"]["roles"]["old_parameters"].__setitem__(0,.1))
    reject(27,lambda r:r["results"]["points"][1]["old_log_probability"][0].__setitem__(0,-.1))
    reject(28,lambda r:r["results"]["points"][2]["loss_gradient"].__setitem__(0,0.))
    reject(29,lambda r:r["environment"].__setitem__("dtype","float16"))
    reject(30,lambda r:r["sources"][0].__setitem__("path","somewhere/fixture.json"))
    reject(31,lambda r:r["scope"].__setitem__("valid_actions",8))
    marker=output/"overwrite-probe.txt"
    marker.write_text("fixed PPO report directory; no overwrite\n",encoding="utf-8")
    before=marker.read_bytes()
    try:make_output(output)
    except FileExistsError:
        if marker.read_bytes()!=before:raise AssertionError("Overwrite changed marker")
    else:raise AssertionError("Output overwrite allowed")
    observations.append({"name":checks.LABELS[31],"status":"passed","preserved_sha256":hashlib.sha256(before).hexdigest()})
    if [r["name"] for r in observations]!=checks.LABELS[23:]:raise AssertionError("Storage check inventory")
    return observations
