"""Map the six homework entries via the preserved announcement and recheck two textbook examples."""
from pathlib import Path
from hashlib import sha256
import ast
import json
import platform
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[2]
CACHE=ROOT/".references/p2s-discussion-20261211"
COURSE=ROOT/".references/datawhalechina/learn-python-the-smart-way-v2"
HW=COURSE/"homework/hw1.py"
SCHEDULE=COURSE/"docs/Schedule/schedule.md"
DEBUG=ROOT/"docs/zh-cn/course/02-computer-python/exceptions-and-debugging.md"


def digest(data):
    return sha256(data).hexdigest()


def rendered(name):
    row=json.loads((CACHE/(name+".json")).read_bytes())
    raw=(CACHE/(name+".html")).read_bytes()
    assert digest(raw)==row["sha256"] and row["bytes"]==len(raw)
    return row,BeautifulSoup(raw,"html.parser",from_encoding="utf8")


def correspondence():
    records,comments=rendered("announcement")
    schedule,table=rendered("schedule")
    student,post=rendered("talk-note")
    bodies=comments.select(".comment-body")
    assert len(bodies)==19
    def text(node):
        return " ".join(node.stripped_strings)
    def link(node):
        return records["url"]+"#"+node.find_parent(id=re.compile("^discussioncomment-"))["id"]
    pattern=r"https://hydro\.ac/d/datawhale_p2s/homework/[0-9a-f]{24}"
    frozen=SCHEDULE.read_bytes()
    assert digest(frozen)=="ccd13e0db8f44694fe95d249f91b31180904c9703a25f6bc13453594fbc93ab1"
    addresses=re.findall(pattern,frozen.decode())
    assert len(set(addresses))==len(addresses)==6
    rows=[]
    matches=table.select("tr")
    for i,(heading,notice) in enumerate([(3,4),(5,6),(7,9),(10,11),(14,15),(16,17)],1):
        intro,body=bodies[heading],bodies[notice]
        assert f"Chapter {i}" in text(intro)
        url,=[a["href"] for a in body.select("a[href]") if re.fullmatch(pattern,a["href"])]
        tr,=[e for e in matches if any(a["href"]==url for a in e.select("a[href]"))]
        assert re.match("Chap"+str(i),re.sub(r"\s","",text(tr))) and url==addresses[i-1]
        rows.append(dict(chapter=i,intro=link(intro),assignment=link(body),homework=url))
    assert "chap1_hw" in text(bodies[4]) and "加入以后才有权限" in text(bodies[4])
    assert "题库" in text(bodies[11])
    tr,=[e for e in matches if "Talk 2" in text(e)]
    note=post.select_one("#cnblogs_post_body")
    overlap=[]
    for key in ("blog.csdn.net/limafang/","www.bilibili.com/video/"):
        def urls(node):
            return {a["href"].split("?")[0].rstrip("/") for a in node.select("a[href]") if key in a["href"]}
        url,=urls(note)&urls(tr)
        assert url in frozen.decode()
        overlap.append(url)
    return dict(announcement=records,schedule=schedule,note=student,
                schedule_snapshot=digest(frozen),homework=rows,debug_intro=link(bodies[18]),
                announcement_body_text=[digest(text(el).encode()) for el in bodies],
                note_text=digest(text(note).encode()),note_images_not_read=len(note.select("img")),
                note_targets=overlap,scope="Announcement, 18 comment bodies, schedule entries and text of one student note. No Hydro assignment, Talk 2 lesson or video body.")


