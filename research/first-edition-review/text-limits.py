"""Installed v9, author-written local examples, no generation, no external service."""
from importlib import import_module
from pathlib import Path
import json
from tempfile import TemporaryDirectory

before=import_module("text-limits-before")
digest=before.digest
HERE=before.HERE
OUT=HERE.parents[1]/"output/playwright/text-limits"
DRIVER=Path(__file__).with_suffix(".cjs")


def run(tmp,width):
    from llm_study_assistant.runtime import Runtime
    from llm_study_assistant.jsonio import obj,AppError
    from llm_study_assistant.resources import validate
    workspace=tmp/str(width)
    shot=OUT/f"annotation-{width}.png"
    with Runtime(workspace,initialize=True) as app:
        for tag,title,count in [("supported","有主张练习",1),("insufficient","空主张练习",0)]:
            app.create_task(obj("task_create",operation_id="create-"+tag,task_id=tag,title=title))
            v=app.ask_wait(obj("ask",mode="replay_fixture",request_id="ask-"+tag,task_id=tag,
                               query="保存回执丢失",top_k=3,collections=["course"],fixture_id="receipt-"+tag))
            assert v["attempt"]["status"]=="completed" and len(v["draft"]["answer"]["claims"])==count
        evidence=before.test(app,DRIVER,dict(width=width,shot=str(shot)))

    with Runtime(workspace) as reader,reader.store.snapshot() as con:
        def load(table):
            return [reader.store.get(con,table,row[0]) for row in con.execute("SELECT id FROM "+table+" ORDER BY id")]
        assert con.execute("PRAGMA integrity_check").fetchall()[0][0]=="ok"
        tasks,attempts,notes,reviews=[load(t) for t in ("tasks","attempts","note_revisions","reviews")]
        assert list(map(len,[tasks,attempts,notes,reviews]))==[3,3,1,2]
        task,=[t for t in tasks if t["task_id"] not in ("supported","insufficient")]
        q,=[a for a in attempts if a["task_id"]==task["task_id"]]
        assert q["request"]["mode"]=="extract" and q["attempt_id"]==reader.history(task["task_id"])["items"][0]["attempt_id"]
        assert q["request"]["query"]=="保存回执丢失"+"🙂"*1018
        assert task["title"]=="单"*159+"🙂"
        note,=notes
        assert note["title"]=="A"*158+"e\u0301" and note["annotation"]=="注"*1997+"👩‍💻"
        assert reader.read_note(note["note_id"])["note"]==note
        assert {r["task_id"] for r in reviews}=={"supported","insufficient"}
        for r in reviews:
            if r["task_id"]=="supported":
                assert r["claim_reviews"][0]["reason"]=="🙂"*2000
            else:
                assert r["no_claims_reason"]=="🙂"*2000
        # Recheck schema limits with copies of the actual stored requests.
        operations=load("operations")
        def request(kind,task_id):
            return next(o["request"] for o in operations if o["request"]["kind"]==kind and o["request"]["task_id"]==task_id)
        samples=[
            ("TaskCreate",request("task_create",task["task_id"]),"title"),
            ("AskRequest",q["request"],"query"),
            ("SaveRequest",request("save_note",task["task_id"]),"title"),
            ("SaveRequest",request("save_note",task["task_id"]),"annotation"),
            ("ClaimReview",request("review","supported")["claim_reviews"][0],"reason"),
            ("ReviewRequest",request("review","insufficient"),"no_claims_reason")]
        checks=[]
        for schema,msg,key in samples:
            validate(msg,schema)
            value=msg[key]
            try:
                validate({**msg,key:value+"文"},schema)
            except AppError as e:
                assert e.code=="request_schema"
            else:
                raise AssertionError((schema,key))
            checks.append(dict(schema=schema,key=key,points=len(value),units=len(value.encode("utf-16-le"))//2,
                               bytes=len(value.encode()),extra_rejected=True))
        evidence.update(saved=checks,stored_exactly=True,shot=shot.name,sha256=digest(shot))
    return evidence


if __name__=="__main__":
    assert __debug__
    OUT.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix="lab96-codepoints-") as directory:
        tmp=Path(directory)
        meta=before.install(tmp,"v9")
        results=[]
        for width in (320,390,1280):
            results.append(run(tmp,width))
            print(width,results[-1]["posts"],flush=True)
    result=dict(runner=digest(Path(__file__)),helper=digest(Path(before.__file__)),driver=digest(DRIVER),
                package=meta,runs=results,scope="在同一进程开关原 Runtime，使用本地发行件、独立临时工作库与真实页面。每项输入记录码点数、UTF-16 码元数和超限状态。审核表单仅输入作者自编字符用于验证存储，非语义评判或模型成绩。")
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
