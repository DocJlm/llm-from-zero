"""Compare fresh CPU runs with lab reports and the two sets of browser downloads."""
from pathlib import Path
import json
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write
reader = __import__("numpy-cpu-reader")
BEFORE = read(HERE/"numpy-cpu-comparison.json")
STEM = "numpy-cpu-setup-"


def receipt(key):
    return read(HERE/(STEM+key+".json"))


def environment(work):
    py = work/"verified-cpu/Scripts/python.exe"
    check = subprocess.run([py,"-I","-B","-m","pip","check"],check=True,capture_output=True)
    assert b"No broken requirements found" in check.stdout
    reported = {}
    additions = {}
    for n in (139,140,141,150):
        r = read(work/f"errata-{n}.json")
        assert r["environment"]["python_full_version"]=="3.13.7"
        filename = "requirements.txt" if n==150 else "requirements-cpu.txt"
        base = Path(str(n))/reader.cases.CASES[n][1]/filename
        assert digest(work/"corrected"/base)==digest(work/"reader"/base)
        additions[n] = []
        for item in r["install"]:
            detail = item["metadata"]
            name = detail["name"].lower().replace("-","_")
            assert name not in reported
            additions[n].append(name)
            sha = item["download_info"]["archive_info"]["hashes"]["sha256"]
            reported[name] = dict(version=detail["version"],sha256=sha)
    assert len(additions[139])==11 and not additions[140] and not additions[141] and additions[150]==["pillow"]
    for name,version in [("numpy","2.3.5"),("torch","2.9.1+cpu"),("pillow","12.3.0")]:
        assert reported[name]["version"]==version
        if name!="pillow":
            assert reported[name]["sha256"]==BEFORE["wheel_sha256"][name]
    installed = json.loads(subprocess.check_output([py,"-I","-B","-c",
        "import json,importlib.metadata as m;print(json.dumps({d.name.lower().replace('-','_'):d.version for d in m.distributions()}))"]))
    pip = installed.pop("pip")
    assert installed=={k:v["version"] for k,v in reported.items()}
    return dict(python="3.13.7",pip=pip,pip_check=check.stdout.decode().strip(),wheels=reported,
                new_packages={str(n):names for n,names in additions.items()})


def workflow(folder,n):
    long = n==150
    summary = read(folder/("workflow-result.json" if long else "workflow-results.json"))
    assert summary["passed"]
    commands = summary["commands"]
    assert len(commands)==(29 if long else 9)
    status = {}
    for i,cmd in enumerate(commands):
        label = cmd["label" if long else "name"]
        assert label not in status
        assert cmd==read(folder/(label+".status.json"))
        code = cmd["expected_exit" if long else "expected_exit_code"]
        assert cmd["exit_code"]==code==int(i==len(commands)-1)
        status[label] = code
    reason = (folder/(label+".log")).read_text("utf8").splitlines()[-1]
    if not long:
        assert reason=="ValueError: Output directory exists"
        keys = ("train_payload_exact","train_metrics_exact","generation_payload_exact","output_bytes_exact",
                "actual_read_isolation","expected_refusal")
        assert all(summary[k] for k in keys)
        return dict(steps=status,outcome={k:v for k,v in summary.items() if k not in ("sources","commands","scores")})
    assert "FileExistsError" in reason and "target-full-v1" in reason
    details = {}
    for arm in ("target","draft"):
        r = read(folder/(arm+"-check-v1/result.json"))
        assert r["passed"] and r["six_vs_two_plus_four_payload_exact"] and r["training_log_and_validation_exact"]
        details[arm] = {k:r[k] for k in ("tensor_count","exact_payload_sha256","six_vs_two_plus_four_payload_exact",
                                          "training_log_and_validation_exact")}
    gen = read(folder/"generation-check-v1/result.json")
    assert gen["passed"] and gen["completed_outputs_and_sampling_exact"]
    iso = read(folder/"isolation-v1/result.json")
    assert iso["passed"] and not iso["training_and_generation_test_answers_opened"]
    scores = read(folder/"score-greedy-v1/result.json")["all"]
    assert scores["requests"]==24 and scores["protocol_ok"]==scores["card_correct"]==0
    return dict(steps=status,training=details,outputs_and_sampling_equal=True,
                max_active_float_difference=gen["max_active_float_difference"],test_answers_opened=False,
                score=scores,expected_final_failure="FileExistsError",step_seconds=sum(c["seconds"] for c in commands))


