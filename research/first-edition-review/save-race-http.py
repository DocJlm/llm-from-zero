"""Two independent loopback clients for the installed Lab96. No HTTP mocks or model calls."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from importlib import import_module
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier,get_ident
import time

data=import_module("save-race-data")


def request(service,path,body=None,*,token=None):
    conn=HTTPConnection("127.0.0.1",service.port,timeout=15)
    try:
        headers={"Origin":service.origin,"Authorization":"Bearer "+(token or service.capability)}
        encoded=None
        if body is not None:
            encoded=json.dumps(body,ensure_ascii=False,allow_nan=False).encode()
            headers["Content-Type"]="application/json"
        conn.request("POST" if body is not None else "GET",path,body=encoded,headers=headers)
        response=conn.getresponse()
        raw=response.read()
        assert response.getheader("Cache-Control")=="no-store" and service.capability.encode() not in raw
        return response.status,json.loads(raw)
    finally:
        conn.close()


def checked(service,path,body=None,*,status=200,error=None,token=None):
    code,value=request(service,path,body,token=token)
    assert code==status and value.get("error_code")==error,(code,value.get("error_code"),status,error)
    return value


def run(tmp,scenario):
    from llm_study_assistant.runtime import Runtime
    from llm_study_assistant.server import HTTPService
    from llm_study_assistant.jsonio import obj
    workspace=tmp/("http-"+scenario)
    with Runtime(workspace,initialize=True) as app:
        service=HTTPService(app,port=0)
        service.start()
        old=service.capability
        try:
            checked(service,"/api/tasks",obj("task_create",task_id="lesson",operation_id="create",
                                             title="两次保存"),status=201)
            ask=obj("ask",request_id="ask-one",task_id="lesson",query="保存回执丢失后怎么办？",
                    collections=["course"],top_k=3,mode="extract")
            aid=checked(service,"/api/asks",ask,status=202)["attempt_id"]
            deadline=time.monotonic()+60
            while True:
                view=checked(service,"/api/attempts/"+aid)
                if view["attempt"]["status"] not in ("queued","running"):
                    break
                assert time.monotonic()<deadline,"extract did not finish"
                time.sleep(.05)
            assert view["attempt"]["status"]=="completed" and view["check"]["mechanical_pass"]
            first=obj("save_note",task_id="lesson",note_id="n1",draft_id=view["draft"]["draft_id"],
                      title="回执",operation_id="start",annotation="初稿",expected_revision=0)
            initial=checked(service,"/api/notes",first)
            assert initial["result_revision"]==1
            gate=Barrier(2,timeout=30)
            def client(op,annotation):
                prior=checked(service,"/api/notes/n1")["note"]
                assert prior["revision"]==1 and prior["annotation"]=="初稿"
                msg=dict(first,operation_id=op,expected_revision=prior["revision"],annotation=annotation)
                gate.wait()
                status,reply=request(service,"/api/notes",msg)
                return get_ident(),msg,status,reply
            with ThreadPoolExecutor(max_workers=2) as pool:
                a=pool.submit(client,"save-a","先查原回执")
                b=pool.submit(client,"save-b" if scenario=="distinct" else "save-a",
                              "先查原回执" if scenario=="repeat" else "补记修订号")
                responses=[a.result(timeout=60),b.result(timeout=60)]
            assert responses[0][0]!=responses[1][0]
            codes=[r[2] for r in responses]
            assert sorted(codes)==([200,200] if scenario=="repeat" else [200,409])
            winner=codes.index(200)
            _,sent,_,receipt=responses[winner]
            assert receipt["outcome"]=="committed" and receipt["result_revision"]==2
            lookup="/api/operations/"+sent["operation_id"]
            assert checked(service,lookup)==receipt==checked(service,"/api/notes",sent)
            if scenario=="repeat":
                assert responses[1][3]==receipt
            else:
                other=responses[1-winner]
                expected="revision_conflict" if scenario=="distinct" else "operation_conflict"
                assert other[3]["error_code"]==expected
                if scenario=="distinct":
                    checked(service,"/api/operations/"+other[1]["operation_id"],status=404,error="record_missing")
            note=checked(service,"/api/notes/n1")["note"]
            assert note["revision"]==2 and note["annotation"]==sent["annotation"]
            def scope(revision,write,visible):
                app.update_policy(obj("policy_update",operation_id="policy-"+str(revision),
                    expected_revision=revision,allowed_collections=["course"] if visible else [],
                    denied_documents=[],allow_note_write=write,allow_review=True))
            scope(1,False,True)
            assert checked(service,lookup)==receipt==checked(service,"/api/notes",sent)
            fresh=dict(sent,expected_revision=2,operation_id="new-save")
            checked(service,"/api/notes",fresh,status=403,error="note_write_forbidden")
            scope(2,True,False)
            for path,msg in [(lookup,None),("/api/notes",sent),("/api/notes",fresh),("/api/notes/n1/source",None)]:
                checked(service,path,msg,status=403,error="source_forbidden")
            hidden=checked(service,"/api/notes/n1")
            assert hidden["note"] is None and hidden["visibility"]=="redacted"
            assert sent["annotation"] not in json.dumps(hidden,ensure_ascii=False)
            scope(3,True,True)
            assert checked(service,lookup)==receipt
        finally:
            service.close()
            assert not service.thread.is_alive() and not service.scheduler.thread.is_alive()

    db=data.database(workspace)
    assert db["current"]=="n1:r2" and len(db["versions"])==len(db["saves"])==2
    assert db["versions"]["n1:r2"]==[sent["operation_id"],sent["annotation"]]
    assert "new-save" not in db["operations"]
    with Runtime(workspace,writable=True) as reopened:
        again=HTTPService(reopened,port=0)
        again.start()
        try:
            assert old!=again.capability
            checked(again,lookup,status=401,error="unauthorized",token=old)
            assert checked(again,lookup)==receipt
            assert checked(again,"/api/notes/n1")["note"]==note
            assert len(checked(again,"/api/tasks/lesson/attempts")["items"])==1
        finally:
            again.close()
            assert not again.thread.is_alive() and not again.scheduler.thread.is_alive()
    assert data.database(workspace)==db
    record=dict(case=scenario,read_revisions=[r[1]["expected_revision"] for r in responses],
                responses=[dict(status=s,result=r.get("error_code",r.get("outcome"))) for _,_,s,r in responses],
                db=db,identical_receipt=True,write_disabled=dict(lookup=200,replay=200,fresh=403),
                scope_removed=dict(lookup=403,replay=403,fresh=403,source=403,note=hidden["visibility"]),
                restarted=dict(old_token=401,new_token=200,attempts=1,unchanged_rows=True),closed=True)
    assert old not in json.dumps(record)
    return record


if __name__=="__main__":
    assert __debug__
    with TemporaryDirectory(prefix="lesson1514-http-") as folder:
        tmp=Path(folder).resolve()
        package=data.install(tmp)
        result=dict(installed=package,runner=data.digest(Path(__file__)),helper=data.digest(Path(data.__file__)),cases=[],
                    scope="两个线程各读到修订 1 后同步并各自用新连接发送。实测本地 HTTP，权限通过业务入口修改。重开服务与工作库在同一 Python 进程，未测网页、跨机并发、故障注入或模型。")
        for case in ("repeat","reuse","distinct"):
            row=run(tmp,case)
            print(case,row["responses"],flush=True)
            result["cases"].append(row)
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
