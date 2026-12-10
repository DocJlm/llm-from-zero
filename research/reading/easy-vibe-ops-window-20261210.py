"""Reconcile printed fields under a bounded, one-outstanding-request model only."""
from hashlib import sha256
import json
from pathlib import Path
from easy_vibe_ops_review import SPECS, ledger, source

TOPIC = "monitoring-logging"


def rows():
    notes = [json.loads(s) for s in ledger(TOPIC).read_text('utf8').splitlines()]
    records = {}
    for lang,note in zip(SPECS[TOPIC][2],notes,strict=True):
        item,body,_,info = source(TOPIC,lang)
        section = {i:" ".join(s.split()) for i,s in body.items()
                   if info["headings"][8]<i<info["headings"][9]}
        if lang=="ko-kr":
            assert not any("632450" in s or "-c100" in s for s in section.values())
            continue
        keys = {}
        for name,marker in [("args","-t10 -c100 -d30s"),("head","Avg Stdev Max"),("latency","Latency 45.32ms"),
                            ("total","632450 requests in 30.00s"),("qps","Requests/sec: 21081.67")]:
            n, = [i for i,s in section.items() if marker in s]
            assert n in note["reviewed_nonempty"]
            keys[name] = n
        records[lang] = dict(sha256=item["sha256"],lines=keys)
    assert len(records)==8
    return records


def bounds():
    count = 632450
    connections = 100
    duration_us = 30_000_000
    raw_mean_if_assumed_us = 45_320
    assert round(count*1_000_000/duration_us,2)==21081.67
    total = count*raw_mean_if_assumed_us
    budget = connections*duration_us
    assert total>budget
    # Even rounding to the nearest 0.01 s / 0.01 ms would not bridge this gap.
    assert count*(raw_mean_if_assumed_us-5) > connections*(duration_us+5000)
    return dict(count=count,seconds=duration_us/1e6,connections=connections,
                requests_per_second=count*1e6/duration_us,
                assumed_raw_mean_ms=raw_mean_if_assumed_us/1000,
                max_raw_mean_ms=budget/count/1000,
                implied_average_inflight=total/duration_us,
                available_request_seconds=budget/1e6,implied_request_seconds=total/1e6)


def corrected_example():
    # A tiny independent histogram example using the rule in wg/wrk src/stats.c.
    # 1, 1, 1, 9 ms in one serial 12 ms window. Expected interval is 3 ms.
    raw=[1,1,1,9]
    step=sum(raw)//len(raw)
    extra=[t for value in raw for t in range(value-step,step,-step)]
    assert extra==[6] and sum(raw)==12
    return dict(raw_ms=raw,step_ms=step,extra_ms=extra,raw_mean=sum(raw)/len(raw),
                augmented_mean=sum(raw+extra)/len(raw+extra))


if __name__=="__main__":
    assert __debug__
    result=dict(runner=sha256(Path(__file__).read_bytes()).hexdigest(),sources=rows(),
                conditional=bounds(),toy_histogram=corrected_example(),
                scope="静态字段与条件算术。只有同窗内完整记录的请求、每连接最多一项在途且均值未修正时才能直接套用。直方图例为手构数字，未运行压测工具、连接样例地址或还原原样例。")
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(result['conditional'],result['toy_histogram'])