def exercises():
    raw=HW.read_bytes()
    assert digest(raw)=="8623a0f8d3dedaf6bf7705a3ac19bf87d3b181a9292dde18e74f616a2a214276"
    tree=ast.parse(raw)
    funcs={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
    active=[n.value.func.id for n in funcs["testAll"].body if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call)]
    tests={k:sum(isinstance(v,ast.Assert) for v in ast.walk(f)) for k,f in funcs.items()
           if k.startswith("test") and k!="testAll"}
    assert len(active)==8 and len(tests)==12 and set(active)<=tests.keys()
    # Run only this one function with an intentionally wrong distance routine.
    probe=funcs["testDistance"]
    assert {n.func.id for n in ast.walk(probe) if isinstance(n,ast.Call)}=={"distance","almostEqual","print"}
    program=ast.unparse(probe)+"""
count=0
def distance(*args):
    global count
    count+=1
    return 0
def almostEqual(a,b):
    return abs(a-b)<1e-7
try:
    testDistance()
except AssertionError:
    print("rejected")
print("calls",count)
"""
    def run(work,flags,args,stdin=None):
        return subprocess.run([sys.executable,"-I","-B","-X","utf8",*flags,*args],input=stdin,cwd=work,
                              capture_output=True,text=True,encoding="utf8",timeout=20)
    page=DEBUG.read_text("utf8")
    guarded,correct=re.findall(r"~~~python\n(def pages\(count\):.*?)\n~~~",page,re.S)
    debug,=re.findall(r"```python\n(def total_rate\(records\):.*?)\n```",page,re.S)
    commands,=re.findall(r"```text\n(b total_rate\n.*?)\n```",page,re.S)
    reports=[]
    with TemporaryDirectory() as folder:
        work=Path(folder)
        for flags in ([],["-O"]):
            r=run(work,flags,["-c",program])
            assert r.returncode==0 and ("Passed!" if flags else "rejected") in r.stdout
            assert r.stdout.splitlines()[-1]==("calls 0" if flags else "calls 1")
            failed=run(work,flags,["-c",guarded])
            reason=failed.stderr.strip().splitlines()[-1]
            assert failed.returncode==1 and reason.startswith("RuntimeError" if flags else "AssertionError")
            actual=run(work,flags,["-c",correct+"\nprint([pages(i) for i in range(11)])"])
            assert actual.returncode==0 and json.loads(actual.stdout)==[(i+3)//4 for i in range(11)]
            reports.append(dict(optimized=bool(flags),probe_calls=int(r.stdout.split()[-1]),
                                printed_pass="Passed!" in r.stdout,guarded=reason,correct=json.loads(actual.stdout)))
        (work/"step_summary.py").write_text(debug,encoding="utf8")
        # The global installation can import a readline shim unavailable in the book's venv.
        system=run(work,[],["-m","pdb","step_summary.py"],commands+"\n")
        system_error = None
        if system.returncode:
            system_error=system.stderr.strip().splitlines()[-1]
            assert "module 'readline' has no attribute 'backend'" in system_error
        logs={}
        for label,executable,flags in (
            ("project",ROOT/".venv/Scripts/python.exe",[]),
            ("stdlib",ROOT/".references/lab-source-replay-20261211/runtime/stdlib/Scripts/python.exe",[]),
            ("no_site",Path(sys.executable),["-S"])):
            result=subprocess.run([str(executable),*flags,"-m","pdb","step_summary.py"],input=commands+"\n",
                                  cwd=work,capture_output=True,text=True,timeout=20)
            log=result.stdout.replace(str(work),".").replace(str(work).lower(),".")
            assert result.returncode==0 and log.count("(Pdb) 0\n")==2 and "(Pdb) 0.6" in log,log
            assert str(work).casefold() not in log.casefold()
            logs[label]=dict(python=subprocess.check_output([str(executable),"-V"],text=True).strip(),lines=log.splitlines())
        return dict(homework_sha256=digest(raw),source=digest(DEBUG.read_bytes()),test_asserts=tests,active=active,
                    active_asserts=sum(tests[k] for k in active),comparison=reports,pdb=logs,system_error=system_error)


if __name__=="__main__":
    if not __debug__:
        raise ValueError("Enable assertions")
    report=dict(checker=digest(Path(__file__).read_bytes()),python=platform.python_version(),
                correspondence=correspondence(),checks=exercises())
    file=ROOT/"research/manifests/p2s-announcement-20261211.json"
    file.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print({k:v for k,v in report["checks"].items() if k!="pdb"})
