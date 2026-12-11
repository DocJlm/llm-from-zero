"""Replay both downloaded archives and independently check every UI setting."""
from collections import Counter
from fractions import Fraction
from itertools import product
from pathlib import Path
import json
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from part17_reader_zip import ROOT,HERE,read,write,digest

NOTE = ROOT/"research/reading/record-units-20261211.json"
EXPECTED = "2a54fa72ceb7401bbe710f88dde2b0671b4f71a34e79f7bb740cf481465e7c46"
FOUR="first-four-labs/first-four-labs.zip"
TINY="125-tinystories-audit/tinystories-audit-v2.zip"
MANIFEST=HERE/"record-weights-cases.json"


def cli(work, args, *, ok=True):
    p=subprocess.run([sys.executable,"-S","-B","-X","utf8",*args],cwd=work,capture_output=True)
    if not ok:
        assert p.returncode>0 and not p.stdout and p.stderr
        return p.stderr.decode("utf8")
    assert p.returncode==0 and not p.stderr,p.stderr
    return json.loads(p.stdout)


def cases(downloads=None):
    assert digest(NOTE)==EXPECTED
    reference=read(NOTE)
    code={}
    actual={}
    with TemporaryDirectory() as folder:
        target=Path(folder).resolve()/"拆开 一份"
        for key in (FOUR,TINY):
            src=ROOT/"docs/public/labs"/key
            raw=downloads/src.name if downloads else src
            assert digest(raw)==digest(src)==reference["archives"][key]
            with ZipFile(raw) as z:
                assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
                assert all(target in (target/n).resolve().parents for n in z.namelist())
                z.extractall(target)
        dir4=target/"first-four-labs"
        lab4=dir4/"labs/04-practice-audit"
        lab125=target/"labs/125-tinystories-audit"
        for lab,files in [(lab4,["data/practice.jsonl","configs/default.json","audit.py","practice_io.py","practice_tools.py"]),
                          (lab125,["audit.py","examples-v1.json","facts-v1.json"])]:
            for name in files:
                rel="labs/"+lab.name+"/"+name
                assert digest(lab/name)==digest(ROOT/rel)
                code[rel]=digest(lab/name)
        def excerpt(slug,anchor):
            src=(ROOT/("docs/zh-cn/labs/"+slug+".md")).read_text("utf8").split("{#"+anchor+"}")[1].split("\n## ")[0]
            cmd,=re.findall(r'~~~(?:shell|powershell)\npython -B -X utf8 ([^\n]+)\n~~~',src)
            return src,cmd.split()

        four,cmd=excerpt("practice-audit","split-one-record")
        rows=[json.loads(v) for v in (lab4/"data/practice.jsonl").read_bytes().splitlines()]
        two,=re.findall(r"~~~jsonl\n(.*?)\n~~~",four,re.S)
        new=[json.loads(r) for r in two.splitlines()]+rows[1:]
        assert len(new)==5 and new[0]["id"]!=new[1]["id"]
        base=cli(dir4,[cmd[0]])
        assert base["summary"]==dict(record_count=4,total_correct=28,total_questions=40,met_count=2,accuracy=.7)
        actual["practice"]=[base]
        for n,want in [(4,3),(5,2)]:
            if n!=4:
                new[0]["correct"],new[1]["correct"]=n,8-n
            (lab4/"data/split.jsonl").write_bytes(b"".join((json.dumps(r,ensure_ascii=False)+"\n").encode() for r in new))
            answer=cli(dir4,cmd)
            assert answer["summary"]==dict(record_count=5,total_correct=28,total_questions=40,met_count=want,accuracy=.7)
            actual["practice"].append(answer)
        new[1]["id"]=new[0]["id"]
        (lab4/"data/split.jsonl").write_bytes(b"".join((json.dumps(r)+"\n").encode() for r in new))
        assert "第 2 行：记录编号 r001a 已在第 1 行出现" in cli(dir4,cmd,ok=False)

        calc=runpy.run_path(str(lab4/"practice_tools.py"))["summarize"]
        splits=[]
        for i,r in enumerate(rows):
            n,c=r["question_count"],r["correct"]
            hist=Counter()
            for k in range(1,n):
                for x in range(max(0,c-n+k),min(k,c)+1):
                    parts=[dict(r,id="part1",correct=x,question_count=k),
                           dict(r,id="part2",correct=c-x,question_count=n-k)]
                    dataset=rows[:i]+parts+rows[i+1:]
                    result=calc(dataset)
                    assert result["total_questions"]==40 and result["total_correct"]==28
                    avg=sum(Fraction(v["correct"],v["question_count"]) for v in dataset)/5
                    splits.append([i,k,x,c-x,n-k,result["met_count"],str(avg)])
                    hist[str(result["met_count"])]+=1
            assert hist==reference["practice"]["by_record_then_met"][r["id"]]
        assert len(splits)==110
        _,cmd=excerpt("tinystories-audit","hide-a-prompt")
        src=read(lab125/"examples-v1.json")
        src["missingness_example"][1]["scores"]=[None,None]
        write(lab125/"missing-pair.json",src)
        status=cli(target,cmd)
        assert status["completed"] and status["model_calls"]==0
        file=target/"labs/runs/missing-pair/report.json"
        reported=read(file)["missing_scores"]
        assert reported["prompts"][1]["observed_mean"] is None and reported["observed_outputs"]==4
        assert all(reported["observed_"+k+"_weighted_mean"]["exact"]=="15/2" for k in ["output","prompt"])
        actual["missing"]=reported
        before=digest(file)
        assert "already exists" in cli(target,cmd,ok=False) and digest(file)==before
        assess=runpy.run_path(str(lab125/"audit.py"))["score_groups"]
        masks=[]
        for mask in product([0,1],repeat=6):
            bits="".join(map(str,mask))
            obj=[dict(r,scores=[v if mask[2*i+j] else None for j,v in enumerate(r["scores"])])
                 for i,r in enumerate(src["grouped_scores"])]
            out=assess(obj)
            row=reference["ratings"]["patterns"][bits]
            assert [out["observed_outputs"],sum(r["observed"]>0 for r in out["prompts"])]==[row["observed"],row["represented_prompts"]]
            for kind in ("prompt","output"):
                metric=out["observed_"+kind+"_weighted_mean"]
                assert (metric["exact"] if metric else None)==row[kind+"_mean"]
            masks.append([bits,row["observed"],row["represented_prompts"],row["output_mean"],row["prompt_mean"]])
        assert len(masks)==64
        return dict(checker=digest(Path(__file__)),reference=EXPECTED,assets=reference["archives"],
                    files=code,rejected=["duplicate split ID","existing output"],cli=actual,splits=splits,masks=masks)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    result=cases()
    if sys.argv[1:]==["--write"]:
        write(MANIFEST,result)
    else:
        assert not sys.argv[1:] and result==read(MANIFEST)
    print(sys.version,digest(MANIFEST))
