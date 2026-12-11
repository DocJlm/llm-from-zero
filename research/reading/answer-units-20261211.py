"""Recheck the chapter snippets and distinguish submitted IDs from repeated chart rows."""
import ast
from collections import Counter,defaultdict
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DOC=ROOT/"docs/zh-cn"
REF=ROOT/".references"


def read(path):
    return json.loads(path.read_bytes())


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def snippet():
    p=DOC/"course/02-computer-python/exceptions-and-debugging.md"
    part=p.read_text("utf8").split("{#type-or-count}",1)[1].split("## 让程序停住",1)[0]
    first,second=re.findall(r"~~~python\n(.*?)^~~~",part,re.S|re.M)
    assert "return 1" in first and "return full + 1" in second
    prelude,tests=first.split("if not __debug__:")
    guard="if not __debug__:"+tests
    summary=[]
    trials=[
        ("original",first,False,"AssertionError: 多出一题需要新页"),
        ("optimized",first,True,"RuntimeError: 请用普通模式运行检查"),
        ("fixed",second+"\n"+guard,False,None),
        ("dropped-remainder",second.replace("return full + 1","return full")+"\n"+guard,False,"AssertionError"),
        ("always-extra",second.replace("return full\n","return full + 1\n")+"\n"+guard,False,"AssertionError"),
        ("extra-empty",prelude+"\nassert pages(0) == 0",False,"AssertionError")]
    with TemporaryDirectory() as folder:
        code=Path(folder)/"check_pages.py"
        for name,source,opt,err in trials:
            code.write_bytes(source.encode())
            cmd=[sys.executable,"-B","-I","-S","-X","utf8"]+(["-O"] if opt else [])+[code.name]
            process=subprocess.run(cmd,cwd=folder,timeout=20,capture_output=True)
            last=process.stderr.decode("utf8").strip().splitlines()[-1] if process.stderr else None
            assert process.returncode==int(bool(err)) and last==err and not process.stdout,(name,last)
            summary.append(dict(test=name,source=digest(code),exit=process.returncode,last=last))
    return dict(markdown=digest(p),tests=summary)


def o_series():
    module=run_path(str(HERE/"openai-o-series-20261210.py"))
    sources,labels,bars=module["sources"]()
    replay=module["reader"](module["ZIP"])
    table=module["score_sheet"]()
    counts=read(ROOT/"docs/.vitepress/theme/data/answer-units.json")["votes"]
    assert [[d["covered"],d["all_four"],d["arrangements"]] for d in table]==counts["masks"][8]["joint"]
    assert replay["listing"]=="30 22 14 0"
    # Four rounds, exactly two different wrong questions per round.
    masks=[(1<<a)|(1<<b) for a in range(10) for b in range(a+1,10)]
    distribution=Counter({0:1})
    for _ in range(4):
        updated=Counter()
        for bits,multiplicity in distribution.items():
            for mask in masks:
                updated[bits | mask]+=multiplicity
        distribution=updated
    perfect=Counter()
    for bits,n in distribution.items():
        perfect[10-bits.bit_count()]+=n
    assert sum(perfect.values())==45**4 and sorted(perfect)==list(range(2,9))
    return dict(originals=sources,labels=labels,chart_data=bars,four_signed_slips=replay["listing"],
                example_sha256=replay["printed_example_sha256"],cases=sorted(perfect.items()),
                mask_assignments=sum(perfect.values()))


