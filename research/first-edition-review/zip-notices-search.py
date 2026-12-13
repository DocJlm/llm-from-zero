"""Run only the notice lookups on the targeted local previews, not the full site's query set."""
from pathlib import Path
from importlib import import_module
import json
import sys
from part17_reader_zip import HERE,read,write,digest

source=HERE/"zip-notices-search.js"
prior=HERE/"code-review-search-cases.json"
plan=HERE/"zip-notices-search-cases.json"


def check(work,cli):
    case=dict(query="实验包的来源与许可在哪里",target="/llm-from-zero/zh-cn/resources/#lab-package-notices")
    cases=read(prior)
    assert case not in cases["targets"]
    cases["targets"].append(case)
    write(plan,cases)
    verified={}
    for mode,port in [("normal",4335),("pages",4336)]:
        stamp=work/("notice-"+mode+".json")
        origin=f"http://127.0.0.1:{port}"
        config=dict(plan=case,mode=mode,origin=origin)
        runner=work/(mode+"-notice-search.js")
        runner.write_text(source.read_text("utf8").replace("__CONFIG__",json.dumps(config,ensure_ascii=False)),"utf8")
        result=import_module("kimi-sparse").exercise(cli,runner)
        assert not result["errors"] and result["mode"]==mode,result["errors"][:3]
        assert len(result["results"])==6
        assert [r["rank"] for r in result["results"] if r["query"]==case["query"]]==[1,1]
        verified[mode]=dict(stamp=digest(stamp),port=port,**result)
    assert verified["normal"]["results"]==verified["pages"]["results"]
    return dict(files={f.name:digest(f) for f in [Path(__file__),source,plan,prior,HERE/"kimi-sparse.py"]},
                full_site=False,other_queries_run=False,local_only=True,**verified)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    report=check(Path(sys.argv[1]),sys.argv[2])
    write(HERE/"zip-notices-search-local.json",report)
    print(report["normal"]["results"])
