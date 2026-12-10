"""Exercise the actual Git commands from lesson 208 with no remote or existing repository."""
from pathlib import Path
from tempfile import TemporaryDirectory
from itertools import product
import hashlib
import json
import os
import runpy
import shlex
import sys

HERE=Path(__file__).resolve().parent
BOOK=runpy.run_path(str(HERE/"part02-workflow.py"))
run=BOOK["run"]
DATA="data/practice.json"


def exercise(root,blocks,index,values):
    folder=root/f"小项目 {index}"
    folder.mkdir()
    def git(*args,status=0):
        return run(["git","-c","color.ui=false",*args],folder,status=status).stdout

    for line in blocks[3].splitlines():
        cmd=shlex.split(line)
        assert cmd[:2] in (["git","init"],["git","config"],["git","status"])
        git(*cmd[1:])
    assert Path(git("rev-parse","--show-toplevel").strip()).resolve()==folder.resolve()
    assert git("remote")==""
    for name,i in [(".gitignore",5),("README.md",6),("report.py",8),("check_report.py",9)]:
        (folder/name).write_bytes(blocks[i].encode())
    for name in ("practice_io.py","practice_tools.py"):
        (folder/name).write_bytes((root/name).read_bytes())
    (folder/"data").mkdir()
    data=folder/DATA
    def write(value):
        data.write_bytes(blocks[7].replace('"question_count": 10',f'"question_count": {value}',1).encode())
    def count(raw):
        row=json.loads(raw)
        assert len(row)==4 and sum(r["correct"] for r in row)==24
        assert [r["question_count"] for r in row[1:]]==[10]*3
        return row[0]["question_count"]
    def read_three():
        return [count(git("show","HEAD:"+DATA)),count(git("show",":"+DATA)),count(data.read_bytes())]
    head,staged,work=values
    write(head)
    git(*shlex.split(blocks[12].splitlines()[1])[1:])
    git("commit","-m","建好练习项目")
    assert len(git("ls-files").splitlines())==7

    def arrange():
        write(staged)
        git("add",DATA)
        write(work)
        assert read_three()==list(values)
    arrange()
    flags=git("status","--short").rstrip("\r\n")
    assert not flags or flags[2:]==" "+DATA
    result=dict(values=read_three(),status=flags[:2],diffs={},actions={})
    for key,line in zip(("endpoints","staged","working"),blocks[21].strip().splitlines(),strict=True):
        cmd=shlex.split(line)
        assert cmd[:2]==["git","diff"] and cmd[-1]==DATA
        lines=git(*cmd[1:]).splitlines()
        result["diffs"][key]=[count_from_line(l) for l in lines if l.startswith(("- ","+ "))]
        assert len(result["diffs"][key])==(2 if lines else 0)
    def evaluate():
        def script(file):
            return run([sys.executable,"-E","-B","-X","utf8",file],folder).stdout.strip()
        assert script("check_report.py")=="检查通过"
        return float(script("report.py").splitlines()[-1].split()[-1])
    result["local_rate"]=evaluate()
    assert result["local_rate"]==24/(30+work)
    for action in ("edit","stage","unstage","commit"):
        if action=="edit":
            write(12 if work==10 else 10)
        elif action=="stage":
            git("add",DATA)
        elif action=="unstage":
            git("restore","--staged","--",DATA)
        else:
            code=int(head==staged)
            git("commit","-m","保存暂存内容",status=code)
            result["commit_exit"]=code
        result["actions"][action]=read_three()
        if action!="commit":
            arrange()
    assert result["actions"]["commit"]==[staged,staged,work]
    result["post_commit_status"]=git("status","--short").rstrip("\r\n")[:2]
    assert evaluate()==result["local_rate"]
    # Read only files present at HEAD into an independent path. No network.
    saved=root/f"只看提交 {index}"
    saved.mkdir()
    (saved/"data").mkdir()
    for name in git("ls-files").splitlines():
        assert name in {DATA,".gitignore","README.md","report.py","check_report.py","practice_io.py","practice_tools.py"}
        (saved/name).write_bytes(git("show","HEAD:"+name).encode())
    output=run([sys.executable,"-E","-B","-X","utf8","report.py"],saved).stdout
    result["saved_rate"]=float(output.splitlines()[-1].split()[-1])
    assert result["saved_rate"]==24/(30+staged)
    return result


def count_from_line(line):
    return json.loads(line[1:].strip().rstrip(","))["question_count"]


def main():
    for key in list(os.environ):
        if key.startswith("GIT_"):
            del os.environ[key]
    os.environ["PYTHONNOUSERSITE"]="1"
    os.environ.pop("PYTHONOPTIMIZE",None)
    with TemporaryDirectory(prefix="只在本地 Git ") as scratch:
        root=Path(scratch)
        helper=BOOK["practice_tools_source"](BOOK["fences"]("functions-and-dictionaries"))
        (root/"practice_tools.py").write_bytes(helper.encode())
        (root/"practice_io.py").write_bytes(BOOK["fences"]("text-files-and-json")[9].encode())
        workflow=BOOK["version_control"](root,root)
        blocks=BOOK["fences"]("git-and-reading-projects")
        cases=[exercise(root,blocks,i,values) for i,values in enumerate(product((10,12),repeat=3))]
    return dict(python=sys.version.split()[0],git=workflow["version"],chapters=BOOK["sources"],
                runner_sha256=hashlib.sha256((HERE/"part02-workflow.py").read_bytes()).hexdigest(),
                reader_workflow=workflow,cases=cases,
                scope="Windows 临时目录。先运行第 208 节完整本地 Git 主线与 PowerShell 报告，再用八个独立仓库测试单个已跟踪文件的两种题数与四个动作。未连接远程，未测试合并冲突、提交钩子或换行转换。")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    result=main()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(result["git"],result["reader_workflow"]["final_clean"],len(result["cases"]))
