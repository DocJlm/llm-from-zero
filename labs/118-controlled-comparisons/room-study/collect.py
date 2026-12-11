"""Freeze, develop, then collect one fixed study with an owned, loopback-only llama.cpp server."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import file_digest
import json
import os
from pathlib import Path
import platform
import secrets
import socket
import subprocess
from tempfile import TemporaryDirectory
import time
from urllib.request import build_opener, ProxyHandler, Request
from urllib.error import HTTPError
from zipfile import ZipFile

import protocol as p

ENGINE = "ad5bf0d826ea1f39aaf9721b7e26fde9be0bef5d9b69b9ba88c2d083b9a3bca7"
MODEL = "9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031"
SOURCE = "23749fefcc72300e3a2ad315e1317431b06b590a"
FILE = "Qwen3-0.6B-Q8_0.gguf"
ASSET = "llama-b12383-bin-win-cpu-x64.zip"
RULES = p.read(p.RULES)
LIMIT = RULES["limits"]
FLAGS = ["--host","127.0.0.1","--alias","room-06b","--device","none","--gpu-layers","0",
         "--parallel","1","--threads",str(LIMIT["threads"]),"--threads-batch",str(LIMIT["threads"]),
         "--ctx-size",str(LIMIT["context"]),"--reasoning","off","--no-cache-prompt","--no-cache-idle-slots",
         "--no-context-shift","--no-webui","--no-warmup"]


def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def identity(args):
    assert args.model.stat().st_size==639446688 and sha(args.model)==MODEL
    assert sha(args.engine/ASSET)==ENGINE
    members={}
    with ZipFile(args.engine/ASSET) as z:
        for item in z.namelist():
            if not item.lower().endswith((".exe",".dll")):
                continue
            target=Path(item).name
            assert target not in members
            members[target]=p.digest(z.read(item))
            assert sha(args.engine/target)==members[target]
    assert {v.name for v in args.engine.glob("*.dll")}=={m for m in members if m.endswith(".dll")}
    version=subprocess.check_output([args.engine/"llama-server.exe","--version"],stderr=subprocess.STDOUT)
    assert b"c56be864f" in version and b"12383" in version
    return dict(model=FILE,model_revision=SOURCE,weights=MODEL,model_bytes=args.model.stat().st_size,
                tokenizer="embedded in the pinned GGUF",package=ASSET,package_sha256=ENGINE,
                engine=version.decode().splitlines(),binaries=members,flags=FLAGS,
                platform=platform.platform(),python=platform.python_version(),
                inputs={f.name:sha(f) for f in [p.CARDS,p.RULES,Path(p.__file__),Path(__file__)]})


@contextmanager
def service(args,root):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",args.port))
    with TemporaryDirectory() as tmp, (root/"server.log").open("xb") as log:
        key=secrets.token_hex(32)
        filename=Path(tmp)/"local-key"
        filename.write_text(key+"\n",encoding="ascii")
        endpoint="http://127.0.0.1:"+str(args.port)
        client=build_opener(ProxyHandler({}))
        def request(name,body=None):
            raw=p.encoded(body) if body is not None else None
            req=Request(endpoint+name,data=raw,headers={"Content-Type":"application/json","Authorization":"Bearer "+key})
            with client.open(req,timeout=2 if raw is None else LIMIT["timeout_seconds"]) as r:
                return r.read()
        env={k:v for k,v in os.environ.items() if not k.upper().startswith("LLAMA_")}
        cmd=[args.engine/"llama-server.exe","--model",args.model,*FLAGS,"--port",str(args.port),
             "--api-key-file",filename]
        proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,cwd=args.engine,env=env,
                              creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        try:
            deadline=time.monotonic()+LIMIT["server_ready_seconds"]
            while time.monotonic()<deadline:
                if proc.poll() is not None:
                    raise RuntimeError("Server failed to start")
                try:
                    if json.loads(request("/health"))["status"]=="ok":
                        break
                except OSError:
                    pass
                time.sleep(.25)
            else:
                raise TimeoutError("server not ready")
            yield request
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def render(send, case):
    raw=json.loads(send("/apply-template",dict(messages=[dict(role="user",content=case["user"])])))
    assert raw["prompt"]==case["prompt"], (case["id"],repr(raw["prompt"][-76:]))
    ids=json.loads(send("/tokenize",dict(content=raw["prompt"],add_special=False,parse_special=True)))["tokens"]
    assert 1<len(ids)<=LIMIT["input_tokens"] and len(ids)+LIMIT["output_tokens"]<=LIMIT["context"]
    assert all(type(i) is int and i>=0 for i in ids)
    return dict(**case,input_tokens=len(ids),ids=ids,request_sha256=p.digest(p.encoded(dict(prompt=ids,**RULES["generation"]))))


def prepare(send, env):
    cases=[render(send,c) for c in p.build()]
    table={v["id"]:v for v in cases}
    assert len(table)==84
    pairs=[]
    for row in cases:
        if row["cell"][0]!="X":
            continue
        v=table[row["question"]+"-1"+row["cell"][1]]
        assert row["input_tokens"]==v["input_tokens"] and row["ids"]!=v["ids"]
        diff=[i for i,(a,b) in enumerate(zip(row["ids"],v["ids"],strict=True)) if a!=b]
        assert len(diff)==2,(row["id"],diff)
        pairs.append(dict(control=row["id"],base=v["id"],different_ids=diff))
    assert len(pairs)==28
    return dict(runtime=env,cases=cases,scorer_controls=p.controls(),length_controls=pairs)

def delivery(body, row):
    return bool(body.get("stop_type")=="eos" and body.get("truncated") is False and
                body.get("content","").strip() and body.get("tokens_evaluated")==row["input_tokens"]
                and body.get("timings",{}).get("prompt_n")==row["input_tokens"]
                and body.get("timings",{}).get("cache_n",0)==0)


def attempt(row, send):
    request=dict(prompt=row["ids"],**RULES["generation"])
    assert row["request_sha256"]==p.digest(p.encoded(request))
    start=time.monotonic()
    record=dict(id=row["id"],position=row["position"],request_sha256=row["request_sha256"],started=now())
    try:
        raw=send("/completion",request)
        record.update(http=200,body=raw.decode("utf8"),response_sha256=p.digest(raw))
        body=json.loads(raw)
        result=delivery(body,row)
        text=body.get("content","")
        record["state"]="delivered" if result else "undelivered"
    except (OSError,ValueError) as error:
        if isinstance(error,HTTPError):
            record.update(http=error.code,body=error.read().decode("utf8","replace"))
        record.update(state="error",reason=type(error).__name__)
        text=""
        result=False
    record.update(ended=now(),seconds=time.monotonic()-start,grade=p.score(text,row["target"],row["cite"],row["cell"],result))
    return record


def verify_plan(plan,env):
    assert plan["runtime"]==env and plan["scorer_controls"]==p.controls()
    for frozen,case in zip(plan["cases"],p.build(),strict=True):
        assert all(frozen[k]==v for k,v in case.items())
        assert p.digest(p.encoded(dict(prompt=frozen["ids"],**RULES["generation"])))==frozen["request_sha256"]


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase",choices=["freeze",*p.SPLITS])
    for arg in ["model","engine","output","log"]:
        parser.add_argument("--"+arg,type=Path,required=True)
    parser.add_argument("--port",type=int,default=18518)
    parser.add_argument("--expected-plan")
    parser.add_argument("--expected-development")
    args=parser.parse_args()
    args.model=args.model.resolve(strict=True)
    args.engine=args.engine.resolve(strict=True)
    output=args.output.resolve()
    report=output/(args.phase+".json")
    if report.exists() or args.log.exists():
        parser.error("Use new report and log paths")
    env=identity(args)
    plan_path=output/"freeze.json"
    development=output/"development.json"
    if args.phase=="freeze":
        output.mkdir(parents=True,exist_ok=False)
    else:
        assert sha(plan_path)==args.expected_plan
        plan=p.read(plan_path)
        verify_plan(plan,env)
        if args.phase=="confirmation":
            assert sha(development)==args.expected_development
            warm=p.read(development)
            assert warm["plan"]==args.expected_plan and warm["passed"] and warm["identity_ok"]
            assert [v["id"] for v in warm["runs"]]==[v["id"] for v in plan["cases"] if v["split"]=="development"]
    args.log.mkdir(parents=True,exist_ok=False)
    started=now()
    t0=time.monotonic()
    with service(args,args.log) as send:
        ready=time.monotonic()-t0
        if args.phase=="freeze":
            result=prepare(send,env)
        else:
            rows=[r for r in plan["cases"] if r["split"]==args.phase]
            runs=[]
            for row in rows:
                record=attempt(row,send)
                p.save(args.log/(row["id"]+".json"),record)
                runs.append(record)
                print(record["id"],record["state"],flush=True)
            first=rows[0]
            raw=json.loads(runs[0].get("body","{}"))
            copies=[p.score(raw.get("content",""),first["target"],first["cite"],first["cell"],
                            runs[0]["state"]=="delivered") for _ in ("label1","label2")]
            same=copies[0]==copies[1]==runs[0]["grade"]
            result=dict(plan=sha(plan_path),development=sha(development) if args.phase=="confirmation" else None,
                        runs=runs,identity_ok=same,identity_grades=copies,
                        passed=same and all(r["state"]=="delivered" for r in runs))
    result.update(phase=args.phase,started=started,ended=now(),seconds=time.monotonic()-t0,
                  server_ready_seconds=ready,local_log_sha256=sha(args.log/"server.log"))
    p.save(report,result)
    print(report.name,sha(report),result.get("passed"),flush=True)


if __name__=="__main__":
    main()