def observations(data,n):
    if n==122:
        report = read(data/"122/labs/122-capability-project/results/my-reader-check/report.json")
        assert report["passed"] and report["generated_attempts"]==16 and report["optimizer_updates"]==0
        assert report==read(data/"122-1.out")
        assert all(x["rows"]==8 and x["max_logp_error"]==0 for x in report["results"].values())
        return report
    if n in (139,140,141):
        base = data/str(n)
        prior = BEFORE["cases"][str(n)]["model_check"]
        fresh, = base.glob("**/my-model-check/results.json")
        assert digest(fresh)==digest(base/prior["reference"])==prior["sha256"]
        return dict(matches_report=prior)
    if n==149:
        return workflow(data/"149/149-index-reuse/workflow-check",149)
    if n==150:
        return workflow(data/"150/workflow-new",150)
    assert n==198
    root = data/"198/answer-windows"
    new = root/"my-center-11"
    old = root/"observed/center-11"
    ref,actual = read(old/"run.json"),read(new/"run.json")
    del ref["train_seconds"],actual["train_seconds"]
    assert actual==ref
    for name,sha in actual["files"].items():
        assert digest(old/name)==digest(new/name)==sha
    return dict(seed=actual["seed"],layout=actual["layout"],ignore="train_seconds",files=actual["files"])


def audit(work):
    data = work/"reader"
    env = environment(work)
    browser = [receipt("browser-"+k) for k in ("normal","pages")]
    files = {r["path"]:r["sha256"] for r in receipt("downloads")["files"]}
    release = {r["name"]:r["sha256"] for r in receipt("release")["browser"]["saved"]}
    commit = receipt("stage")["commit"]
    result = {}
    for key,row in reader.PACK.items():
        n = int(key)
        sha = row["sha256"]
        url = row["archive"]
        assert sha==files[url]==digest(data/(key+".zip"))==digest(work/"corrected"/(key+".zip"))
        assert sha==digest(ROOT/"docs/public"/url)
        blocks = []
        for i,page in enumerate(browser):
            assert page["source"]==commit and page["driver"]==digest(HERE/(STEM+"browser.py"))
            visit, = [v for v in page["visits"] if v["lab"]==n]
            assert sha==(release[Path(url).name] if i==1 and n==122 else visit["download_sha256"])
            blocks.append(visit["block"])
        assert blocks[0]==blocks[1]
        calls = read(data/f"{key}-commands.json")
        assert [c["command"] for c in calls]==[reader.PREFLIGHT,*reader.SHORT.get(n,reader.cases.CASES[n][2])]
        for i,c in enumerate(calls):
            assert c["exit_code"]==0 and not c["stderr_bytes"]
            assert digest(data/f"{key}-{i}.out")==c["stdout"] and not (data/f"{key}-{i}.err").stat().st_size
        assert (data/f"{key}-0.out").read_bytes().strip()==b"[0 1 2]"
        result[key] = dict(sha256=sha,commands=calls,verification=observations(data,n))
    failed = work/"corrected/150/workflow-new"
    assert not (failed/"workflow-result.json").exists()
    partial = sorted(p.name.removesuffix(".status.json") for p in failed.glob("*.status.json"))
    assert len(partial)<29 and set(partial)<=set(result["150"]["verification"]["steps"])
    addresses = receipt("urls")["addresses"]
    assert addresses["transport"]==receipt("payload")["gzip_sha256"] and not addresses["online"]
    dest = HERE/(STEM+"cpu.json")
    output = dict(source=commit,driver=digest(Path(__file__)),runner=digest(Path(reader.__file__)),
                  package_receipt=digest(HERE/"numpy-cpu-pack.json"),environment=env,
                  partial_first_150=dict(timeout_seconds=360,status_files=partial),fresh=result)
    if dest.exists():
        assert output==read(dest)
    else:
        write(dest,output)
    print(commit,len(result),len(partial),addresses["checks"])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    audit(Path(sys.argv[1]).resolve(strict=True))
