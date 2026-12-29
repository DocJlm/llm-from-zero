"""Run the optional Git exercise using the exact Lab02 ZIP member and lesson code."""
import hashlib
import json
import os
from io import BytesIO
from pathlib import Path
import subprocess
import runpy
import shlex
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BOOK=runpy.run_path(str(HERE/"part02-workflow.py"))
run=BOOK["run"]
ZIP=ROOT/"docs/public/labs/first-four-labs/first-four-labs.zip"
COUNTER=ROOT/"labs/02-model-budget/count_model.py"


def trial(folder):
    blocks=BOOK["fences"]("git-and-reading-projects")
    # A sparse author checkout can keep this bundle outside the working tree.
    raw = ZIP.read_bytes() if ZIP.exists() else subprocess.check_output(
        ["git", "show", "HEAD:" + ZIP.relative_to(ROOT).as_posix()], cwd=ROOT)
    with ZipFile(BytesIO(raw)) as archive:
        module=archive.read("first-four-labs/labs/02-model-budget/count_model.py")
    assert module==COUNTER.read_bytes()
    (folder/"count_model.py").write_bytes(module)
    shape=folder/"shape.py"
    listing = BOOK["listing"]
    shape.write_bytes(listing(blocks,"from count_model import Architecture, describe").encode())
    cases=[]
    def git(*args):
        return run(["git","-c","color.ui=false",*args],folder).stdout
    def commands(marker):
        results=[]
        for line in listing(blocks,marker).strip().splitlines():
            parts=shlex.split(line)
            assert parts[0]=="git" and parts[1] in ("init","config","switch","commit","add","merge","diff","log","status")
            results.append(git(*parts[1:]))
        return results
    def edit(old,new):
        contents=shape.read_text("utf8")
        assert contents.count(old)==1
        shape.write_bytes(contents.replace(old,new).encode())
    def evaluate(stage,width,heads):
        src=shape.read_text("utf8")
        assert f"width={width}," in src and f"heads={heads}," in src
        invalid=bool(width%heads)
        result=run([sys.executable,"shape.py"],folder,status=int(invalid))
        lines=result.stdout.splitlines()
        if invalid:
            assert not lines and result.stderr.endswith("ValueError: width must be divisible by heads\n")
        else:
            # Two vocabulary matrices, final norm, then biased attention, MLP and two norms.
            d=width
            expected=2*50304*d+2*d+6*(4*d*d+4*d+2*2048*d+2048+d+4*d)
            assert lines==[f"每头维度 {d//heads}",f"参数个数 {expected}"]
        cases.append(dict(stage=stage,width=width,heads=heads,exit=result.returncode,
                          stdout=lines,error=result.stderr.splitlines()[-1] if invalid else ""))
    evaluate("base",512,8)
    commands("git switch -c wider")
    assert git("remote")=="" and git("branch","--show-current").strip()=="wider"
    assert git("ls-files").splitlines()==["count_model.py","shape.py"]
    edit("width=512","width=528")
    evaluate("wider",528,8)
    commands("把宽度改到 528")
    assert git("branch","--show-current").strip()=="main"
    edit("heads=8","heads=32")
    evaluate("main",512,32)
    status=commands("把头数改到 32")[-1]
    assert status.strip() in ("","?? __pycache__/")
    before=git("rev-parse","HEAD").strip()
    wider=git("rev-parse","wider").strip()
    _,unmerged,diff=commands("git merge --no-ff --no-commit wider")
    assert not unmerged and git("rev-parse","HEAD").strip()==before
    assert git("rev-parse","MERGE_HEAD").strip()==wider
    assert "+    width=528," in diff and "-    width=512," in diff
    assert "heads=32," in diff and "+    heads=" not in diff
    evaluate("pending merge",528,32)
    edit("width=528","width=576")
    evaluate("edited merge",576,32)
    _,final,_,graph=commands("合并宽度与头数改动")
    assert "合并宽度与头数" in graph and "记录宽度 512" in graph
    assert "+    width=576," in final and not git("diff","HEAD","--","shape.py")
    assert git("rev-list","--parents","-1","HEAD").split()[1:]==[before,wider]
    assert git("rev-list","--count","HEAD").strip()=="4"
    assert (folder/"count_model.py").read_bytes()==module
    evaluate("merged",576,32)
    return dict(chapters=BOOK["sources"],counter_sha256=hashlib.sha256(module).hexdigest(),
                archive_sha256=hashlib.sha256(raw).hexdigest(),
                git=git("--version").strip(),python=sys.version.split()[0],checks=cases,
                status_before_merge=status.splitlines(),unmerged=unmerged.splitlines(),
                pending_diff=diff,final_diff=final,commits=4,parents=["main before merge","wider"],
                scope="本地临时仓库，两条分支无文本冲突。只算 Lab02 架构的参数与整除关系，未分配模型权重或运行训练。")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    for k in list(os.environ):
        if k.startswith("GIT_"):
            del os.environ[k]
    with TemporaryDirectory(prefix="模型 合并练习 ") as directory:
        report=trial(Path(directory))
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(report["checks"])
