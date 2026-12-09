"""Exercise only reviewed scoring functions, never the HTTP clients or dataset loader."""
import ast
from collections import defaultdict
from types import SimpleNamespace
import re
import numpy as np

from part17_reader_zip import ROOT,HERE,read,write,digest

MAN=read(ROOT/"research/manifests/openai--gpt-oss.json")
BASE=ROOT/".references/openai/gpt-oss/gpt_oss/evals"
FACTS=[]
PINS={"aime_eval.py":"d396a16ec7e2dc834a4e7d8086a08d48f788733af203ca3fac67a0c5f393768b",
      "report.py":"50522c2b2eeabfee743c561020487cc0428ff2407547165e7061668acb7cbd64"}


def checked(name,functions=()):
    path=BASE/name
    entry,=[r for r in MAN["files"] if r["path"]=="gpt_oss/evals/"+name]
    assert digest(path)==entry["sha256"]
    info=dict(name=name,sha256=digest(path),executed=[])
    FACTS.append(info)
    tree=ast.parse(path.read_text("utf8"))
    if functions:
        assert digest(path)==PINS[name]
        # These are the two exact audited file versions. No top-level imports or client code.
        ns=dict(re=re,np=np,defaultdict=defaultdict,EvalResult=SimpleNamespace,SingleEvalResult=SimpleNamespace)
        for f in functions:
            node,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==f]
            assert not node.decorator_list
            exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),"exec"),ns)
            info["executed"].append([f,node.lineno,node.end_lineno])
        return ns
    return path.read_text("utf8")


def main():
    cli=checked("__main__.py")
    sampler=checked("responses_sampler.py")
    assert cli.count("n_repeats=1 if args.debug else 8")==2
    assert "max_tokens=131_072" in cli and "https://api.openai.com/v1" in cli
    assert '"max_output_tokens": self.max_tokens' in sampler
    extract=checked("aime_eval.py",["extract_boxed_text"])["extract_boxed_text"]
    report=checked("report.py",["_compute_stat","aggregate_results"])
    rows=[]
    for question,target,answers in [
        ("R",12,[r"\boxed{12}",r"\boxed{10}，更正为 \boxed{12}",r"\boxed{1,012}","我先试了 12，最后没有解出。"]),
        ("S",5,["答 5，回查第 2 步。",r"\boxed{5.0}",r"\boxed{4}","没算出来。"])]:
        for i,text in enumerate(answers,1):
            raw=extract(text)
            try:
                parsed=int(raw)
            except (TypeError,ValueError):
                parsed=None
            rows.append(dict(question=question,attempt=i,target=target,text=text,extracted=raw,parsed=parsed,
                             score=int(parsed==target)))
    assert [r["parsed"] for r in rows]==[12,12,12,12,2,None,4,None]
    def combine(scores):
        cases=[SimpleNamespace(score=s,metrics={},html="",convo=[],example_level_metadata={}) for s in scores]
        return float(report["aggregate_results"](cases).score)
    average=combine([r["score"] for r in rows])
    # A second constructed trace isolates aggregation, with no text extraction.
    attempts=[[1,0,0,0],[0,0,1,0]]
    second=combine([s for group in attempts for s in group])
    assert average==0.5 and second==0.25 and all(any(group) for group in attempts)
    result=dict(commit=MAN["commit"],files=FACTS,rows=rows,average=average,
                binary_examples=attempts,binary_mean=second,any_hit_fraction=1.0,
                scope="原创回答。仅执行列出的抽取与汇总函数，整数转换和比对由本书复写。未加载评测题、模型或远程评分器。")
    write(HERE/"gpt-protocols-scoring.json",result)
    write(ROOT/"labs/26-gpt-oss/extracted-examples.json",dict(commit=MAN["commit"],rows=rows,
          binary_examples=attempts,scope=result["scope"]))
    print(average,second)


if __name__=="__main__":
    assert __debug__
    main()
