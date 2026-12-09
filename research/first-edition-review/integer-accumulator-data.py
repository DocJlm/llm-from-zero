"""Check each step by bitwise addition and replay the printed listing in the verified ZIP."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from importlib import import_module
from itertools import permutations,product
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

sys.path.insert(0,str(ROOT/"research/reading"))
adder=import_module("easy-vibe-cpu-20261210")
DOC=ROOT/"docs/zh-cn/course/13-inference-deployment/affine-quantization.md"
VUE=ROOT/"docs/.vitepress/theme/components/IntegerAccumulator.vue"
MODEL=ROOT/"docs/.vitepress/theme/utils/integerAccumulator.mjs"
MANIFEST=HERE/"part13-bundle.json"
PACK=read(MANIFEST)
LAB=Path("labs/77-affine-quantization")
OUTPUT=LAB/"outputs/rational-report.json"
PAIRS=[([0,1,4,6,15],[15,15,4,15,15]),([0,1,4,6,15],[0,1,4,6,15]),([15]*5,[15]*5)]


def listing():
    return DOC.read_text("utf8").split("{#integer-replay}",1)[1].split("```python\n",1)[1].split("```",1)[0]


def trace(k,bits,order):
    w,x=PAIRS[k]
    size=1<<bits
    low,high=-size//2,size//2-1
    exact=wrap=clip=0
    steps=[]
    for j in order:
        value=(w[j]-4)*(x[j]-4)
        exact+=value
        word,carry,overflow=adder.ripple(wrap%size,value%size,bits)
        assert overflow==(not low<=wrap+value<=high)
        wrap=word if word<=high else word-size
        assert wrap==(exact-low)%size+low
        word,_,overflow=adder.ripple(clip%size,value%size,bits)
        signed=word if word<=high else word-size
        bound=(low if clip<0 else high) if overflow else signed
        assert bound==min(high,max(low,clip+value))
        clip=bound
        steps.append(dict(term=j+1,product=value,exact=exact,wrap=wrap,clip=clip,outside=not low<=exact<=high))
    first=next((i for i,s in enumerate(steps,1) if s["outside"]),0)
    return dict(k=k,bits=bits,reverse=order==tuple(range(4,-1,-1)),steps=steps,low=low,high=high,first=first,
                scaled=[str(Fraction(n,16)) for n in (exact,wrap,clip)])


def reference():
    rows=[trace(k,b,tuple(range(4,-1,-1) if r else range(5))) for k,b,r in product(range(3),range(8,12),[False,True])]
    assert rows[0]["scaled"]==["33/8"]*3
    assert rows[1]["scaled"]==["33/8","33/8","25/8"] and rows[1]["first"]==2
    assert [r["first"] for r in rows[::2]]==[0,0,0,0,5,0,0,0,2,3,5,0]
    return rows


def bounds():
    terms={(w-4)*(x-4) for w,x in product(range(16),repeat=2)}
    assert (min(terms),max(terms))==(-44,121)
    reachable={0}
    reach=[]
    for i in range(1,6):
        reachable={s+t for s in reachable for t in terms}
        assert min(reachable)==-44*i and max(reachable)==121*i
        reach.append(dict(length=i,distinct=len(reachable),minimum=min(reachable),maximum=max(reachable)))
    assert min(b for b in range(1,32) if -(1<<(b-1))<=min(reachable) and max(reachable)<1<<(b-1))==11
    orders=[trace(0,8,order) for order in permutations(range(5))]
    assert all(r["scaled"][:2]==["33/8","33/8"] for r in orders)
    counts=dict(sorted(Counter(str(r["steps"][-1]["clip"]) for r in orders).items()))
    assert set(counts)=={"50","66"}
    return dict(pairs=256,products=len(terms),reach=reach,minimum_bits=11,orders=len(orders),
                overflow_orders=sum(r["first"]>0 for r in orders),saturated_results=counts)


def examples(archive):
    assert digest(archive)==PACK["sha256"]=="af4937ef8aa84480a2c575c7b778b748f3f5fba93b015514bb29559add563d1a"
    with TemporaryDirectory() as temp,ZipFile(archive) as z:
        root=Path(temp)
        prefix="inference-experiments/"
        assert sorted(z.namelist())==sorted(prefix+k for k in PACK["members"])
        for name,h in PACK["members"].items():
            raw=z.read(prefix+name)
            assert sha256(raw).hexdigest()==h
            if not name.startswith(LAB.as_posix()+"/"):continue
            dest=(root/name).resolve()
            assert dest.is_relative_to(root.resolve()) and raw==(ROOT/name).read_bytes()
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(raw)
        def run(*args):
            result=subprocess.run([sys.executable,"-B","-S","-X","utf8",*args],cwd=root,check=True,capture_output=True,timeout=25)
            return result.stdout.decode("utf8").splitlines()
        run(LAB/"affine_quantization.py","--output","fresh.json")
        old,new=read(root/OUTPUT),read(root/"fresh.json")
        assert new["python"]==sys.version.split()[0]
        versions=[old["python"],new["python"]]
        for report in (old,new):
            assert report.pop("created_utc").endswith("+00:00")
            del report["python"]
        assert new==old
        record=new["scalar_affine"]
        assert record["scale"]["exact"]=="1/4" and record["zero_point"]==4
        assert record["unpacked_valid_codes"]==PAIRS[0][0] and record["true_count"]==5 and record["packed_hex"]=="0146f4"
        src=listing()
        runs=[]
        for row in reference():
            code=src
            if not row["reverse"]:code=code.replace("reversed(pairs)","pairs")
            if row["k"]==1:code=code.replace("inputs = [15, 15, 4, 15, 15]","inputs = weights")
            if row["k"]==2:code=code.replace("inputs = [15, 15, 4, 15, 15]","weights = inputs = [15]*5")
            code=code.replace("bits = 8","bits = "+str(row["bits"]))
            assert (code==src)==(row["k"]==0 and row["bits"]==8 and row["reverse"])
            (root/"sum_codes.py").write_bytes(code.encode())
            header,*body=run("sum_codes.py")
            assert header=="乘积 精确 回绕 饱和"
            assert [list(map(int,s.split())) for s in body]==[[step[k] for k in ("product","exact","wrap","clip")] for step in row["steps"]]
            runs.append(sha256(("\n".join(body)+"\n").encode()).hexdigest())
        return dict(original=digest(root/OUTPUT),versions=versions,compared=sorted(old),rows_sha256=runs)


if __name__=="__main__":
    assert __debug__
    output=dict(runner=digest(Path(__file__)),adder=digest(Path(adder.__file__)),document=digest(DOC),
                vue=digest(VUE),model=digest(MODEL),manifest=digest(MANIFEST),archive=PACK["sha256"],
                members=len(PACK["members"]),python=sys.version.split()[0],bounds=bounds(),
                paths=reference(),examples=examples(ROOT/PACK["archive"]),
                scope="从原包提取 Lab77 并重跑。固定五对码和两组扩展，四种位宽，两种顺序，核正文原程序及 23 个变体。纯整数规则，无推理与设备性能结论。")
    write(Path(__file__).with_suffix(".json"),output)
    print(output["bounds"],len(output["paths"]),output["examples"]["versions"])
