"""Execute selected, reviewed learner examples against the distributed CPU labs. Other blocks: compile only."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import ast
import json
import subprocess
import sys
from zipfile import ZipFile

scan=import_module("reader-code-blocks")
latest=import_module("code-review-blocks")
HERE=scan.HERE
ROOT=scan.ROOT
BUNDLE=ROOT/"docs/public/labs/first-four-labs/first-four-labs.zip"
ANNOTATIONS="first-four-labs/labs/"
COMPILE=r"""
import json,sys,struct
out=[]
for slug,start,code in json.load(sys.stdin):
    try:
        compile(code,slug+".md","exec",dont_inherit=True)
    except SyntaxError as e:
        out.append([slug,start,e.lineno,e.msg])
print(json.dumps(dict(python=sys.version.split()[0],bits=struct.calcsize("P")*8,syntax=out)))
"""


def extract():
    catalog=json.loads(scan.git("show",latest.HEAD+":"+scan.CAT))
    examples={}
    for page,data in scan.sources(latest.HEAD,catalog):
        for language,text,start,end in scan.blocks(data):
            if language in ("python","json"):
                examples[page["id"],start]=(language,text.removesuffix("\n"))
    return examples


def run(python,items):
    code=[(k,start,text) for (k,start),(lang,text) in items.items() if lang=="python"]
    args=[str(python),"-B","-X","utf8","-E","-s"]
    status=json.loads(subprocess.check_output([*args,"-c",COMPILE],input=json.dumps(code).encode()))
    assert len(code)==511
    assert [(k,n) for k,n,*_ in status["syntax"]]==[
        ("course-python-exceptions-debugging",65),("course-python-classes-objects",372),
        ("course-python-git-reading-projects",380),("course-python-git-reading-projects",386)]
    status.update(executable=scan.digest(python.read_bytes()),compiled=len(code)-len(status["syntax"]))
    calls=[]
    used={}

    def block(key,start=None,prefix=None):
        matching=[(line,text) for (name,line),(_,text) in items.items() if name==key and
                  (start is None or start==line) and (prefix is None or text.startswith(prefix))]
        assert len(matching)==1,(key,start,prefix)
        line,text=matching[0]
        used[f"{key}:{line}"]=scan.digest(text.encode())
        return text

    with TemporaryDirectory(prefix="llm-copied-") as tmp:
        root=Path(tmp)

        def file(name,text):
            path=root/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(text.encode())

        def call(name,*arguments,expected=0):
            command=[name,*arguments]
            r=subprocess.run([*args,*command],cwd=root,capture_output=True,timeout=25)
            out=r.stdout.decode("utf8").splitlines()
            err=r.stderr.decode("utf8").splitlines()
            assert r.returncode==expected,(name,out,err)
            assert (expected==0 and not err) or (expected!=0 and err and not out)
            calls.append(dict(command=command,exit=r.returncode,source=scan.digest((root/name).read_bytes()),
                         output=scan.digest(r.stdout),errors=scan.digest(r.stderr) if not any(tmp in s for s in err) else None))
            return out,err

        package={}
        components=["02-model-budget/count_model.py"]+["04-practice-audit/"+name for name in
            ("audit.py","practice_io.py","practice_tools.py","configs/default.json","data/invalid-type.jsonl","data/duplicate-id.jsonl")]
        with ZipFile(BUNDLE) as bundle:
            for name in components:
                raw=bundle.read(ANNOTATIONS+name)
                assert raw==(ROOT/"labs"/name).read_bytes()
                package[name]=scan.digest(raw)
                dest=root/"labs"/name
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(raw)
        parts=block("lab-count-model-parameters",prefix="layers = 6")
        assert parts.count("print(parts)")==1 and parts.count("layers = 6")==1
        expanded=parts.replace("print(parts)",'parts["final_layer_norm"] = 2 * d\nprint(parts)')
        ledger=[]
        for depth in [6,12]:
            full=call("labs/02-model-budget/count_model.py","--layers",str(depth),"--json")[0]
            counted=json.loads("\n".join(full))
            for include,program in [(False,parts),(True,expanded)]:
                file("count_blocks.py",program.replace("layers = 6",f"layers = {depth}"))
                result,_=call("count_blocks.py")
                observed=ast.literal_eval(result[0])
                assert len(observed)==3+int(include)
                assert observed=={k:counted["parameters_by_component"][k] for k in observed}
                total=int(result[1])
                assert total==sum(observed.values())==depth*(12*512**2+13*512)+1024*int(include)
                assert total+1024*int(not include)==counted["non_embedding_parameters"]
                ledger.append(dict(layers=depth,final_norm=include,total=total))
        assert [v["total"] for v in ledger]==[18914304,18915328,37828608,37829632]

        show=block("lab-practice-audit",prefix="import json\n\ndef check_rows")
        assert show.count('{"correct":true}')==1
        probes=[]
        for literal,cause in [("true","TypeError"),("","JSONDecodeError"),("3",None)]:
            file("show_line.py",show.replace('{"correct":true}','{"correct":'+literal+'}'))
            out,_=call("show_line.py")
            if cause:
                assert len(out)==2 and out[1]==cause and out[0].startswith("第 2 行：")
            else:
                assert not out
            probes.append(dict(value=literal,printed=out))
        failed={}
        for name in ("invalid-type","duplicate-id"):
            path="labs/04-practice-audit/data/"+name+".jsonl"
            opts=["--learner","小林"] if name=="invalid-type" else []
            _,errors=call("labs/04-practice-audit/audit.py","--input",path,*opts,expected=1)
            assert len(errors)==1 and "第 2 行" in errors[0]
            assert ("correct 必须是整数" if opts else "r001 已在第 1 行出现") in errors[0]
            failed[name]=errors[0]

        broken=block("course-python-exceptions-debugging",65)
        file("condition.py",broken)
        _,err=call("condition.py",expected=1)
        assert "SyntaxError" in err[-1]
        file("condition.py",broken.replace("if correct >= 8\n","if correct >= 8:\n"))
        assert call("condition.py")[0]==["达标"]
        file("practice_tools.py",block("course-python-functions-dictionaries",383))
        file("practice_io.py",block("course-python-text-files-json",274))
        cls="course-python-classes-objects"
        file("practice_book.py",block(cls,158)+"\n\n"+block(cls,372))
        file("check_book_find.py",block(cls,384))
        assert call("check_book_find.py")[0]==["查询检查通过"]
        gitpage="course-python-git-reading-projects"
        data=block(gitpage,prefix='[\n  {"id": "r001"')
        assert len(json.loads(data))==4
        file("data/practice.json",data)
        report=block(gitpage,179)
        previous,replacement=block(gitpage,380),block(gitpage,386)
        assert report.count(previous)==1
        file("check_report.py",block(gitpage,204))
        outputs=[]
        for source,wanted in [(report,"总体答对比例： 0.6"),(report.replace(previous,replacement),"总体答对百分比： 60.0%")]:
            file("report.py",source)
            report_lines=call("report.py")[0]
            assert report_lines==["记录数： 4",wanted] and call("check_report.py")[0]==["检查通过"]
            outputs.append(report_lines)
    return dict(**status,blocks=used,package=package,ledger=ledger,causes=probes,audit=failed,
                report=outputs,tests=len(calls),calls=calls)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    examples=extract()
    runs=[run(Path(t).resolve(strict=True),examples) for t in sys.argv[1:]]
    assert {r["python"] for r in runs}=={"3.12.4","3.13.7"}
    for field in ("blocks","package","ledger","causes","audit","report","tests"):
        assert runs[0][field]==runs[1][field],field
    report=dict(commit=latest.HEAD,driver=scan.digest(Path(__file__).read_bytes()),bundle=scan.digest(BUNDLE.read_bytes()),
        runs=runs,scope="Compilation only for the full Python fence inventory. Execute the selected tutorial and bundle cases only.")
    (HERE/"code-review-python.json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print([(r["python"],r["tests"],r["compiled"]) for r in runs])
