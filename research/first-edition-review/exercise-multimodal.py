"""Replay the six inline exercises in course 16 with the published lab code and private temporary databases."""
from fractions import Fraction as F
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from part17_reader_zip import ROOT,HERE,digest,read,write

LAB=ROOT/"labs/114-multimodal-evidence"
BUNDLE=LAB/"results/bundle-v1"
CATALOG="703d527116d3e3abe834d97eac55f72f0971e6020651b940fdb8fa9fa2e66df2"
sys.path.insert(0,str(LAB))
from evidence_v1 import image_location,audio_location,canonical,sha,EvidenceError
from legacy_bridge_v1 import Runtime,obj,AppError
from packet_v3 import FileBundle,build_packet,check_candidate
from workspace_v1 import Workspace


def reject(code,fn):
    try:
        fn()
    except (EvidenceError,AppError) as exc:
        assert exc.code==code,exc.code
        return code
    raise AssertionError(code)


def locators():
    page=dict(identity=dict(decoded=dict(width=240,height=360)),
              transform=dict(crop=[100,200,500,800],resize=[200,300],pad=[10,20,30,40]))
    def box(left):
        return image_location(page,dict(kind="image",units="per1000",box=[left,251,751,751]))
    audio=dict(identity=dict(decoded=dict(rate_hz=16000,frames=16000)),transform=dict(start_frame=8000))
    def segment(right):
        return audio_location(audio,dict(kind="audio",units="second",interval=["0.10001",right]))
    p=box(251)
    assert list(map(F,p["source_box_fraction"]))==[F(i,100) for i in [20048,34072,44048,70072]]
    assert p["source_pixel_cover"]==[200,340,441,701]
    q=segment("0.10007")
    assert q["view_sample_frames"]==[1601,1602] and q["source_sample_frames"]==[9601,9602]
    return dict(page=p,padding=reject("padding_selected",lambda:box(0)),
                clip=q,shorter=reject("empty_sample_selection",lambda:segment("0.10005")))


def candidate(pid,text,slots,detail=False):
    box=[480,440,720,640] if detail else [240,440,480,640]
    refs=[dict(kind="image_region",slot_id=s,selector=dict(kind="image",units="pixel",box=box)) for s in slots]
    return canonical(dict(packet_sha256=pid,answer_type="answer",claims=[dict(text=text,citations=refs)],follow_up=None))


def slots(bundle,packet):
    result=[]
    for text,ids,detail in [("A1 的 VALUE 是 81。",["S1"],True),
                            ("两份独立资料都证明 A1 的 VALUE 是 18。",["S1","S2"],False),
                            ("A1 的 VALUE 是 18。",["S3"],False)]:
        pid=packet["packet_sha256"]
        check=check_candidate(bundle,packet,pid,candidate(pid,text,ids,detail))
        refs=check.get("citations",[])
        hashes={r["result"]["source_sha256"] for r in refs}
        result.append(dict(status=check["mechanical_status"],code=check.get("code"),
                        positions=[r["slot_id"] for r in refs],parents=sorted(hashes)))
    a,b,c=result
    assert a["status"]==b["status"]=="passed"
    assert a["positions"]==["S1"] and b["positions"]==["S1","S2"]
    assert a["parents"]==b["parents"] and len(a["parents"])==1
    assert c["status"]=="rejected" and c["code"]=="unknown_or_dropped_slot"
    return result


def recovery(tmp,work,aid,phase):
    # Use a closed copy for each process. No operations on a pre-existing reader workspace.
    dest=tmp/phase
    shutil.copytree(work,dest)
    request=dict(attempt_id=aid,note_id="Note01",expected_note_revision=0,
                 title="图页 A1",annotation="比较两列",operation_id="Save01")
    path=tmp/(phase+".json")
    write(path,request)
    proc=subprocess.run([sys.executable,"-B","-X","utf8",str(LAB/"workspace_fault_actor_v1.py"),
                        "--workspace",str(dest),"--phase",phase,"--request",str(path)],timeout=45)
    assert proc.returncode=={"before_commit":73,"after_commit":74}[phase]
    with Workspace(dest,writable=True) as app:
        prior=app.operation("Save01")
        assert prior["outcome"]==("not_found" if phase=="before_commit" else "committed")
        reply=app.save_note(**request)
        if phase=="after_commit":
            assert reply==prior
        assert app.save_note(**request)==reply and app.read_note("Note01")["note"]["revision"]==1
        def retry(**changes):
            return app.save_note(**(request|changes))
        conflict=reject("operation_conflict",lambda:retry(annotation="改写注释"))
        stale=reject("note_revision_conflict",lambda:retry(operation_id="Save02"))
        assert app.operation("Save02")["outcome"]=="not_found"
        retry(operation_id="Save02",note_id="Note02")
        versions=[app.read_note(k)["note"]["revision"] for k in ("Note01","Note02")]
        assert versions==[1,1]
        return dict(exit=proc.returncode,receipt_before_retry=prior["outcome"],revision=reply["result"]["revision"],
                    changed=conflict,new_id=stale,both_ids_changed=versions)


