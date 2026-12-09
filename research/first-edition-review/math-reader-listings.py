"""Exercise the four standalone code blocks from section 313, never the upstream tutorials."""
from pathlib import Path
import contextlib
import hashlib
import io
import json
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DOC="docs/zh-cn/course/03-math-ml/classification-metrics-and-thresholds.md"
OLD="a5d10d2c85f32f123459dc074647f3b32241dcc9"


def execute(src):
    buf=io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(src,"section313","exec"),{})
    except Exception as e:
        return dict(error=type(e).__name__,message=str(e))
    return dict(lines=buf.getvalue().splitlines())


def check(raw,strict):
    blocks=re.findall(r"^```python\n(.*?)^```",raw.decode("utf8"),re.S|re.M)
    assert len(blocks)==4
    base=[execute(b) for b in blocks]
    assert all("lines" in r for r in base)
    bad=[]
    def case(i,initial,invalid):
        assert blocks[i].count(initial)==1,initial
        outcome=execute(blocks[i].replace(initial,invalid))
        if strict:
            assert outcome.get("error")=="ValueError",(invalid,outcome)
        bad.append(dict(block=i+1,replaced=initial,by=invalid,outcome=outcome))
    for i,head in [(0,"truth = [1,"),(1,"truth = [0,"),(2,"validation_y = [1,"),(3,"labels = [1] * 8")]:
        for x in ("True","1.0","'1'","[1]"):
            case(i,head,head.split("[")[0]+"["+x+("] * 8" if i==3 else ","))
    case(1,"classes = [0, 1, 2]","classes = [0, 1, 2, 2]")
    case(1,"classes = [0, 1, 2]","classes = [False, 1, 2]")
    for value in ["True","1.1","-0.1","float('nan')","float('inf')","'0.8'"]:
        case(2,"[.3, .5, .7]",f"[{value}]")
        case(2,"validation_p = [.9,",f"validation_p = [{value},")
        case(3,"probabilities = [.8] * 10",f"probabilities = [.8] * 9 + [{value}]")
    case(2,"[.3, .5, .7]","[]")
    for edges in ("[0., .5, .5, 1.]","[0., 1.1]","[False, 1.]","[0., float('nan'), 1.]","[]"):
        case(3,"edges = [0.0, 0.5, 1.0]","edges = "+edges)
    case(3,"labels = [1] * 8","labels = [1] * 7")
    case(3,"probabilities = [.8] * 10","probabilities = []")
    return dict(sha256=hashlib.sha256(raw).hexdigest(),examples=base,bad=bad)


if __name__=="__main__":
    assert __debug__
    old=check(subprocess.check_output(["git","show",OLD+":"+DOC],cwd=ROOT),False)
    new=check((ROOT/DOC).read_bytes(),True)
    assert old["examples"]==new["examples"]
    result=dict(source=DOC,previous_commit=OLD,python=sys.version.split()[0],previous=old,current=new)
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(len(new["examples"]),len(new["bad"]),sum("error" not in a["outcome"] for a in old["bad"]))
