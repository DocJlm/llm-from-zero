"""Check the cost arithmetic on every contiguous partition of four operations.
The access counts are for explicit Python arrays, never measured device traffic.
"""
from contextlib import redirect_stdout
from hashlib import sha1, sha256
from io import StringIO
from itertools import product
from pathlib import Path
from runpy import run_path
from xml.etree import ElementTree
import json

ROOT = Path(__file__).resolve().parents[2]
UP = ROOT/".references/datawhalechina/llm-algo-leetcode"
ASSETS = ROOT/".references/algo-compiler-figures-20261211"
LAB = ROOT/"labs/69-kernel-tiles/mechanisms.py"


def frozen():
    manifest=json.loads((ROOT/"research/manifests/datawhalechina--llm-algo-leetcode.json").read_bytes())
    blobs = {item["path"]:item["blob_sha"] for item in manifest["files"]}
    sources = {}
    def read(path):
        data = (UP/path).read_bytes()
        assert sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest() == blobs[path]
        sources[path] = dict(blob=blobs[path],sha256=sha256(data).hexdigest())
        return data
    page = read("topic_discussion/compiler_graph_optimization/07_visual_assets.md").decode()
    assert page.count("尚未生成")==6
    figures=json.loads((ASSETS/"rendered.json").read_bytes())
    assert len(figures)==6
    for row in figures:
        assert row["name"] in page and row["blob"]==blobs[row["path"]]
        raw=(ASSETS/(row["name"]+".svg")).read_bytes()
        assert sha256(raw).hexdigest()==row["sha256"]
        assert sha256((ASSETS/(row["name"]+".png")).read_bytes()).hexdigest()==row["render_sha256"]
        strings=["".join(n.itertext()) for n in ElementTree.fromstring(raw).iter() if n.tag.endswith("text")]
        row.update(texts=len(strings), text_sha256=sha256("\n".join(strings).encode()).hexdigest())
    ns, outputs = {}, {}
    for prefix in ["09_AI_Compilers_and_Graph_Optimization", "19_Operator_Fusion_Introduction"]:
        path = "01_Hardware_Math_and_Systems/"+prefix+".ipynb"
        cells = json.loads(read(path))["cells"]
        code_indexes = [i for i,c in enumerate(cells,1) if c["cell_type"]=="code"]
        assert len(cells)==13 and code_indexes==[6,9,12]
        sources[path].update(cells=len(cells), executed_one_based=code_indexes)
        for index in code_indexes:
            output=StringIO()
            key=prefix[:2]+"-"+str(index)
            with redirect_stdout(output):
                exec(compile("".join(cells[index-1]["source"]),path+"#"+str(index),"exec"),ns)
            outputs[key]=sha256(output.getvalue().encode()).hexdigest()
    return ns,dict(sha=manifest["commit"],sources=sources,figures=figures,outputs=outputs,lab69=sha256(LAB.read_bytes()).hexdigest())


def partition(lab, flags):
    # One external input, four elementwise operations, and one final write per valid lane.
    functions=[lambda x:x+2,lambda x:x*3,lambda x:max(0,x),lambda x:x-5]
    source=lab["vector_reference"]()
    boundaries=[i for i,cut in enumerate(flags,1) if cut]+[4]
    initial=source.copy()
    begin=0
    events=[]
    for stop in boundaries:
        record=lab["new_record"]("unary",len(source))
        for i in range(16):
            if i>=len(source):
                continue
            x=lab["read_element"](record,"input",source,i)
            for fn in functions[begin:stop]:
                x=fn(x)
            lab["store_element"](record,i,x)
        assert record["writes_per_output"]==[1]*13
        assert [r["address"] for r in record["reads"]]==list(range(13))
        events.append([len(record["reads"]),len(record["stores"])])
        begin,source=stop,record["output"]
    assert source==[max(0,3*x+6)-5 for x in initial]
    groups=len(boundaries)
    transfers=sum(sum(e) for e in events)
    assert transfers==26*groups
    return dict(stops=boundaries, groups=groups, intermediate_arrays=groups-1,
                external_reads_writes=events, total_elements=transfers, intermediate_elements=transfers-26,
                output=source)


def run():
    ns,report=frozen()
    lab=run_path(str(LAB))
    vector=lab["new_record"]("vector",13)
    lab["vector_candidate"](vector)
    vector["reference"]=lab["vector_reference"]()
    lab["vector_checks"](vector)
    assert len(vector["reads"])==26 and len(vector["stores"])==13
    rows=[partition(lab,flags) for flags in product([False,True],repeat=3)]
    for r in rows:
        g=r["groups"]
        upstream=ns["graph_cost"](4,g)
        assert upstream["cost"]==4 and upstream["intermediates"]==4-g
        assert ns["memory_traffic"](g,13)==r["intermediate_elements"]
        r["exercise_no_reorder"]=upstream
    original=[ns["graph_cost"](4,g,int(g!=4)) for g in (4,2,1)]
    assert [r["cost"] for r in original]==[4,5,5]
    traffic=[ns["memory_traffic"](g,64) for g in (4,2,1)]
    assert traffic==[384,128,0]
    tie, scores=ns["backend_choice"]({k:1 for k in ["performance","flexibility","ecosystem","portability",
                                                      "debuggability","small_batch","static_shape"]})
    assert tie=="CPU" and set(scores.values())=={3}
    decision=[ns["fusion_decision"](True,True,x) for x in (False,True)]
    assert decision==[False,True]
    report.update(vector_loads=26, vector_stores=13, partitions=rows, example=original, intermediate_mb=traffic,
                  total_mb=[t+2*64 for t in traffic], tied_backend=tie,tied_scores=scores,
                  no_reorder_then_reorder=decision, scope="CPU logical accesses and example arithmetic only. No compiler or GPU benchmark.")
    return report


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    result=run()
    print(result["example"],result["total_mb"], sorted(set(r["total_elements"] for r in result["partitions"])))
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