def versions(tmp,work,aid,answer):
    # Follow Lab114 probe_workspace_v1's controlled change, on a new copy only.
    other=tmp/"changed"
    shutil.copytree(BUNDLE,other)
    catalog=read(other/"catalog.json")
    assets={a["asset_id"]:a for a in catalog["assets"]}
    views={v["view_id"]:v for v in catalog["views"]}
    assets["page-01"]["identity"]=assets["page-02"]["identity"]
    shutil.copyfile(other/"assets/page-02.png",other/"assets/page-01.png")
    for suffix in ["full","context","number"]:
        left,right=views["page-01-"+suffix],views["page-02-"+suffix]
        left.update(identity=right["identity"],source_sha256=assets["page-02"]["identity"]["sha256"])
        if suffix!="full":
            shutil.copyfile(other/right["path"],other/left["path"])
    write(other/"catalog.json",catalog)
    revised=digest(other/"catalog.json")
    with Workspace(work,writable=True) as app:
        r1=app.save_note(aid,"Note01",0,"A1","初稿","first")["result"]["revision_id"]
        checks=[dict(claim_index=0,verdict="supported",reason="第一页 A1 的 VALUE 是 18。")]
        app.review(aid,sha(answer),0,checks,None,"review")
        r2=app.save_note(aid,"Note01",1,"A1","已审","second")["result"]["revision_id"]
        app.adopt_bundle(other,revised,1,"replace")
        def notes():
            return [app.read_note("Note01",r) for r in (r1,r2)]
        old=notes()
        assert [n["visibility"] for n in old]==["historical"]*2
        verdicts=[n["note"]["review_snapshot"]["overall"] for n in old]
        assert verdicts==["unreviewed","supported"]
        error=reject("source_stale",lambda:app.save_note(aid,"Note01",2,"A1","旧图","third"))
        state=app.status()["state"]
        heads=state["current_heads"]
        app.set_access([v for v in state["allowed_assets"] if v!="page-01"],2,"hide")
        hidden=notes()
        assert all(n==dict(note_id="Note01",visibility="redacted") for n in hidden)
        app.set_access(state["allowed_assets"],3,"show")
        assert app.status()["state"]["current_heads"]==heads and old==notes()
        return dict(changed_catalog=revised,review=verdicts,refused=error,both_hidden=True,
                    both_historical_after_restore=True,head_after_restore=heads["page-01"])


def run(tmp):
    assert digest(BUNDLE/"catalog.json")==CATALOG
    plan=read(LAB/"examples/packet-plan-v1.json")
    plan.update(question="图页 A1 的 VALUE 是多少？",route="image",items=plan["items"][:2])
    for i,item in enumerate(plan["items"],1):
        item["slot_id"]="S"+str(i)
    work=tmp/"store"
    with Runtime(work,initialize=True) as legacy:
        legacy.create_task(obj("task_create",operation_id="create",task_id="task-mm",title="核对 A1"))
    with Workspace(work,enable=True) as app:
        app.adopt_bundle(BUNDLE,CATALOG,0,"adopt")
        state=app.status()["state"]
        bundle=FileBundle(BUNDLE,CATALOG,state["allowed_assets"],state["current_heads"])
        packet=build_packet(bundle,CATALOG,state,plan,[])
        evidence=slots(bundle,packet)
        prepared=app.prepare("task-mm",CATALOG,plan,[],"prepare")["result"]
        aid=prepared["attempt_id"]
        answer=candidate(prepared["packet_sha256"],"A1 的 VALUE 是 18。",["S1"])
        assert app.submit_candidate(aid,answer,"submit")["result"]["mechanical_status"]=="passed"
    attempts={phase:recovery(tmp,work,aid,phase) for phase in ("before_commit","after_commit")}
    version=versions(tmp,work,aid,answer)
    def scores(n,a,located,ok):
        assert n>=a>=located>=ok>=0
        return [str(F(i,j)) if j else None for i,j in [(a,n),(located,a),(ok,a),(ok,n)]]
    ratios=[scores(*v) for v in [(12,9,8,6),(6,6,6,6),(12,0,0,0),(0,0,0,0)]]
    assert ratios==[["3/4","8/9","2/3","1/2"],["1"]*4,["0",None,None,"0"],[None]*4]
    return dict(catalog=CATALOG,locations=locators(),slots=evidence,versions=version,recovery=attempts,
                scores=ratios,model_runs=0,
                scripts={p:digest(LAB/p) for p in ["evidence_v1.py","packet_v3.py","workspace_v1.py",
                                "workspace_fault_actor_v1.py","legacy_bridge_v1.py"]})


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    with TemporaryDirectory() as tmp:
        result=run(Path(tmp))
    write(HERE/"exercise-multimodal.json",result)
    print(result["versions"],result["recovery"],result["scores"])
