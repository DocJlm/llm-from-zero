"""Replay the public-facing CPU examples only after binding the downloaded archives to the book."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess
import sys
from urllib.request import urlopen
from zipfile import ZipFile

from part17_reader_zip import ROOT,HERE,digest,read,write

SITE = read(HERE/"parallel-pairs-downloads.json")
PORT = "http://127.0.0.1:4313/llm-from-zero/"
CATALOG = read(ROOT/"docs/.vitepress/theme/data/catalog.json")
BOOK = {int(r["code"][5:8]):r["slug"] for r in CATALOG if r["kind"]=="lab"
        and re.match(r"^labs/1[23][0-9]-",r["code"])}
CPU = Path(os.environ.get("BOOK_CPU_PYTHON",ROOT/".venv-dense/Scripts/python.exe"))
GLOO = Path(os.environ.get("BOOK_GLOO_PYTHON",ROOT/".references/part17-small-lm/win271/Scripts/python.exe"))
SPLIT = read(ROOT/"scripts/pages-downloads.json")
ENV = {**os.environ,"PYTHONUTF8":"1","PYTHONDONTWRITEBYTECODE":"1","OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1",
       "CUDA_VISIBLE_DEVICES":"","HF_HUB_OFFLINE":"1","NO_PROXY":"127.0.0.1,localhost"}


def page(i):
    return ROOT/"docs/zh-cn"/(BOOK[i]+".md")


def urls(i):
    return list(dict.fromkeys(re.findall(r"\[[^\]\n]*\]\(/([^)]*?\.zip)\)",page(i).read_text("utf-8-sig"))))


def folder(work, n, slot=0):
    return work/(str(n)+"-"+str(slot))


def exercise(work,n):
    return folder(work,n) if n<133 else folder(work,n)/("lab"+str(n))


def download(work,stage):
    work.mkdir(exist_ok=True)
    assert not any(work.iterdir())
    table={r["path"]:r for r in SITE["files"]}
    names={row["path"]:PurePosixPath(row["path"]).name for row in SPLIT["release"]}
    files = {}
    for n in range(125,136):
        paths = urls(n)
        assert paths and set(paths) == {p for p,d in table.items() if "zh-cn/"+BOOK[n]+".html" in d["from_pages"]}
        for slot,path in enumerate(paths):
            if path in files:
                files[path]["labs"].append(n)
                continue
            dest=folder(work,n,slot)
            dest.mkdir()
            saved=dest.with_suffix(".zip")
            with urlopen(PORT+path,timeout=90) as response:
                assert response.status==200 and response.geturl()==PORT+path
                saved.write_bytes(response.read())
            staged = stage/"release"/names[path] if path in names else stage/"pages"/path
            assert digest(saved)==table[path]["sha256"]==digest(ROOT/"docs/public"/path)==digest(staged)
            with ZipFile(saved) as z:
                assert z.testzip() is None
                members=z.namelist()
                assert len({k.casefold() for k in members})==len(members)
                if path.endswith("glm-windows.zip"):
                    hashes={"glm-windows/"+k:h for k,h in read(HERE/"glm-windows-bundle.json")["members"].items()}
                    rest=set()
                else:
                    meta,=[k for k in members if k.endswith("MANIFEST.json")]
                    index=json.loads(z.read(meta))["files"]
                    hashes={e.get("path",e.get("member")):e.get("sha256",e.get("member_sha256")) for e in index}
                    assert len(hashes)==len(index)
                    rest={meta}
                    if n in (134,135):
                        rest.add("lab"+str(n)+"/SOURCE-NOTES.txt")
                assert set(members)==hashes.keys()|rest
                for member in members:
                    p=PurePosixPath(member)
                    assert p.parts and not p.is_absolute() and p.as_posix()==member
                    assert ".." not in p.parts and not any(c in member for c in "\\:\0")
                    raw=z.read(member)
                    if member in hashes:
                        assert sha256(raw).hexdigest()==hashes[member],member
                    out=dest/member
                    out.parent.mkdir(exist_ok=True,parents=True)
                    with out.open("xb") as f:
                        f.write(raw)
            files[path]=dict(labs=[n],slot=slot,sha256=digest(saved),members=len(members),listed=len(hashes),
                            distribution="release" if path in names else "site")
            print(n,slot,path,len(members),flush=True)
    assert len(files)==15
    write(work/"files.json",files)
    return files


def run(cwd,cmd,python=CPU,env=ENV,fail=False,timeout=360):
    args=shlex.split(cmd) if isinstance(cmd,str) else cmd
    assert args[0]=="python"
    result=subprocess.run([python,*args[1:]],cwd=cwd,env=env,capture_output=True,timeout=timeout)
    if bool(result.returncode)!=fail:
        raise RuntimeError((cmd,result.returncode,result.stdout[-300:],result.stderr.decode("utf8","replace")[-1500:]))
    return result


def commands(n):
    return [s.strip() for s in page(n).read_text("utf-8-sig").splitlines()
            if s.strip().startswith("python -B ") and " --out " in s]


def prepare_case(n,cwd,cmd):
    home=Path(shlex.split(cmd)[4]).parent
    src=cwd/home/("examples-v1.json" if n==125 else "case-v1.json")
    data=read(src)
    if n==125:
        assert data["missingness_example"][1]["scores"]==[3,None]
        data["missingness_example"][1]["scores"]=[None,None]
        path=cwd/home/"missing-pair.json"
    else:
        key,value,name={126:("generation_order",[0,1],"forward"),127:("alpha",0,"alpha-zero"),
                        128:("comparison_tokens",1024,"short")}[n]
        assert key in data and data[key]!=value
        data[key]=value
        path=cwd/f"case-{name}.json"
    assert not path.exists()
    write(path,data)


def results_path(n,cwd,cmd):
    parts=shlex.split(cmd)
    base=cwd/parts[parts.index("--out")+1]
    return base if n==130 else base/("report.json" if n<130 else "results.json")


def reference(n,cwd,cmd):
    base=cwd/Path(shlex.split(cmd)[4]).parent
    if n<=129:
        return base/"results"/("cpu-v2" if n in (126,127,128) else "cpu-v1")/"report.json"
    if n==130:
        return base/"results/reference-v1.json"
    return base/("cpu-run-v2" if n==131 else "cpu-run-v1")/"results.json"


def trials(work):
    log={}
    for n in range(125,136):
        cwd=exercise(work,n)
        cmds=[c for c in commands(n) if not any(k in c for k in ["short_train.py","cache_steps.py"," train.py "])]
        assert len(cmds)==(2 if n<=129 else 1),(n,cmds)
        runs=[]
        for i,cmd in enumerate(cmds):
            if i and n<=128:
                prepare_case(n,cwd,cmd)
            dest=results_path(n,cwd,cmd)
            assert not dest.exists()
            r=run(cwd,cmd)
            fresh=digest(dest)
            again=run(cwd,cmd,fail=True)
            assert fresh==digest(dest)
            row=dict(command=cmd,file=dest.relative_to(cwd).as_posix(),sha256=fresh,
                     refused_overwrite=again.returncode,stderr=r.stderr.decode("utf8","replace")[:250])
            if not i:
                old=reference(n,cwd,cmd)
                row["original"]=digest(old)
                row["values_equal"]=read(old)==read(dest)
                if not row["values_equal"]:
                    a,b=read(old),read(dest)
                    row["differences"]=[k for k in a.keys()|b.keys() if k not in a or k not in b or a[k]!=b[k]]
            print(n,i,row.get("values_equal"),row.get("differences"),flush=True)
            runs.append(row)
        log[str(n)]=runs
        write(work/"trials.json",log)
    return log


def numpy_wheel(work):
    filename="numpy-2.3.5-cp313-cp313-win_amd64.whl"
    pinned="00dc4e846108a382c5869e77c6ed514394bdeb3403461d25a829711041217d5b"
    if sys.version_info[:2]!=(3,13) or sys.platform!="win32" or sys.maxsize<2**32:
        raise RuntimeError("This replay uses Windows x64 CPython 3.13")
    with urlopen("https://pypi.org/pypi/numpy/2.3.5/json",timeout=45) as response:
        meta=json.load(response)
    package,=[x for x in meta["urls"] if x["filename"]==filename]
    assert package["url"].startswith("https://files.pythonhosted.org/") and package["digests"]["sha256"]==pinned
    whl=work/filename
    if not whl.exists():
        with urlopen(package["url"],timeout=90) as response:
            raw=response.read()
        assert len(raw)==package["size"] and sha256(raw).hexdigest()==pinned
        with whl.open("xb") as output:
            output.write(raw)
    assert digest(whl)==pinned
    target=work/"numpy235"
    assert not target.exists()
    write(work/"numpy.json",{k:package[k] for k in ("filename","size","url","digests","requires_python")})
    subprocess.run([sys.executable,"-B","-m","pip","install","--no-cache-dir","--no-compile","--no-index",
                    "--no-deps","--target",str(target),str(whl)],check=True,timeout=120)


def window_experiments(work):
    cwd=folder(work,126,1)/"glm-windows"
    root="labs/126-glm-blank-infilling/short_cpu/"
    gloo_env={**ENV,"PYTHONPATH":str(work/"numpy235")}
    probe=["python","-B","-X","utf8","-c",
           "import json,numpy,platform,torch;print(json.dumps([platform.python_version(),torch.__version__,numpy.__version__,torch.distributed.is_gloo_available(),torch.arange(3).numpy().tolist()]))"]
    checks={}
    for name,py,env in [("single",CPU,ENV),("initial",GLOO,ENV),("pair",GLOO,gloo_env)]:
        checks[name]=json.loads(run(cwd,probe,py,env).stdout)
        print(name,checks[name],flush=True)
    assert checks["pair"][2]=="2.3.5"
    fresh=[]
    reports={}
    run(cwd,["python","-B","-X","utf8",root+"verify_plan.py"])
    for name,file,ref,python,env in [
        ("pair",root+"two_replicas.py","replicas",GLOO,gloo_env),
        ("train",root+"short_train.py","windows",CPU,ENV),
        ("cache","labs/128-chatglm-context-budget/cache_steps.py","cache",CPU,ENV)]:
        target="my-"+name+".json"
        cmd="python -B -X utf8 "+file+" --out "+target
        assert cmd in (cwd/"START.txt").read_text("utf8")
        run(cwd,cmd,python,env)
        h=digest(cwd/target)
        old=cwd/("research/reading/glm-"+ref+"-20261211.json")
        print(name,h,h==digest(old),flush=True)
        assert digest(old)==h
        again=run(cwd,cmd,python,env,fail=True)
        assert b"Use a new output file" in again.stderr and digest(cwd/target)==h
        reports[name]=dict(sha256=h,command=cmd,refused_overwrite=again.returncode)
        fresh.extend(["--"+name,target])
    reader=["python","-B","-I","-S",root+"read_runs.py"]
    for seed in (17,29,43):
        for k in range(1,9):
            run(cwd,reader+fresh+["--seed",str(seed),"--window",str(k)])
    commands_seen=[]
    for i in (126,127,128):
        for cmd in page(i).read_text("utf8").splitlines():
            if cmd.startswith("python -B -I -S ") and "short_cpu/read_runs.py" in cmd:
                run(cwd,cmd)
                commands_seen.append(cmd)
    result=dict(environment=checks,reports=reports,windows=24,page_commands=commands_seen)
    write(work/"windows.json",result)
    return result

def refit(work):
    home=exercise(work,133)
    cmd,=[cmd for cmd in commands(133) if " train.py " in cmd]
    assert cmd=="python -B -X utf8 train.py --out my-training-run"
    run(home,cmd,timeout=500)


def cpu_evidence(work):
    rows=read(work/"trials.json")
    def get(n,j=0):
        row=rows[str(n)][j]
        return read(exercise(work,n)/row["file"])
    packages=read(work/"files.json")
    for name,info in packages.items():
        file=folder(work,info["labs"][0],info["slot"]).with_suffix(".zip")
        assert digest(file)==info["sha256"]==digest(ROOT/"docs/public"/name)
        with ZipFile(file) as z:
            for member in z.namelist():
                assert z.read(member)==(file.with_suffix("")/member).read_bytes()
    assert set(map(int,rows))==set(range(125,136))
    for key,cases in rows.items():
        n=int(key)
        cwd=exercise(work,n)
        for r in cases:
            assert r["command"] in commands(n) and r["refused_overwrite"]
            assert digest(cwd/r["file"])==r["sha256"]
        assert cases[0]["sha256"]==cases[0]["original"]==digest(reference(n,cwd,cases[0]["command"]))
    means=[]
    for j in [0,1]:
        stats=get(125,j)["missing_scores"]
        means.append([stats[k]["exact"] for k in ("observed_output_weighted_mean","observed_prompt_weighted_mean")])
    assert means==[["33/5","6"],["15/2","15/2"]] and get(125,1)["missing_scores"]["prompts"][1]["observed_mean"] is None
    assert get(126,1)["layout"]["generation_order"]==[0,1]
    leakage=get(126,1)["information_flow"]
    assert leakage["uniform_average_correct_two_layers"]["exact"]=="0"
    assert leakage["uniform_average_wrong_two_layers"]["exact"]=="1/12"
    assert [r["embedding_gradient"] for r in get(127,1)["gradients"][:2]]==[15,0]
    assert get(127,1)["shared_output_path"][1]["shared_parameter_gradient"]==6
    full=get(128)["release_ledgers"]
    for a,b in zip(full,get(128,1)["release_ledgers"],strict=True):
        assert a["id"]==b["id"] and a["full_declared_window_KV_bytes"]==b["full_declared_window_KV_bytes"]
        assert a["at_comparison_tokens_KV_bytes"]==2*b["at_comparison_tokens_KV_bytes"]
    values={r["id"]:r["full_declared_window_KV_bytes"] for r in full}
    assert values["glm-4-9b-chat-1m"]==16*values["glm-4-9b-chat"]
    assert [r["autograd_gradient"] for r in get(129)["rows"][:2]]==[.125,-.0625]
    assert all(r["theta_before"]==.4 for r in get(129,1)["rows"])
    assert get(130)["oversampling"]["smallest_attempts_for_95_percent"]==11
    assert get(131)["trace_checks"]["staleness"]["drop_using_oldest"]
    assert get(131)["counts"]["scalar_backward"]==160
    assert get(132)["exact_grid_pairs"]==2025
    assert get(132)["counterexamples"]["rs_not_always_better"]["rs"]=="11/25"
    assert get(133)["checks"]["streaming_comparisons"]==3816
    assert get(134)["hand_example"]["skip"][0]["fraction"]=="37/50"
    assert get(134)["hand_example"]["loss_mask_only"][0]["fraction"]=="723/500"
    assert get(135)["finite_20_iteration_counterexample"]["column_error"]>.024
    assert get(135)["finite_20_iteration_counterexample"]["row_error"]==0
    windows=read(work/"windows.json")
    for mode,f in windows["reports"].items():
        local=folder(work,126,1)/"glm-windows"
        key={"train":"windows","cache":"cache","pair":"replicas"}[mode]
        assert digest(local/("my-"+mode+".json"))==f["sha256"]==digest(local/("research/reading/glm-"+key+"-20261211.json"))
    wheel=read(work/"numpy.json")
    assert digest(work/wheel["filename"])==wheel["digests"]["sha256"]
    pair=read(folder(work,126,1)/"glm-windows/my-pair.json")["rows"]
    counts=Counter(r["elements"] for r in pair)
    assert counts=={867840:16,901376:24} and sum(r["elements"] for r in pair)==35518464
    windows["gradients"]=dict(sizes=dict(counts),largest_global_error=max(r["global"]["max_abs"] for r in pair),
                              smallest_local_error=min(r["local"]["max_abs"] for r in pair))
    result=dict(checker=digest(Path(__file__)),reviewed_input=read(HERE/"parallel-pairs-stage.json")["commit"],
                downloads=digest(HERE/"parallel-pairs-downloads.json"),port=4313,archives=packages,
                selected_pages={BOOK[n]:digest(page(n)) for n in range(125,136)},commands=rows,
                windows=windows,wheel=wheel,main_runs=sum(map(len,rows.values())),
                members=sum(r["members"] for r in packages.values()),
                listed=sum(r["listed"] for r in packages.values()))
    write(HERE/"reader-125-135.json",result)
    print(result["main_runs"],result["members"],result["listed"])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    directory=Path(sys.argv[2]).resolve()
    if sys.argv[1]=="download":
        download(directory,Path(sys.argv[3]))
    elif sys.argv[1]=="wheel":
        numpy_wheel(directory)
    elif sys.argv[1]=="run":
        trials(directory)
    elif sys.argv[1]=="extra":
        window_experiments(directory)
    elif sys.argv[1]=="refit":
        refit(directory)
    elif sys.argv[1]=="verify":
        cpu_evidence(directory)
    else:
        raise SystemExit("select download, wheel, run, extra, refit or verify")