def r1():
    stats=run_path(str(HERE/"r1-distill-geometry-20261210.py"))["verify"]()
    assert stats==read(HERE/"r1-distill-geometry-20261210.json")
    rows=stats["paper_tables"]["S4.T6"]
    q,d=(list(map(Decimal,rows["DeepSeek-R1-"+k+"-Qwen-32B"])) for k in ["Zero","Distill"])
    path_a=[d[0]-q[0],d[1]-d[0]]
    path_b=[q[1]-q[0],d[1]-q[1]]
    assert sum(path_a)==sum(path_b)==Decimal("36.3")
    assert rows["QwQ-32B-Preview"]==["50.0","60.0"]
    release=REF/"r1-distill-geometry/may-0528/README.md"
    s=release.read_text("utf8")
    assert "generate 16 responses per query to estimate pass@1" in s
    def cells(c):
        line,=[line for line in s.splitlines() if line.startswith("| "+c+" ")]
        return [field.strip() for field in line.split("|")][2:4]
    l,r=cells("Qwen3-8B"),cells("DeepSeek-R1-0528-Qwen3-8B")
    assert (l,r)==(["76.0","67.3"],["86.0","76.3"])
    assert re.search(r"AIME 2025 \(Pass@1\)\s*\|\s*70\.0\s*\|\s*87\.5",s)
    view=read(ROOT/"docs/.vitepress/theme/data/answer-units.json")["tokens"]
    old=read(HERE/"r1-may-tokenizers-20261210.json")
    for row in view["rows"]:
        saved,=[x for x in old["samples"] if x["text"]==row["input"]]
        for key,result in row["versions"].items():
            assert result["ids"]==saved["ids"][key]
            assert result["decode"][key]["text"]==saved["decoded"][key]
    # Compare by integer position instead of starting with the intersection of token strings.
    vocab=[]
    for kind in ["teacher","student"]:
        content=read(REF/"r1-distill-geometry/may-0528"/kind/"tokenizer.json")["model"]["vocab"]
        vocab.append(dict(zip(content.values(),content.keys())))
    a,b=vocab
    fixed=[i for i in range(len(a)) if a[i]==b[i]]
    assert fixed==view["same_ids"] and a[276]=="an"
    size=len(a)+len(b)-len(set(a.values()).union(b.values()))
    assert size==view["shared"]==84030
    return dict(paper=stats["paper_sha256"],repo=stats["readme_sha256"],table6=rows,
                path_a=list(map(str,path_a)),path_b=list(map(str,path_b)),may=digest(release),
                may_student=r,may_comparison=l,fixed_keys_at_same_id=fixed,shared=size)


def chart():
    directory=REF/"claude-vision-history"
    folder=directory/"model-code"
    source=run_path(str(HERE/"chartqa-evaluator-20261210.py"))["verify"]()
    model=ast.parse((folder/"vqa_data.py").read_bytes())
    cls=next(n for n in model.body if isinstance(n,ast.ClassDef) and n.name=="VQAEvaluator")
    methods=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in ("setAccuracy","evaluate_raw")]
    init=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=="__init__")
    reference,=[n for n in init.body if isinstance(n,ast.For)
                and ast.unparse(n.iter)=="zip(self.questions_ids, self.outputs)"]
    code=ast.parse((folder/"vqa.py").read_bytes())
    submit,=[n for n in ast.walk(code) if isinstance(n,ast.For) and isinstance(n.target,ast.Tuple)
             and ast.unparse(n.target)=="(qid, ans)" and 330<n.lineno<348]
    assert len(methods)==2
    ns={"tqdm":lambda items,**kw:items}
    def execute(statements):
        exec(compile(ast.Module(body=statements,type_ignores=[]),"from-pinned-chartqa","exec"),ns)
    execute(methods)
    def case(ids,order):
        labels=["20","20","36"]
        answers=["19","20","36"]
        state=SimpleNamespace(qidtoans={},questions_ids=ids,outputs=labels,n=2)
        state.setAccuracy=ns["setAccuracy"].__get__(state)
        ns.update(self=state,quesid2ans={},ques_ids=[ids[i] for i in order],pred_ans=[answers[i] for i in order])
        execute([reference,submit])
        got=ns["quesid2ans"]
        score=ns["evaluate_raw"](state,got)["overall"]
        return dict(ids=ids,submission_order=order,remaining=len(got),score=score)
    cases=[case(ids,order) for ids in [[1,2,3],[1,1,3]] for order in [[0,1,2],[1,0,2]]]
    assert [x["score"] for x in cases]==[66.67,66.67,100.0,50.0]
    whole=[]
    for key in ["human","augmented"]:
        data=read(directory/("test_"+key+".json"))
        whole.extend((key,k,r) for k,r in enumerate(data))
    groups=defaultdict(list)
    for name,i,r in whole:
        groups[r["imgname"],r["query"]].append((name,i,r["label"]))
    assert all(len({r[2] for r in block})==1 for block in groups.values())
    repeats=[[[x[0],x[1]] for x in block] for block in groups.values() if len(block)>1]
    check=read(ROOT/"docs/.vitepress/theme/data/answer-units.json")["charts"]
    assert repeats==check["repeat_locations"]
    sizes=Counter(r["imgname"] for _,_,r in whole)
    gap=sum(max(Fraction(1,len(sizes))-Fraction(m,len(whole)),0) for m in sizes.values())
    assert str(gap)==check["max_gap"]
    return dict(sha=source["sources"],read_lines=[[reference.lineno,reference.end_lineno],[submit.lineno,submit.end_lineno]],
                synthetic_id_cases=cases,full_rows=len(whole),distinct_image_questions=len(groups),
                conflicting_labels=0,repeats=repeats,max_gap=str(gap))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    out={}
    for f in (snippet,o_series,r1,chart):
        out[f.__name__]=f()
        print(f.__name__,"passed",flush=True)
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(out,ensure_ascii=False,indent=2)+"\n").encode())
