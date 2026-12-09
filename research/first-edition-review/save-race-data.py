"""Exercise the installed version from the actual reader ZIP in a disposable workspace."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Barrier, get_ident
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LAB=ROOT/"labs/96-assistant-delivery"
DOC=ROOT/"docs/zh-cn/course/15-applications/delivering-a-debuggable-assistant.md"
MANIFEST=HERE/"part15-control-bundle.json"
WHEEL="llm_study_assistant-0.1.0.dev1-py3-none-any.whl"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def install(tmp):
    info=json.loads(MANIFEST.read_bytes())
    archive=ROOT/info["archive"]
    assert archive.stat().st_size==info["bytes"] and digest(archive)==info["sha256"]
    members={"assistant-workbook/"+name:h for name,h in info["members"].items()}
    with ZipFile(archive) as z:
        assert len(members)==len(z.namelist()) and set(members)==set(z.namelist())
        for name,h in members.items():
            assert sha256(z.read(name)).hexdigest()==h
        wheel=tmp/WHEEL
        wheel.write_bytes(z.read("assistant-workbook/dist/"+WHEEL))
    assert digest(wheel)==digest(LAB/"results/release-build-v8"/WHEEL)
    assert version("jsonschema")=="4.26.0"
    target=tmp/"installed"
    subprocess.run([sys.executable,"-I","-m","pip","--isolated","--disable-pip-version-check",
                    "install","--no-index","--no-deps","--no-compile","--target",str(target),str(wheel)],
                   check=True,cwd=tmp,capture_output=True)
    sys.path.insert(0,str(target))
    from llm_study_assistant import resources
    assert Path(resources.__file__).resolve().is_relative_to(target)
    entries,manifest_sha=resources.release_manifest(required=True)
    modules=sorted((LAB/"src/llm_study_assistant").glob("*.py"))
    assert {p.name for p in modules}=={p.name for p in Path(resources.__file__).parent.glob("*.py")}
    assert all(digest(p)==digest(Path(resources.__file__).parent/p.name) for p in modules)
    return dict(archive=digest(archive),members=len(members),wheel=digest(wheel),version="release-build-v8",
                package_manifest=manifest_sha,package_members=len(entries["files"]),matched_modules=len(modules),
                python=platform.python_version(),sqlite=sqlite3.sqlite_version,jsonschema=version("jsonschema"))


def reader_script():
    raw=DOC.read_text("utf8").split("{#save-replay}",1)[1]
    start=chr(96)*3+"python\n"
    return raw.split(start,1)[1].split(chr(96)*3,1)[0]


def replay(tmp,source):
    fragment='(a, a, dict(a, annotation="补记修订号"), b)'
    assert source.count(fragment)==1
    results=[]
    for code,expected in [
        (source,["save-a 2","save-a 2","save-a operation_conflict","save-b revision_conflict","2 先查原回执"]),
        (source.replace(fragment,"(b, a, b, a)"),
         ["save-b 2","save-a revision_conflict","save-b 2","save-a revision_conflict","2 补记修订号"])
    ]:
        script=tmp/"two_edits.py"
        script.write_bytes(code.encode())
        launch="import sys,runpy;sys.path.insert(0,'installed');runpy.run_path('two_edits.py',run_name='__main__')"
        proc=subprocess.run([sys.executable,"-I","-B","-X","utf8","-c",launch],cwd=tmp,
                            timeout=90,check=True,capture_output=True)
        assert not proc.stderr and proc.stdout.decode("utf8").splitlines()==expected
        results.append(dict(code=digest(script),stdout=proc.stdout.decode("utf8").splitlines()))
    return results


def database(workspace):
    # Inspect persisted rows independently, with no application writer running.
    path=workspace/"app.sqlite3"
    con=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)
    try:
        assert con.execute("PRAGMA integrity_check").fetchall()==[("ok",)]
        assert not con.execute("PRAGMA foreign_key_check").fetchall()
        cid,=con.execute("SELECT target FROM notes WHERE id='n1'").fetchone()
        def bodies(name):
            rows={}
            for key,payload,checksum in con.execute("SELECT id,payload,sha256 FROM "+name+" ORDER BY id"):
                assert sha256(payload).hexdigest()==checksum
                rows[key]=json.loads(payload)
            return rows
        revisions=bodies("note_revisions")
        operations=bodies("operations")
        receipts={key:v["receipt"] for key,v in operations.items() if v["request"]["kind"]=="save_note"}
        assert len(receipts)==len(revisions)
        for key,note in revisions.items():
            receipt=receipts[note["operation_id"]]
            assert key==f'n1:r{note["revision"]}' and receipt["target_id"]=="n1"
            assert receipt["result_revision"]==note["revision"] and receipt["outcome"]=="committed"
            def canonical_sha(obj):
                raw=json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()
                return sha256(raw).hexdigest()
            assert receipt["request_sha256"]==canonical_sha(operations[note["operation_id"]]["request"])
            assert receipt["result_sha256"]==canonical_sha(note)
        return dict(current=cid,operations=list(operations),saves=list(receipts),
                    versions={k:[v["operation_id"],v["annotation"]] for k,v in revisions.items()})
    finally:
        con.close()


def run_case(tmp,case):
    from llm_study_assistant.jsonio import AppError,obj
    from llm_study_assistant.runtime import Runtime

    def rejected(fn,arg,reason,write=True):
        try:
            fn(arg)
        except AppError as err:
            assert err.code==reason and (not write or err.outcome=="not_committed"),(err.code,err.outcome)
            return err.code
        raise AssertionError("Unexpected acceptance")

    workspace=tmp/case
    with Runtime(workspace,initialize=True) as writer:
        writer.create_task(obj("task_create",operation_id="create",task_id="lesson",title="两次保存"))
        answer=writer.ask_wait(obj("ask",request_id="ask-one",task_id="lesson",
                                   query="保存回执丢失后怎么办？",collections=["course"],top_k=3,mode="extract"))
        first=obj("save_note",task_id="lesson",note_id="n1",draft_id=answer["draft"]["draft_id"],
                  title="回执",operation_id="start",annotation="初稿",expected_revision=0)
        original=writer.save_note(first)
        assert original["result_revision"]==1
        a=dict(first,operation_id="save-a",expected_revision=1,annotation="先查原回执")
        if case=="repeat":
            b=a.copy()
        else:
            b=dict(a,annotation="补记修订号",operation_id="save-a" if case=="reuse" else "save-b")
        gate=Barrier(2,timeout=30)
        def compete(req):
            snapshot=writer.read_note("n1")["note"]
            gate.wait()
            try:
                receipt=writer.save_note(req)
                assert receipt["outcome"]=="committed" and receipt["result_revision"]==2
                status="committed"
            except AppError as err:
                assert err.outcome=="not_committed"
                status=err.code
                receipt=None
            return get_ident(),snapshot["revision"],status,receipt

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(compete,r) for r in (a,b)]
            rows=[f.result(timeout=60) for f in futures]
        assert rows[0][0]!=rows[1][0] and all(r[1]==1 for r in rows)
        statuses=[r[2] for r in rows]
        expected={"repeat":"committed","reuse":"operation_conflict","distinct":"revision_conflict"}
        assert sorted(statuses)==sorted(["committed",expected[case]])
        winner=statuses.index("committed")
        chosen=[a,b][winner]
        saved=rows[winner][3]
        if case=="repeat":
            assert saved==rows[1][3]
        assert writer.read_note("n1")["note"]["annotation"]==chosen["annotation"]
    after=database(workspace)
    assert after["current"]=="n1:r2" and after["saves"]==sorted(["start",chosen["operation_id"]])
    assert after["versions"]=={"n1:r1":["start","初稿"],"n1:r2":[chosen["operation_id"],chosen["annotation"]]}
    with Runtime(workspace,writable=True) as writer:
        assert writer.operation(chosen["operation_id"])==saved==writer.save_note(chosen)
        assert writer.save_note(first)==original and writer.read_note("n1")["note"]["revision"]==2
        if case=="distinct":
            other=[a,b][1-winner]
            rejected(writer.operation,other["operation_id"],"record_missing",False)
            rejected(writer.save_note,other,"revision_conflict")
        def policy(operation,rev,allow,scope):
            req=obj("policy_update",operation_id=operation,expected_revision=rev,allowed_collections=scope,
                    denied_documents=[],allow_note_write=allow,allow_review=True)
            assert writer.update_policy(req)["result_revision"]==rev+1

        merge=dict(a,operation_id="merge",expected_revision=2,annotation="先查原回执，再补记修订号")
        policy("no-write",1,False,["course"])
        assert writer.save_note(chosen)==writer.operation(chosen["operation_id"])==saved
        locked=rejected(writer.save_note,merge,"note_write_forbidden")
        assert writer.read_note("n1")["note"]["annotation"]==chosen["annotation"]
        policy("no-sources",2,True,[])
        view=writer.read_note("n1")
        assert view["visibility"]=="redacted" and view["note"] is None
        hidden=[rejected(writer.operation,chosen["operation_id"],"source_forbidden",False),
                rejected(writer.save_note,chosen,"source_forbidden"),
                rejected(writer.save_note,merge,"source_forbidden")]
    restricted=database(workspace)
    assert all(after[key]==restricted[key] for key in ("current","versions","saves"))
    assert set(restricted["operations"])-set(after["operations"])=={"no-write","no-sources"}
    with Runtime(workspace,writable=True) as writer:
        assert writer.read_note("n1")["note"] is None
        policy("restore",3,True,["course"])
        assert writer.operation(chosen["operation_id"])==saved
        assert writer.read_note("n1")["note"]["revision"]==2
        assert writer.save_note(merge)["result_revision"]==3
        assert writer.save_note(chosen)==saved
    final=database(workspace)
    assert final["current"]=="n1:r3" and final["versions"]=={**after["versions"],"n1:r3":["merge",merge["annotation"]]}
    assert set(final["operations"])-set(restricted["operations"])=={"restore","merge"}
    with Runtime(workspace) as reader:
        assert reader.read_note("n1")["note"]["revision"]==3
        assert reader.operation(chosen["operation_id"])==saved
    return dict(case=case,prior=[r[1] for r in rows],threads=len({r[0] for r in rows}),returned=statuses,
                replay_after_reopen=True,after=after,locked_new=locked,locked_old_receipt_matches=True,
                hidden_query_replay_new=hidden,hidden_note=view["note"],restricted=restricted,final=final)


def main():
    assert __debug__
    with TemporaryDirectory(prefix="lesson1514-") as folder:
        tmp=Path(folder).resolve()
        installed=install(tmp)
        print(installed,flush=True)
        script=replay(tmp,reader_script())
        results=[]
        for case in ("repeat","reuse","distinct"):
            results.append(run_case(tmp,case))
            print(case,results[-1]["returned"],flush=True)
    result=dict(installed=installed,document=digest(DOC),runner=digest(Path(__file__)),bundle_manifest=digest(MANIFEST),
                script=script,runs=results,
                scope="发行件在临时目录离线安装。依赖来自既有环境。两线程先读后同步，在一个 Runtime 上各保存一次，未限定调度顺序。复开工作库不代表重启操作系统。未测试浏览器、断网、多进程或模型。")
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())


if __name__=="__main__":
    main()
