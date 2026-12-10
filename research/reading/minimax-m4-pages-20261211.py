"""Recalculate the published load points and test fixed-size KV reads in a regular temporary file."""
from collections import OrderedDict
from fractions import Fraction
from hashlib import sha256
import json
from math import exp
from pathlib import Path
from random import Random
from tempfile import TemporaryFile

# Figure 13. Printed throughput is in thousands of output tokens/s, P50 TPOT in ms.
SSD = [(768,38.5,14.2),(1152,47.6,17.1),(1536,51.6,21.2),(1920,53.8,23.1)]
JANUS = [(768,22.6,27.8),(1152,27.0,35.5),(1536,31.8,41.1),(1920,35.7,45.9)]
BLOCK=16*256
# Each tuple selects the true pages of one synthetic step, in attention order.
# Page IDs here index an immutable file for a single layer and request.
TRACE=[(0,1),(1,2),(0,1),(3,1),(0,2),(2,3),(0,3)]


def best(points,threshold):
    feasible=[row for row in points if row[2]<=threshold]
    return max(feasible,key=lambda row:row[1]) if feasible else None


def reduce_values(blocks,query):
    # Deterministic eight-bit classroom inputs; no FP8 kernel or model weights.
    keys=[page[i:i+256] for page in blocks for i in range(0,len(page),256)]
    scores=[sum((key[i]-128)*q for i,q in enumerate(query))/2048 for key in keys]
    maximum=max(scores)
    weights=[exp(s-maximum) for s in scores]
    denominator=sum(weights)
    return tuple(sum(w*(key[i]-128) for w,key in zip(weights,keys))/denominator for i in range(64,256))


def replay(backing, pages, capacity, golden):
    resident=OrderedDict()
    reads=0; steps=[]
    for step,wanted in enumerate(TRACE):
        # Reserve existing hits before fetching so that a miss cannot evict a page needed by this step.
        needed=set(wanted)
        missed=[page for page in wanted if page not in resident]
        for page in missed:
            if len(resident)==capacity:
                victim=next(k for k in resident if k not in needed)
                del resident[victim]
            backing.seek(page*BLOCK)
            data=backing.read(BLOCK)
            assert len(data)==BLOCK and data==pages[page]
            resident[page]=data
            reads+=1
        for page in wanted:resident.move_to_end(page)
        values=reduce_values([resident[k] for k in wanted],queries(step))
        assert values==golden[step]
        steps.append(dict(wanted=wanted,misses=missed,resident=list(resident)))
    return dict(capacity=capacity,reads=reads,read_bytes=reads*BLOCK,steps=steps)


def queries(step):
    return [((i+step)%5)-2 for i in range(256)]


def run():
    rng=Random(20261211)
    pages=[rng.randbytes(BLOCK) for _ in range(4)]
    golden=[reduce_values([pages[k] for k in wanted],queries(i)) for i,wanted in enumerate(TRACE)]
    with TemporaryFile() as backing:
        for page in pages:backing.write(page)
        backing.flush()
        result=[replay(backing,pages,capacity,golden) for capacity in (2,3,4)]
    assert best(SSD,20)==(1152,47.6,17.1) and best(SSD,25)==(1920,53.8,23.1)
    assert best(JANUS,25) is None
    assert result[-1]["reads"]==4 and len(set(r["reads"] for r in result))==3
    thresholds={str(t):{"SSD":best(SSD,t),"Janus":best(JANUS,t)} for t in (20,25)}
    return dict(authors_figure13=dict(SSD=SSD,Janus=JANUS,HBM_768=(38.8,14.2)),thresholds=thresholds,
                cost_inputs_usd_per_GB=dict(HBM=220,SSD=1.25),
                capacity_unit_cost_reduction_pct=float((1-Fraction(5,4)/220)*100),
                throughput_ratio_768_from_labels=38.5/38.8,
                main_bytes_per_block=BLOCK,index_bytes_per_block=4*72,
                local_file_bytes=len(pages)*BLOCK,query_count=len(TRACE),value_width=len(golden[0]),runs=result,
                reference_digest=sha256(json.dumps(golden,separators=(",",":")).encode()).hexdigest(),
                scope="Read counts and equality of the synthetic outputs only. No hardware timing or MiniMax model execution.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions.")
    data=run()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(data,indent=2)+"\n").encode())
    print([(r["capacity"],r["reads"],r["read_bytes"]) for r in data["runs"]],data["thresholds"])
