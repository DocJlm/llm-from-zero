"""Verify ordinary assertions, explicit exceptions and the optimized-mode guard in lesson 206."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
REVIEW=runpy.run_path(str(HERE/"part02-workflow.py"))
PREVIOUS=HERE.parent/"reading/easy-vibe-debug-a-20261210.json"


def replay(folder):
    checks=[]
    chapter=REVIEW["fences"]("exceptions-and-debugging")
    helpers=REVIEW["practice_tools_source"](REVIEW["fences"]("functions-and-dictionaries"))
    reference=chapter[11]
    assert reference.count("\nassert ")==4 and "if not __debug__:" in reference
    assert helpers.count("accuracy = total_correct / total_questions")==1
    mean=helpers.replace("accuracy = total_correct / total_questions",
                         'accuracy = sum(r["correct"] / r["question_count"] for r in records) / len(records)')
    assert helpers.count("if type(record[key]) != int:")==1
    lax=helpers.replace("if type(record[key]) != int:","if not isinstance(record[key], int):")
    for flag in ("","-O","-OO"):
        def check(file,source,variant,module,code,message):
            REVIEW["save"](folder,"practice_tools.py",module)
            REVIEW["save"](folder,file,source)
            args=["-E","-B","-X","utf8"]+([flag] if flag else [])+[file]
            run=REVIEW["run"]([sys.executable,*args],folder,status=code)
            out=run.stdout.strip()
            last=run.stderr.splitlines()[-1] if run.stderr else ""
            if code:
                assert not out and last==message,(last,message)
            else:
                assert out==message and not last,(out,last)
            checks.append(dict(args=args,variant=variant,exit=run.returncode,stdout=out,error=last))
        for variant,module in [("reference",helpers),("wrong mean",mean)]:
            code=int(bool(flag) or variant!="reference")
            if flag:
                expected="RuntimeError: 断言已关闭，请用普通模式运行 check_summary.py"
            elif variant=="reference":
                expected="四项检查通过"
            else:
                expected="AssertionError: 总体比例不对"
            check("check_summary.py",reference,variant,module,code,expected)
        assert reference.count('result["accuracy"] - 0.6')==1
        changed=reference.replace('result["accuracy"] - 0.6','result["accuracy"] - 0.5')
        check("check_summary.py",changed,"wrong expected value",helpers,1,
              "RuntimeError: 断言已关闭，请用普通模式运行 check_summary.py" if flag else "AssertionError: 总体比例不对")
        check("check_bool.py",chapter[16],"reference",helpers,0,"通过：布尔值被拒绝")
        check("check_bool.py",chapter[16],"accepts True",lax,1,"AssertionError: 应拒绝布尔值，实际却通过了")
    return checks


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("run the parent without -O")
    with TemporaryDirectory(prefix="第 206 节 ") as folder:
        cases=replay(Path(folder))
    previous=json.loads(PREVIOUS.read_bytes())
    assert len(previous["tests"])==14 and any("四项检查通过"==r["stdout"] and r["case"]=="wrong formula"
                                           and "-O" in r["args"] for r in previous["tests"])
    result=dict(python=sys.version.split()[0],sources=REVIEW["sources"],before="d13b17561",
                before_sha256=hashlib.sha256(PREVIOUS.read_bytes()).hexdigest(),checks=cases,
                scope="只运行第 206 节的两个检查脚本及其依赖。错误只在临时副本中引入。-E 忽略外部 Python 环境变量，使用显式优化选项。")
    Path(__file__).with_suffix(".json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(len(cases),"checks passed")
