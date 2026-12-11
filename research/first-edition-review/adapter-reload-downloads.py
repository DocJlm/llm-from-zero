"""Reopen the six browser downloads and check old tasks and the new handoff."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT,HERE,read,write,digest

STEM="adapter-reload"
ROOTS=["research-question","evidence-reading","replication-target"]
LABS=[Path("labs")/(str(115+i)+"-"+name) for i,name in enumerate(ROOTS)]


def unpack(tmp):
    taken=ROOT/"tmp"/(STEM+"-ordinary-reader")
    table=read(HERE/"lab-deliverables.json")["materials"]
    locks={Path(url).name:item["sha256"] for name in ROOTS for url,item in table[name]["packages"].items()}
    locks[STEM+".zip"]=read(HERE/(STEM+"-bundle.json"))["sha256"]
    assert set(locks)==set(read(HERE/(STEM+"-ordinary-browser.json"))["downloads"])
    roots={}
    for name,h in locks.items():
        archive=taken/name
        assert digest(archive)==h
        dest=tmp/archive.stem
        with ZipFile(archive) as z:
            assert z.testzip() is None
            assert all(dest in (dest/k).resolve().parents for k in z.namelist())
            z.extractall(dest)
        roots[archive.stem]=dest if (dest/"labs").is_dir() else dest/archive.stem
    return roots,locks


def run(root,*args,code=0,engine=sys.executable):
    p=subprocess.run([engine,"-E","-B","-X","utf8",*args],cwd=root,capture_output=True,timeout=200)
    assert p.returncode==code,(args,p.returncode,p.stderr[-400:])
    return p.stdout


def weights(main,extra):
    lab=LABS[0]
    cases=read(main/lab/"author-cases-v1.json")
    assert cases==read(extra/lab/"author-cases-v1.json")
    q={}
    for n in ("timeout","not_run","unknown_a_b"):
        cases["cases"][5]["B"]={"state": "timeout" if n=="timeout" else "not_run","success":None}
        if n=="unknown_a_b":
            cases["cases"][0]["A"]=dict(state="not_run",success=None)
        write(main/"input.json",cases)
        result=json.loads(run(main,lab/"summarize_v1.py","--input","input.json","--output",n))
        assert read(main/n/"report.json")==result
        assert result["conditions"]["B"]["success_given_complete"]=="6/7"
        if n=="timeout":
            assert result["question_weighted_difference"]=="3/8" and result["equal_parent_difference"]=="1/3"
        else:
            assert result["question_weighted_difference"] is None and result["equal_parent_difference"] is None
        q[n]=result["difference_bounds"]
    assert q=={"timeout":["3/8","3/8"],"not_run":["3/8","1/2"],"unknown_a_b":["3/8","5/8"]}
    total=Counter()
    for bits in product((0,1),repeat=16):
        a,b=bits[:8],bits[8:]
        delta=sum(b)-sum(a)
        parents=sum(sum(b[i:j])-sum(a[i:j]) for i,j in ((0,2),(0,2),(2,4),(2,4),(4,8)))
        total["opposite" if parents*delta<0 else "one_tie" if (parents==0)!=(delta==0) else "other"]+=1
    got=json.loads(run(extra,lab/"compare_weights.py","--census"))["census"]
    assert got["all_tables"]==sum(total.values())==65536 and all(got[key]==v for key,v in total.items())
    source=extra/lab/"compare_weights.py"
    sys.path.insert(0,str(source.parent))
    try:
        func=runpy.run_path(str(source))["budget"]
    finally:
        sys.path.pop(0)
    bins=[]
    for length in range(513):
        out=func(length)["packing"]
        stream=[1]*150+[2]*160+[3]*122+[4]*90
        kept=stream[:512-length]
        for policy,n in (("A",2),("B",4)):
            assert out[policy]["kept"]==[kept.count(i+1) for i in range(n)]
        bins.append(out["B"]["kept"])
    return dict(bounds=q,census=dict(total),budgets=len(bins),
                edges={str(k):bins[k] for k in (0,79,80,81,201,202,512)})


def formulas(work):
    lab=LABS[1]
    doc=read(work/lab/"numeric-inputs-v1.json")
    result=json.loads(run(work,lab/"check_arithmetic_v1.py","--input",lab/"numeric-inputs-v1.json","--output","normal"))
    target=result["rates"]
    assert target["throughput_relative_increase"]=="106/325"
    assert target["fixed_work_time_relative_reduction"]=="106/431"
    assert result["table5_second_minus_first_percentage_points"]==dict(WikiSQL="0",MultiNLI="2/5")
    examples=[]
    for p in range(1,13):
        for i in range(p*4+1):
            examples.append(dict(name=str(p)+"-"+str(i),p=p,sum_sigma_squared=str(Fraction(i,4))))
    doc["formula_cases"]=examples
    write(work/"expanded.json",doc)
    rows=json.loads(run(work,lab/"check_arithmetic_v1.py","--input","expanded.json","--output","expanded"))["formula_cases"]
    for row,item in zip(rows,examples,strict=True):
        assert row["name"]==item["name"]
        p=item["p"]
        definition=Fraction(item["sum_sigma_squared"])/p
        assert Fraction(row["from_definition"])==Fraction(row["derived_expression"])==definition
        assert Fraction(row["printed_expression"])-definition==Fraction(1-p,p)
        assert row["printed_matches_definition_for_this_case"] is (p==1)
    return dict(throughput=target,examples=len(rows),equal=sum(r["printed_matches_definition_for_this_case"] for r in rows))


def prior(main,extra):
    lab=LABS[2]
    assert digest(main/lab/"protocol-v1.json")==digest(extra/lab/"protocol-v1.json")
    run(main,"-m","unittest","discover","-s",lab,"-p","test_contract_v1.py","-v")
    out=[]
    names=[(main/lab/"results/reference-v1/execution/report.json",main/lab/"fixture-v1.json"),
           (extra/"research/first-edition-review/part17-lab117/challenge.json",extra/lab/"probe-null-direction.json")]
    for report,fixture in names:
        data=run(extra,lab/"inspect_rows.py","--report",report,"--fixture",fixture)
        lines=[s for s in data.decode().splitlines() if "declared=" in s]
        assert len(lines)==45 and all("declared=000" in s for s in lines)
        out.append(dict(source=digest(report),fixture=digest(fixture),states=len(lines),
            patterns=dict(Counter(s.partition(" ")[2] for s in lines)),stdout=sha256(data).hexdigest()))
    return out


def current(work):
    lab=LABS[2]/STEM
    script=lab/"collect.py"
    source=Path("my-lora-source")
    folder=Path("my-reload")
    run(work,script,"--source",source,"--fetch-only")
    run(work,script,"--source",source,"--out",folder)
    file=work/folder/"results.json"
    assert digest(file)==digest(work/lab/"results.json")
    assert len(list((work/folder).glob("*/*.pt")))==192
    run(work,script,"--source",source,"--out",folder,code=2)
    assert digest(file)==digest(work/lab/"results.json")
    out=run(work,lab/"replay.py","--report",file)
    assert json.loads(out)["selected"]["initial"][-1]==[15]
    py32=subprocess.check_output(["py","-V:3.12-32","-I","-S","-B","-X","utf8","-c","import sys;print(sys.executable)"]).decode().strip()
    variants=read(HERE/(STEM+"-guard.json"))["examples"]
    for row in variants:
        args=[lab/"replay.py",*row["args"]]
        new=run(work,*args)
        assert new==run(work,*args,engine=py32)
        assert json.loads(new)["selected"]["matches"]==row["passes"]
    names=["README.md","LICENSE.md","layers.py","utils.py"]
    return dict(reports_identical=True,observations=960,files=192,second_write_refused=True,sha256=digest(file),
                sources={n:digest(work/source/n) for n in names},
                interpreters=[run(work,"-c","import sys,struct;print(sys.version.split()[0],struct.calcsize('P')*8)",engine=m).decode().strip()
                              for m in [py32,sys.executable]],identical_examples=len(variants))


def main():
    with TemporaryDirectory() as text:
        roots,locks=unpack(Path(text).resolve())
        a=weights(roots["research-question-v1"],roots["weight-reversal"])
        b=formulas(roots["evidence-reading-v1"])
        c=prior(roots["replication-target-v1"],roots["linear-directions"])
        d=current(roots[STEM])
        write(HERE/(STEM+"-downloads.json"),dict(checker=digest(Path(__file__)),archives=locks,weights=a,formulas=b,prior=c,fresh=d))
        print(a["census"],a["budgets"],b["examples"],b["equal"],len(c),d["sha256"],d["interpreters"])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
