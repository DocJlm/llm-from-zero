"""Replay the published offline summary command. No model or network."""
from collections import Counter
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOC = ROOT/"docs/zh-cn/course/13-inference-deployment/benchmark.md"
META = HERE/"part13-bundle.json"
RECORD = HERE/"part13-model-run.json"
EXP = ROOT/json.loads(META.read_bytes())["archive"]
CPU = ROOT/"docs/public/labs/inference-cpu-record/inference-cpu-record.zip"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def listing(kind):
    source = DOC.read_text("utf8").split("{#queue-replay}",1)[1].split("\n## 10",1)[0]
    marker = chr(96)*3
    return source.split(marker+kind+"\n",1)[1].split(marker,1)[0]


def sweep(spans,duration):
    # Half-open intervals. A job leaving and another arriving at the same
    # instant do not overlap. Retain time with no tasks, including teardown.
    changes = Counter({0:0,duration:0})
    for start,end in spans:
        assert 0<=start<=end<=duration
        changes[start]+=1
        changes[end]-=1
    active, start = 0,0
    times = Counter()
    for end,delta in sorted(changes.items()):
        assert active>=0
        if end>start:
            times[active]+=end-start
        active+=delta
        start=end
    assert active==0 and isclose(sum(times.values()),duration)
    area = sum(k*dt for k,dt in times.items())
    assert isclose(area,sum(y-x for x,y in spans),abs_tol=1e-9)
    return dict(seconds_by_count=dict(sorted(times.items())),peak=max(times),area=area,mean=area/duration)


def verify_round(attempt,group,tasks):
    loc = attempt/group["path"]
    begin,finish = read(loc/"round-start.json"),read(loc/"round-finish.json")
    rid = group["id"]
    assert begin["round_id"]==finish["round_id"]==rid
    assert begin["planned_tasks"]==[r["id"] for r in tasks]
    assert finish["state"]=="finished" and group["protocol_completed"]==len(tasks)==6
    window = group["duration_seconds"]
    assert finish["duration_seconds"]==window
    records,waiting,children = [],[],[]
    for row in tasks:
        folder = attempt/row["path"]
        launch,outer = read(folder/"launch.json"),read(folder/"outer-result.json")
        assert row["protocol_complete"] and row["server_arrival_time"] is None
        assert outer["task_id"]==launch["task_id"]==row["id"]
        assert outer["inner_result_identity"]["sha256"]==digest(folder/"client/result.json")
        keys = ("submitted","worker_started","subprocess_call","subprocess_return","terminal")
        offsets = [outer[k+"_offset_seconds"] for k in keys]
        assert offsets==sorted(offsets) and offsets[-1]<=window
        a,b,c,d,e = offsets
        assert [a,b]==[launch[k+"_offset_seconds"] for k in keys[:2]]
        for name,delta in zip(["queue_seconds","worker_setup_seconds","child_outer_seconds","task_total_seconds"],
                              [b-a,c-b,d-c,e-a],strict=True):
            assert isclose(outer[name],delta,abs_tol=1e-9)
            if name!="worker_setup_seconds": assert row["timings"][name]==outer[name]
        waiting.append((a,b))
        children.append((c,d))
        records.append(dict(id=row["id"],offsets=dict(zip(keys,offsets)),wait=b-a))
    queue,subprocesses = sweep(waiting,window),sweep(children,window)
    assert subprocesses["peak"]==begin["concurrency"]==group["concurrency"]
    assert isclose(queue["area"],sum(r["timings"]["queue_seconds"] for r in tasks))
    return dict(id=rid,limit=begin["concurrency"],window=window,waiting=queue,subprocess_calls=subprocesses,
                mean_wait=queue["area"]/6,records=records)


def run(tmp):
    meta,reference = read(META),read(RECORD)
    assert digest(CPU)==reference["artifact_sha256"] and digest(EXP)==meta["sha256"]
    for archive in (EXP,CPU):
        with ZipFile(archive) as z:
            assert len(set(z.namelist()))==len(z.namelist()) and not z.testzip()
            assert all((tmp/n).resolve().is_relative_to(tmp) for n in z.namelist())
            z.extractall(tmp)
    course = tmp/"inference-experiments"
    assert all(digest(course/p)==h for p,h in meta["members"].items())
    folder = tmp/"inference-cpu-record"
    attempt = folder/"attempt"
    previous = read(folder/"summary.json")
    plan = read(attempt/"plan.json")
    for name in ("run.py","summary.py"):
        f = "labs/81-inference-benchmark/"+name
        assert digest(course/f)==plan["sources"][f.replace("/","\\")]["sha256"]
    command, = [line.split() for line in DOC.read_text("utf8").splitlines()
                if line.startswith("python inference-experiments/") and line.endswith("my-cpu-summary.json")]
    assert command[1:]==["inference-experiments/labs/81-inference-benchmark/summary.py",
                         "--run","inference-cpu-record/attempt","--out","my-cpu-summary.json"]
    def launch(args):
        return subprocess.run([sys.executable,"-B","-X","utf8",*args],cwd=tmp,capture_output=True,timeout=60)
    summary = launch(command[1:])
    assert summary.returncode==0 and not summary.stderr,summary.stderr
    path = tmp/"my-cpu-summary.json"
    report = read(path)
    assert report["plan_sha256"]==digest(attempt/"plan.json")
    for key in ("tasks","rounds"):
        assert previous[key]==report[key],key
    script = tmp/"count_waiting.py"
    script.write_bytes(listing("python").encode())
    actual = launch([script.name])
    assert actual.returncode==0 and not actual.stderr,actual.stderr
    output = actual.stdout.decode().splitlines()
    assert output==listing("text").splitlines()
    rounds = [verify_round(attempt,g,[t for t in report["tasks"] if t["round_id"]==g["id"]])
              for g in report["rounds"]]
    for r,s,base in zip(rounds,output,reference["rounds"],strict=True):
        assert r["id"]==s.split()[0]==base["id"] and r["window"]==base["duration_seconds"]
        assert [round(x,3) for x in (r["waiting"]["area"],r["mean_wait"],r["waiting"]["mean"])]==list(map(float,s.split()[1:]))
    for missing in ("queue","task","window"):
        changed = read(path)
        if missing=="queue": changed["tasks"][1]["timings"]["queue_seconds"]=None
        if missing=="task": changed["tasks"].pop(0)
        if missing=="window": changed["rounds"][0]["duration_seconds"]=None
        path.write_text(json.dumps(changed),"utf8")
        failed = launch([script.name])
        assert failed.returncode!=0 and "ValueError: R01 缺记录" in failed.stderr.decode("utf8") and not failed.stdout
        path.write_bytes(json.dumps(report).encode())
    assert sweep([(0,1),(1,2),(1,1)],3)["peak"]==1
    return dict(python=platform.python_version(),inputs={p.relative_to(ROOT).as_posix():digest(p) for p in
                [Path(__file__),DOC,META,RECORD,CPU,EXP]},command=command,listing=digest(script),output=output,
                rounds=rounds,rejected=["null wait","missing task","null duration"],
                scope="解压两包运行汇总与正文脚本，另按单轮偏移量分段积分。未重新生成回答、评分或重放网络。子进程调用区间仅代表父进程观察，未测服务器端队列。")


if __name__=="__main__":
    assert __debug__
    with TemporaryDirectory(prefix="复算 1311 ") as d:
        result = run(Path(d).resolve())
    path = Path(__file__).with_name("client-queue-data-"+result["python"]+".json")
    path.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(result["python"],result["output"],[g["waiting"]["peak"] for g in result["rounds"]])
