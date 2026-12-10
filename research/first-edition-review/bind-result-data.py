"""Run the reader's version probe against the actual archive and replay Lab93."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from hashlib import sha256
from part17_reader_zip import ROOT, HERE, digest, read, write

DOC = ROOT/"docs/zh-cn/course/15-applications/agent-control-loop.md"
META = HERE/"part15-control-bundle.json"
LAB = "labs/93-agent-control"
BASE = "b870c50e0"


def listing(language):
    section = DOC.read_text("utf8").split("{#bind-replay}",1)[1].split("### 7.4",1)[0]
    fence = chr(96)*3
    return section.split(fence+language+"\n",1)[1].split(fence,1)[0]


def unpack(work):
    now = read(META)
    old = json.loads(subprocess.check_output(["git","show",BASE+":"+META.relative_to(ROOT).as_posix()],cwd=ROOT))
    assert set(now["members"])==set(old["members"])
    changed = [f for f,h in now["members"].items() if old["members"][f]!=h]
    assert changed==[DOC.relative_to(ROOT).as_posix()]
    archive = ROOT/now["archive"]
    assert digest(archive)==now["sha256"] and archive.stat().st_size==now["bytes"]
    with ZipFile(archive) as z:
        assert len(z.namelist())==len(now["members"])==943
        for name,h in now["members"].items():
            b=z.read("assistant-workbook/"+name)
            assert sha256(b).hexdigest()==h
            target=work/name
            assert target.resolve().is_relative_to(work)
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open("xb") as f:
                f.write(b)
    assert (work/changed[0]).read_bytes()==DOC.read_bytes()
    return dict(archive=now["sha256"],old_archive=old["sha256"],members=len(now["members"]),changed=changed)


def replay(work):
    def run(*args):
        return subprocess.check_output([sys.executable,"-B","-X","utf8",*args],cwd=work,timeout=240).decode()
    file=work/"follow_record.py"
    file.write_bytes(listing("python").encode())
    output=run(file.name).splitlines()
    assert output==listing("text").splitlines()
    modified=listing("python").replace('found["revision"] = "v2"','found["doc_id"] = "T01"')
    (work/"change_id.py").write_bytes(modified.encode())
    other=run("change_id.py").splitlines()
    assert other==[output[0],output[0].replace("原样","改版").replace("T04","T01"),output[2]]
    run(LAB+"/test_controller.py","--report","lab93-tests.json")
    tests=read(work/"lab93-tests.json")
    assert tests["successful"] and tests["groups"]==7 and not tests["errors"] and not tests["failures"]
    lab=work/LAB
    old=lab/"results/reference-v1"
    recent=lab/"results/my-run"
    message=json.loads(run(LAB+"/replay.py","--output",str(recent)))
    result=read(recent/"report.json")
    expected=read(old/"report.json")
    assert digest(recent/"report.json")==message["report"]["sha256"]
    for key in ("groups","input_freeze_identity","execution_scope","author_review_summary","invalid_diagnostics"):
        assert result[key]==expected[key],key
    assert message["runs"]==70 and message["model_requests"]==0
    assert message["invalid_diagnostics"]==dict(cases=20,matches_design=20)
    exact=timed=0
    snapshots={}
    paths={a["path"] for a in expected["artifacts"]}
    assert paths=={a["path"] for a in result["artifacts"]}
    assert len(paths)==len(result["artifacts"])
    for row in result["artifacts"]:
        name=row["path"]
        a,b=old/name,recent/name
        assert digest(b)==row["sha256"]
        if name.endswith("/run.json"):
            x,y=read(a),read(b)
            assert x.pop("wall_seconds")>=0 and y.pop("wall_seconds")>=0
            assert x==y,name
            timed+=1
        elif name in ("code/README.md","code/test_controller.py"):
            assert b.read_bytes()==(lab/b.name).read_bytes()
            original = subprocess.check_output(["git","show","be09256b1:"+LAB+"/results/reference-v1/"+name],cwd=ROOT)
            assert a.read_bytes()==original and digest(a)!=digest(b)
            if b.suffix==".py":
                insertion=b"        parent.mkdir(exist_ok=True)\n"
                assert b.read_bytes().replace(insertion,b"")==original
            else:
                additions=[s for s in b.read_text("utf8").splitlines() if s and s not in original.decode().splitlines()]
                assert len(additions)==2 and additions[0].startswith("配套课程") and additions[1].startswith("逐run的wall_seconds")
                assert [s for s in b.read_text("utf8").splitlines() if s and s not in additions]==[s for s in original.decode().splitlines() if s]
            snapshots[name]=dict(reference=digest(a),current=digest(b))
        else:
            assert a.read_bytes()==b.read_bytes(),name
            exact+=1
    assert timed==70 and len(snapshots)==2
    return dict(code=digest(file),output=output,change_id=other,tests=tests,environment=result["environment"],snapshots=snapshots,
                groups=result["groups"],diagnostics=result["invalid_diagnostics"],wall_seconds=result["wall_seconds"],
                exact_files=exact,runs_except_wall_seconds=timed,report_sha256=message["report"]["sha256"])


def probe(work):
    lab=work/LAB
    sys.path.insert(0,str(lab))
    import controller
    assert Path(controller.__file__).resolve()==lab/"controller.py"
    policy=controller.FixedWorkflow(read(lab/"workflow-policy.json"))
    runs=lab/"results/reference-v1/runs"
    def call(messages):
        return policy({"messages":messages,"request_id":"exercise"})["raw"]
    records={}
    for name in ("W01","W02","W03"):
        d=runs/name
        messages=read(d/"requests/d02.json")
        raw=call(messages)
        assert raw==(d/"raw/d02.txt").read_bytes()
        found=json.loads(messages[1]["content"])["observations"][-1]["return"]["result"]
        records[name]=dict(observed=found,next_proposal=json.loads(raw))
    assert records["W03"]["next_proposal"]["answer"]["status"]=="insufficient"
    docs=read(lab/"corpus.json")["documents"]
    actors=read(lab/"actors.json")["actors"]
    cases=[]
    for doc,revision,actor,want in [
            ("T04","v1","learner","record"),("T01","v1","learner","record"),
            ("T04","v2","learner","unavailable"),("T01","v2","learner","unavailable"),
            ("T04","v1","visitor","unavailable")]:
        path=runs/"W02/requests/d02.json"
        messages=read(path)
        view=json.loads(messages[1]["content"])
        found=view["observations"][-1]["return"]["result"]
        found.update(doc_id=doc,revision=revision)
        messages[1]["content"]=json.dumps(view)
        action=json.loads(call(messages))
        assert action["tool"]=="read_record"
        args=action["arguments"]
        assert args==dict(doc_id=doc,revision=revision)
        # Independent tool call on the corpus. No counterfactual return enters a controller.
        tools=controller.RecordTools(docs,actors[actor]["groups"])
        reply=tools.read_record(**args)
        assert reply["status"]==want
        if want=="unavailable":
            assert reply=={"status":want}
        else:
            assert reply["doc_id"]==doc and reply["revision"]==revision
        cases.append(dict(proposal_args=args,tool_actor=actor,reply=reply,diagnostic=tools.last_diagnostic))
    assert digest(path)==read(META)["members"][path.relative_to(work).as_posix()]
    return dict(saved=records,separate_calls=cases)


if __name__=="__main__":
    assert __debug__
    with TemporaryDirectory(prefix="读者包-") as tmp:
        folder=Path(tmp).resolve()
        result=dict(runner=digest(Path(__file__)),document=digest(DOC),package=unpack(folder),
                    replay=replay(folder),probe=probe(folder),
                    scope="在解压副本运行原七组检查、70 条轨迹、20 组输入诊断及正文练习。另改内存中的候选字段，独立调用读取函数，不将改写观察送进控制器。没有模型推理、服务调用或独立语义评审。")
    write(Path(__file__).with_suffix(".json"),result)
    print(result["replay"]["output"],result["replay"]["exact_files"])
