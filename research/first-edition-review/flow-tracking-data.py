"""Compare the complete Lab111 archive with the public point subsets without new integration."""
from hashlib import sha256
from importlib import import_module
import json
import math
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from part17_reader_zip import ROOT, HERE, read, digest, write

reader = import_module("part16-lab111-points-reader")
DOC = ROOT/"docs/zh-cn/course/16-multimodal/flow-matching.md"
BUNDLE = reader.BUNDLE
PUBLIC = reader.PUBLIC
PACK = PUBLIC/"flow-points.zip"
COMMAND = [sys.executable,"-B","-S","-X","utf8"]
SLOTS = (0,63,255)


def exercises(archive):
    assert digest(archive)==read(BUNDLE)["sha256"]
    commands = re.findall(r"^python -B -S -X utf8 (labs/111-flow-matching/b_read_points\.py --slot [^\n]+)$",
                          DOC.read_text("utf8"),re.M)
    assert len(commands)==5
    rows=[]
    with TemporaryDirectory(prefix="终点 核验 ") as tmp:
        root=Path(tmp)
        reader.common.unpack(archive,BUNDLE,root)
        for command in commands:
            args=command.split()
            assert args[0]=="labs/111-flow-matching/b_read_points.py"
            result=subprocess.run(COMMAND+args,cwd=root,capture_output=True,check=True,timeout=60)
            assert not result.stderr
            rows.append(json.loads(result.stdout))
    assert [r["slot"] for r in rows]==[63,63,63,63,2427]
    assert [r["worst_slot"] for r in rows]==[63,63,2427,2427,2427]
    assert [r["steps"] for r in rows]==[8,4,32,16,16]
    assert len({r["id"] for r in rows[:4]})==1 and rows[0]["id"]!=rows[4]["id"]
    assert all(r["fine"]==rows[0]["fine"] for r in rows[1:4])
    assert all(not r["new_field_calls"] and r["n"]==4096 for r in rows)
    for r,name in zip(rows[2:4],["中点法","RK4"],strict=True):
        line=f'| {name} | {r["distance"]:.6f} | {r["max_distance"]:.6f} | {r["worst_slot"]} |'
        assert line in DOC.read_text("utf8")
    assert rows[4]["distance"]==rows[3]["max_distance"]==rows[4]["max_distance"]
    return rows


def verify():
    examples=exercises(PACK)
    # Run the previous all-slot script and check the public coordinate slices as well.
    full=reader.offline(PACK)
    assert full["recomputed_groups"]==120 and full["slots"]==307200 and full["new_integrations"]==0
    assert full["examples"][:2]==examples[:2]
    sys.path.insert(0,str(ROOT/reader.LAB))
    points=import_module("b_read_points")
    assert digest(Path(points.__file__))==read(BUNDLE)["members"][(reader.LAB/"b_read_points.py").as_posix()]
    public,rows={},{}
    for route in reader.ROUTES:
        stem=route.replace("/","--")
        ref=points.BASE/("oracle-reference--"+stem)
        for split,n in points.COUNTS.items():
            path=PUBLIC/(stem+"--"+split+".json")
            public[path.name]=digest(path)
            doc=read(path)
            baseline=points.points(ref,split+"-fine.npy",n)
            assert (doc["route"],doc["split"],doc["count"])==(route,split,n)
            assert doc["baseline"]==[list(p) for p in baseline[:256]]
            assert len(doc["rows"])==10
            for row in doc["rows"]:
                method,calls=row["method"],row["nfe"]
                assert calls in (1,4,16,64) and (calls>1 or method=="euler")
                assert row["steps"]*dict(euler=1,midpoint=2,rk4_3_8=4)[method]==calls
                job=points.BASE/(f"oracle-sample-eval--{stem}--{method}-nfe{calls}")
                actual=points.points(job,split+"-points.npy",n)
                assert row["dots"]==[list(p) for p in actual[:256]]
                errors=[math.dist(a,b) for a,b in zip(actual,baseline,strict=True)]
                worst=errors.index(max(errors))
                assert row["worst"]==worst and row["maximum"]==errors[worst]
                assert row["actual"]==list(actual[worst]) and row["fine"]==list(baseline[worst])
                assert math.isclose(math.fsum(errors)/n,row["mean"],rel_tol=0,abs_tol=1e-12)
                key=f"{route}|{split}|{calls}|{method}"
                assert key not in rows
                rows[key]=dict(worst=worst,distances=[errors[i] for i in SLOTS])
    assert set(public)=={p.name for p in PUBLIC.glob("*.json")} and len(rows)==120
    return dict(python=sys.version.split()[0],runner=digest(Path(__file__)),document=digest(DOC),
                previous_checker=digest(Path(reader.__file__)),archive=digest(PACK),public=public,examples=examples,
                slots=SLOTS,rows=rows,groups=len(rows),outside=sum(r["worst"]>=256 for r in rows.values()),
                full=full,scope="核 12 份预览的前 256 个同编号坐标、标记、步数与全量结果。调用原独立复算程序，在临时副本做坏输入检查。正文五条命令只读下载包，未求速度、积分或训练。")


if __name__=="__main__":
    assert __debug__
    result=verify()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["groups"],result["outside"],result["full"]["slots"])
    for row in result["examples"]:
        print(row["job"],row["slot"],row["distance"],row["worst_slot"])
