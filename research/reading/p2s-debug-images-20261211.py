"""Study a reproduced endpoint check and run the actual introductory chapter snippets in separate interpreters."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
CHAPTER=ROOT/"docs/zh-cn/course/02-computer-python"
LOCKED=ROOT/".references/p2s-discussion-20261211"
BROWSER=ROOT/"tmp/p2s-notes-debug-20261211"
MODES=[[],["-O"],["-OO"]]

EXAMPLE="""import sys
limit=int(sys.argv[1])
method=sys.argv[2]
for candidate in range(10,limit):
    if method=="assert":
        assert candidate<20, candidate
    elif candidate>=20:
        raise ValueError(candidate)
    for divisor in range(2,candidate):
        if not candidate%divisor:
            print("factor",candidate,divisor,file=sys.stderr)
            break
    else:
        print(candidate)
"""


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def capture():
    original=LOCKED/"talk-note.html"
    assert digest(original)=="c33245a41a5053f2294fb2d9f6b9a6bd529662d90683ca988759287d527ce414"
    body=original.read_text("utf8").split('id="cnblogs_post_body"')[1].split("</div>")[0]
    urls=re.findall('<img[^>]*data-src="([^"]+)"',body)
    record=json.loads((BROWSER/"page.json").read_bytes())
    assert record["status"]==200 and record["url"]==record["final"]
    assert record["url"]=="https://www.cnblogs.com/Lyanv/p/17882288.html"
    assert len(urls)==6 and urls==[v["url"] for v in record["pictures"]]
    for i,row in enumerate(record["pictures"]):
        shot=BROWSER/(str(i)+".png")
        assert row["rendered"] and min(row["natural"])>1
        raw=shot.read_bytes()
        assert raw[:8]==b"\x89PNG\r\n\x1a\n"
        dims=[int.from_bytes(raw[i:i+4],"big") for i in (16,20)]
        row.update(screenshot_sha256=digest(shot),captured=dims)
        assert all(abs(x-y)<=1 for x,y in zip(dims,row["viewport"],strict=True))
    return dict(page=record,html=digest(original),browser_script=digest(BROWSER/"inspect.js"))


def snippet(file,first):
    p=CHAPTER/file
    code,=[s for s in re.findall(r"```python\n(.*?)```",p.read_text("utf8"),re.S) if s.startswith(first)]
    compile(code,file,"exec")
    return code,dict(source=file,page=digest(p),snippet=sha256(code.encode()).hexdigest())


def run(tmp,flags,*args):
    proc=subprocess.run([sys.executable,"-E","-S","-B","-X","utf8",*flags,*args],cwd=tmp,capture_output=True)
    stdout=proc.stdout.decode("utf8").splitlines()
    err=proc.stderr.decode("utf8").splitlines()
    return dict(mode=flags,stdout=stdout,exit=proc.returncode,factors=[s for s in err if s.startswith("factor ")],
                status=err[-1].split(":")[0] if proc.returncode else "ok")


def test():
    cases,activities=[],[]
    tools,t=snippet("functions-and-dictionaries.md","def validate_record(record):")
    report,r=snippet("git-and-reading-projects.md","from practice_tools import summarize\n\nif not __debug__:")
    with TemporaryDirectory() as d:
        tmp=Path(d)
        (tmp/"trial.py").write_bytes(EXAMPLE.encode())
        (tmp/"practice_tools.py").write_bytes(tools.encode())
        for flags in MODES:
            for stop in (20,21,24):
                for rule in ("assert","raise"):
                    info=run(tmp,flags,"trial.py",str(stop),rule)
                    removed=bool(flags and rule=="assert")
                    fail=stop>20 and not removed
                    assert (info["exit"]!=0)==fail
                    assert info["status"]==(("AssertionError" if rule=="assert" else "ValueError") if fail else "ok")
                    assert info["stdout"]==["11","13","17","19"]+(["23"] if removed and stop==24 else [])
                    assert ("factor 20 2" in info["factors"])==(removed and stop>20)
                    cases.append(dict(stop=stop,rule=rule,**info))
            for name,text in [("original",report),("wrong_expectation",report.replace("- 0.6","- 0.5")),
                              ("bad_record",report.replace('"correct": 8','"correct": 11'))]:
                if name!="original":
                    assert text!=report
                (tmp/"check_report.py").write_bytes(text.encode())
                out=run(tmp,flags,"check_report.py")
                expected="RuntimeError" if flags else {"original":"ok","wrong_expectation":"AssertionError","bad_record":"ValueError"}[name]
                assert out["status"]==expected and out["stdout"]==(["检查通过"] if expected=="ok" else [])
                activities.append(dict(test=name,**out))
            out=run(tmp,flags,"-c",'from practice_tools import summarize; summarize([dict(id="x",learner="a",correct=11,question_count=10)])')
            assert out["status"]=="ValueError"
            activities.append(dict(test="call_bad_record_directly",**out))
    return dict(pages=[t,r],control=cases,chapter=activities)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    data=test()
    stamp=Path(__file__).with_suffix(".json")
    result=dict(python=sys.version.split()[0],program=digest(Path(__file__)),**data)
    if sys.argv[1:]==["--replay"]:
        old=json.loads(stamp.read_bytes())
        assert result=={k:v for k,v in old.items() if k!="view"}
    elif not sys.argv[1:]:
        stamp.write_bytes((json.dumps(dict(**result,view=capture()),ensure_ascii=False,indent=2)+"\n").encode())
    else:
        raise ValueError("Use --replay to check results without local screenshots")
    print(len(data["control"]),len(data["chapter"]))
