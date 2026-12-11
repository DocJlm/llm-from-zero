"""Count explicit array reads and writes for four elementwise operations and an optional second result."""
import argparse
import json
from pathlib import Path
from runpy import run_path

LAB = run_path(str(Path(__file__).with_name("mechanisms.py")))


def evaluate(cuts, save_second=False):
    if len(cuts) != 3 or set(cuts)-{"0", "1"}:
        raise ValueError("Choose three bits, e.g. 010.")
    steps = [lambda x:x+2, lambda x:3*x, lambda x:max(0,x), lambda x:x-5]
    stops = [j for j,b in enumerate(cuts,1) if b=="1"]+[4]
    initial = LAB["vector_reference"]()
    n = len(initial)
    source = initial
    begin = 0
    side = None
    if save_second and 2 not in stops:
        side = LAB["new_record"]("second",n)
    saved = None
    groups = []
    for end in stops:
        block = LAB["new_record"]("chain",n)
        for i in range(16):
            if i>=n:
                continue
            value = LAB["read_element"](block,"input",source,i)
            for j in range(begin,end):
                value = steps[j](value)
                if j==1 and side is not None:
                    LAB["store_element"](side,i,value)
            LAB["store_element"](block,i,value)
        assert block["writes_per_output"] == [1]*n
        assert [r["address"] for r in block["reads"]] == list(range(n))
        source=block["output"]
        if save_second and end==2:
            saved=source
        groups.append(dict(first=begin+1,last=end,reads=len(block["reads"]),writes=len(block["stores"])))
        begin=end
    if side is not None:
        assert side["writes_per_output"] == [1]*n
        saved=side["output"]
    assert source == [max(3*x+6,0)-5 for x in initial]
    if save_second:
        assert saved == [3*x+6 for x in initial]
    extra = 0 if side is None else len(side["stores"])
    total = sum(row["reads"]+row["writes"] for row in groups)+extra
    assert total == n*(2*len(stops)+int(save_second and cuts[1]=="0"))
    return dict(cuts=cuts,save_second=save_second,groups=groups,elements=n,
                endpoints=2*n,intermediate=total-2*n-extra,extra_write=extra,total=total,
                example_mb=64*total//n,output=source,second=saved)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cuts",default="111",help="1 writes a shared intermediate after this step, 0 keeps it local")
    p.add_argument("--save-second",action="store_true",help="A second consumer needs the output after step 2")
    args=p.parse_args()
    print(json.dumps(evaluate(args.cuts,args.save_second),indent=2))
