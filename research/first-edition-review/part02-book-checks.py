"""Run the reader's original and corrected checks in temporary directories."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import re
import runpy
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OLDER="85fa2ccaa6566fcec5708011bb76adccb0ea9734"
DOCS=Path("docs/zh-cn/course/02-computer-python")
REVIEW=runpy.run_path(str(HERE/"part02-workflow.py"))
RUN=REVIEW["run"]


def chapter(slug,old,hashes):
    path=(DOCS/(slug+".md")).as_posix()
    source=subprocess.check_output(["git","show",OLDER+":"+path],cwd=ROOT) if old else (ROOT/path).read_bytes()
    hashes[slug]=hashlib.sha256(source).hexdigest()
    return re.findall(r"^`{3}[^\n]*\n(.*?)^`{3}",source.decode("utf8").replace("\r\n","\n"),re.M|re.S)


def changed(source,needle,new):
    assert source.count(needle)==1
    return source.replace(needle,new)


def probe(folder,old):
    hashes={}
    tools=REVIEW["practice_tools_source"](chapter("functions-and-dictionaries",old,hashes))
    book=chapter("classes-and-objects",old,hashes)
    report=chapter("git-and-reading-projects",old,hashes)[9]
    full=book[7]+"\n"+book[13]
    changed_book=changed(full,'raise ValueError("记录编号重复：" + record["id"])',
                         'saved["correct"] = record["correct"]\n                raise ValueError("记录编号重复：" + record["id"])')
    shared=changed(full,"return deepcopy(record)","return record")
    shallow=changed(full,"return deepcopy(record)","return record.copy()")
    mean=changed(tools,"accuracy = total_correct / total_questions",
                 'accuracy = sum(r["correct"] / r["question_count"] for r in records) / len(records)')
    errors="check_book_errors.py"
    find="check_book_find.py"
    stats="check_report.py"
    programs={errors:book[12],find:book[14],stats:report}
    checks=[]
    for name,source in programs.items():
        (folder/name).write_bytes(source.encode())
    for option in ("","-O","-OO"):
        for name,variant,lib,helper in [
            (errors,"reference",full,tools),(errors,"mutate on rejection",changed_book,tools),
            (find,"reference",full,tools),(find,"shared record",shared,tools),
            (find,"shared nested list",shallow,tools),(stats,"reference",full,tools),
            (stats,"mean of rates",full,mean)]:
            (folder/"practice_book.py").write_bytes(lib.encode())
            (folder/"practice_tools.py").write_bytes(helper.encode())
            guard=not old and name==stats and bool(option)
            escaped=old and variant!="reference" and (bool(option) or variant=="shared nested list")
            expected=int(guard or (variant!="reference" and not escaped))
            args=["-E","-B","-X","utf8"]+([option] if option else [])+[name]
            proc=RUN([sys.executable,*args],folder,status=expected)
            out=proc.stdout.strip()
            last=proc.stderr.splitlines()[-1] if proc.stderr else ""
            if guard:
                assert last=="RuntimeError: 断言已关闭，请用普通模式运行 check_report.py" and not out
            elif expected:
                assert last.startswith("AssertionError") and "通过" not in out
            elif name==errors:
                assert out.count("已拒绝：")==3 and out.endswith("剩余条数： 1")
            else:
                assert out==("查询检查通过" if name==find else "检查通过")
            checks.append(dict(args=args,variant=variant,exit=proc.returncode,stdout=out,error=last,
                               missed_fault=escaped,refused_optimized=guard))
    return dict(hashes=hashes,cases=checks,missed_faults=sum(c["missed_fault"] for c in checks))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    before_only=sys.argv[1:]==["--before"]
    with TemporaryDirectory(prefix="记录本 对照 ") as name:
        result=dict(python=sys.version.split()[0],previous=OLDER,before=probe(Path(name),True))
        if not before_only:
            result["after"]=probe(Path(name),False)
    print({k:v["missed_faults"] for k,v in result.items() if k in ("before","after")})
    if not before_only:
        assert result["before"]["missed_faults"]==9 and result["after"]["missed_faults"]==0
        result["scope"]="只执行 207、208 的三份检查与对应依赖。共四种临时故障，各在三种模式运行。优化模式下拒绝执行单列。"
        Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
