"""Test the book's own examples in an isolated folder. Never run upstream snippets."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import re
import runpy
import sys
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BOOK=runpy.run_path(str(HERE.parent/"first-edition-review/part02-workflow.py"))


def input_versions():
    manifest=json.loads((HERE.parent/"manifests/datawhalechina--easy-vibe.json").read_bytes())
    entries={r["path"]:r for r in manifest["files"]}
    source=json.loads((HERE/"easy-vibe-root-06.jsonl").read_text("utf-8-sig").splitlines()[0])
    records=[json.loads(s) for s in Path(__file__).with_suffix(".jsonl").read_text("utf8").splitlines()]
    assert source["status"]=="full_text_read" and source["commit"]==manifest["commit"]
    versions=[]
    for path in [source["path"]]+[r["path"] for r in records]:
        raw=(ROOT/".references/datawhalechina/easy-vibe"/path).read_bytes()
        sha=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        entry=entries[path]
        assert entry["blob_sha"]==sha and hashlib.sha256(raw).hexdigest()==entry["sha256"]
        assert len(raw)==entry["bytes"]
        lines=raw.decode("utf8").splitlines()
        headings=[n for n,s in enumerate(lines,1) if s.startswith("## ")]
        fences=[n for n,s in enumerate(lines,1) if s.startswith(chr(96)*3)]
        versions.append(dict(path=path,blob=sha,lines=len(lines),headings=headings,fences=fences))
    for row in records:
        assert row["canonical_path"]==source["path"] and row["canonical_blob_sha"]==versions[0]["blob"]
        assert row["repository"]==source["repository"] and row["commit"]==source["commit"]
        assert row["blob_sha"]==entries[row["path"]]["blob_sha"] and row["bytes"]==entries[row["path"]]["bytes"]
    return versions


def locate(count):
    # One stable transition, with the last point known to be bad.
    probes=[]
    for first in range(1,count+1):
        left,right=1,count
        tested=[]
        while left<right:
            mid=(left+right)//2
            tested.append(mid)
            if mid>=first:
                right=mid
            else:
                left=mid+1
        assert left==first
        probes.append(len(tested))
    return dict(transitions=count,worst=max(probes),minimum=min(probes))


def original_blocks(slug):
    # This experiment describes the lesson before its optimized-mode checks were fixed.
    path = "docs/zh-cn/course/02-computer-python/" + slug + ".md"
    raw = subprocess.check_output(["git", "show", "d13b17561:" + path], cwd=ROOT)
    BOOK["sources"][slug] = hashlib.sha256(raw).hexdigest()
    return re.findall(r"^`{3}[^\n]*\n(.*?)^`{3}", raw.decode("utf8"), re.M | re.S)


def replay(folder):
    blocks=original_blocks("exceptions-and-debugging")
    tools=BOOK["practice_tools_source"](original_blocks("functions-and-dictionaries"))
    save=BOOK["save"]
    run=BOOK["run"]
    tests=[]
    def check(case,script,code,optimized,status,expect):
        save(folder,script,code)
        args=["-E","-B","-X","utf8"]+(["-O"] if optimized else [])+[script]
        result=run([sys.executable,*args],folder,status=status)
        last=result.stderr.splitlines()[-1] if result.stderr else ""
        assert (expect in last and not result.stdout) if status else (result.stdout.strip()==expect and not last)
        tests.append(dict(case=case,args=args,exit=result.returncode,stdout=result.stdout.strip(),last_error=last))
        return result

    assert tools.count("accuracy = total_correct / total_questions")==1
    assert tools.count("if type(record[key]) != int:")==1
    average=tools.replace("accuracy = total_correct / total_questions",
                          'accuracy = sum(r["correct"] / r["question_count"] for r in records) / len(records)')
    lax=tools.replace("if type(record[key]) != int:","if not isinstance(record[key], int):")
    for optimized in (False,True):
        save(folder,"practice_tools.py",tools)
        check("reference","check_summary.py",blocks[11],optimized,0,"四项检查通过")
        check("reference","check_bool.py",blocks[16],optimized,0,"通过：布尔值被拒绝")
        check("input","fail_early.py",blocks[6],optimized,1,"TypeError: correct 必须是整数")
        chain=check("division","broken_report.py",blocks[3],optimized,1,blocks[4].strip())
        assert re.findall(r'line (\d+), in (\S+)',chain.stderr)==[("10","<module>"),("6","make_report"),("2","accuracy")]
        save(folder,"practice_tools.py",average)
        check("wrong formula","check_summary.py",blocks[11],optimized,0 if optimized else 1,
              "四项检查通过" if optimized else "AssertionError: 总体比例不对")
        check("measure wrong result","measure.py",blocks[11].split("assert ")[0]+'print(result["accuracy"])\n',optimized,0,"0.5")
        save(folder,"practice_tools.py",lax)
        check("accepts True","check_bool.py",blocks[16],optimized,1,"AssertionError: 应拒绝布尔值")
    return tests


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("run the parent without -O")
    with TemporaryDirectory(prefix="调试 206 ") as scratch:
        tests=replay(Path(scratch))
    versions=input_versions()
    report=dict(versions=versions,python=sys.version.split()[0],sources=BOOK["sources"],tests=tests,
                monotone=[locate(n) for n in (100,1000)],
                references=["https://docs.python.org/3.13/reference/simple_stmts.html#the-assert-statement",
                            "https://docs.python.org/3.13/using/cmdline.html#cmdoption-O"],
                scope="只核 Python 3.13 文档中 assert 与 -O 相关段落。两处故障只改临时副本。二分次数针对已知有单次转变的合成序列，不据此推断任意程序的根因定位次数。")
    Path(__file__).with_suffix(".json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(len(tests),report["monotone"])
