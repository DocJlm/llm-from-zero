"""Reproduce native input truncation against the retained v8 wheel only."""
from pathlib import Path
from hashlib import sha256
import json
import sys
import subprocess
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]/"labs/96-assistant-delivery"
WHEEL="llm_study_assistant-0.1.0.dev1-py3-none-any.whl"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def install(tmp,version):
    ring=LAB/"results"/("release-build-"+version)
    wheel=ring/WHEEL
    archive,=[d for d in json.loads((ring/"archives.json").read_bytes()) if d["filename"]==WHEEL]
    assert digest(wheel)==archive["sha256"]
    target=tmp/"installed"
    subprocess.run([sys.executable,"-I","-m","pip","--isolated","--disable-pip-version-check",
                    "install","--no-index","--no-deps","--no-compile","--target",str(target),str(wheel)],
                   check=True,cwd=tmp,capture_output=True)
    sys.path.insert(0,str(target))
    from llm_study_assistant import resources
    assert Path(resources.__file__).resolve().is_relative_to(target)
    entries,manifest=resources.release_manifest(required=True)
    assert manifest==digest(ring/"package-manifest.json")
    return dict(release=version,wheel=digest(wheel),manifest=manifest,files=len(entries["files"]))


def test(app,driver,params):
    from llm_study_assistant.server import HTTPService
    service=HTTPService(app,port=0)
    service.start()
    try:
        payload=json.dumps(dict(origin=service.origin,key=service.capability,**params)).encode()
        run=subprocess.run(["node",str(driver),sys.argv[1]],input=payload,capture_output=True,timeout=170)
        assert service.capability.encode() not in run.stdout+run.stderr
        if run.returncode:
            raise RuntimeError(run.stderr.decode("utf8","replace")[:1100])
        return json.loads(run.stdout)
    finally:
        service.close()
        assert not service.thread.is_alive() and not service.scheduler.thread.is_alive()


if __name__=="__main__":
    assert __debug__
    with TemporaryDirectory(prefix="lab96-units-") as d:
        tmp=Path(d)
        meta=install(tmp,"v8")
        assert meta["wheel"]=="3605b194834fe1e796a66d3fca930b5cb2014dce2d28ff8f5bda5a59085c7d4b"
        from llm_study_assistant.runtime import Runtime
        from llm_study_assistant.jsonio import obj
        driver=Path(__file__).with_suffix(".cjs")
        with Runtime(tmp/"db",initialize=True) as app:
            result=test(app,driver,{})
            title="🙂"*160
            task=app.create_task(obj("task_create",operation_id="wide-create",task_id="wide",title=title))
            assert task["title"]==title
            result.update(package=meta,backend_title=len(task["title"]),runner=digest(Path(__file__)),
                          driver=digest(driver),scope="原 v8 发行件，390 像素视口，焦点输入。只查输入值和业务层任务创建，未保存截短后的笔记。")
            print(result)
            assert [c["received"] for c in result["checks"]]==[160,80,1024,80,1000]
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
