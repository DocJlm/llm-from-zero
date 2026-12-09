"""Recompute Lab67 statistics and run the chapter's two read-only examples from the ZIP."""
from ast import literal_eval
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
import re
from statistics import median, quantiles
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT, HERE, read, write, digest

DOC = ROOT/"docs/zh-cn/course/12-training-systems/training-profiling.md"
LAB = "labs/67-training-profiling"
COMMIT = "7e83c77f3e840686424455d7910a3670134ab08d"
PACK = read(HERE/"part12-bundle.json")
ARCHIVE = ROOT/PACK["archive"]
REPLAY = HERE/"part12-archives.json"
SERIES = ROOT/"docs/.vitepress/theme/data/training-rates.json"


def pinned(commit, name):
    return subprocess.check_output(["git","show",commit+":"+name], cwd=ROOT)


def statistics(ns, targets):
    assert len(ns)==10 and all(type(t) is int and t>0 for t in ns)
    quartiles = quantiles(ns, n=4, method="inclusive")
    total = sum(ns)
    rates = [Fraction(targets*10**9,t) for t in ns]
    return dict(samples_ns=ns, median_ns=median(ns), iqr_ns=quartiles[2]-quartiles[0],
                total_ns=total, valid_targets=len(ns)*targets,
                updates_per_second=len(ns)*10**9/total,
                combined_targets_per_second=len(ns)*targets*10**9/total,
                median_step_targets_per_second=float(median(rates)),
                targets_per_second_from_median_duration=targets*10**9/median(ns))


def inspect_events(row, raw):
    diagnostic = row["diagnostic"]
    assert sha256(raw).hexdigest()==diagnostic["trace_export"]["sha256"]
    events = diagnostic["events"]
    parent, = [e for e in events if e["key"]=="update"]
    children = [events[i] for i in parent["cpu_child_indices"]]
    names = ["zero_grad","forward","loss","backward","optimizer"]
    assert [e["key"] for e in children]==names
    assert [e for e in events if e["cpu_parent_index"]==parent["index"]]==children
    trace = json.loads(raw)["traceEvents"]
    spans = {}
    for event in [parent,*children]:
        key = event["key"]
        assert event["thread"]==parent["thread"] and event["node_id"]==parent["node_id"]
        assert event["device_type"]=="CPU" and not event["is_async"]
        assert parent["start_us"]<=event["start_us"]<event["end_us"]<=parent["end_us"]
        total = event["end_us"]-event["start_us"]
        assert abs(total-event["cpu_time_total_us"])<1e-6
        label, = [e for e in trace if e.get("ph")=="X" and e.get("name")==key]
        assert abs(total-label["dur"])<0.002
        spans[key]=dict(index=event["index"],total_us=round(total,3),
                        self_us=round(event["self_cpu_time_total_us"],3))
    assert all(a["end_us"]<=b["start_us"] for a,b in zip(children,children[1:]))
    gaps = [children[0]["start_us"]-parent["start_us"]]
    gaps.extend(b["start_us"]-a["end_us"] for a,b in zip(children,children[1:]))
    gaps.append(parent["end_us"]-children[-1]["end_us"])
    assert abs(sum(gaps)-parent["self_cpu_time_total_us"])<1e-6
    groups = []
    def shape(e):
        return tuple(tuple(s) for s in e["input_shapes"])
    bmm = [e for e in events if e["key"]=="aten::bmm"]
    aggregates = [e for e in diagnostic["aggregates"] if e["key"]=="aten::bmm"]
    assert len(bmm)==12 and len({shape(e) for e in bmm})==len(aggregates)
    for group in aggregates:
        matches = [e for e in bmm if shape(e)==shape(group)]
        assert len(matches)==group["count"]>0
        total = sum(e["end_us"]-e["start_us"] for e in matches)
        assert abs(total-group["cpu_time_total_us"])<1e-6
        phases=Counter()
        for item in matches:
            while item["key"] not in names:
                caller = item["cpu_parent_index"]
                assert 0<=caller<item["index"]
                item=events[caller]
            phases[item["key"]]+=1
        groups.append(dict(inputs=group["input_shapes"],count=len(matches),phases=phases,
                           total_us=round(total,3),avg_us=round(total/len(matches),3)))
    return dict(events=len(events),trace_sha256=sha256(raw).hexdigest(),spans=spans,
                update_gaps_us=[round(g,3) for g in gaps],bmm=groups)


def run_examples(archive, text):
    blocks = re.findall(r"^~~~python\n(.*?)^~~~",text,re.S|re.M)
    assert len(blocks)==3 and "save_independent_S5" in blocks[0]
    outputs=[]
    with TemporaryDirectory(prefix="计时 复核 ") as tmp, ZipFile(archive) as z:
        assert z.testzip() is None
        assert z.namelist()==["training-systems/"+k for k in sorted(PACK["members"])]
        z.extractall(tmp)
        root=Path(tmp)/"training-systems"
        for path,h in PACK["members"].items():
            assert digest(root/path)==h
        for name,src in zip(["read_report.py","check_rates.py"],blocks[1:],strict=True):
            target=root/name
            with target.open("xb") as out:
                out.write(src.encode())
            result=subprocess.run([sys.executable,"-B","-S","-X","utf8",name],cwd=root,
                                  check=True,capture_output=True,timeout=30)
            assert not result.stderr
            outputs.append(dict(name=name,sha256=digest(target),stdout=result.stdout.decode().splitlines()))
        assert sum("raw ms:" in s for s in outputs[0]["stdout"])==2
    return outputs


def audit(archive):
    assert digest(archive)==PACK["sha256"]
    source=DOC.read_text("utf8")
    with ZipFile(archive) as z:
        def raw(name):
            return z.read("training-systems/"+LAB+"/results/"+name)
        report = raw("reference-v1/report.json")
        original = json.loads(report)
        raw_recovery = raw("trace-recovery-v1/report.json")
        recovery = json.loads(raw_recovery)
        probe = json.loads(raw("export-probe-v1/report.json"))
        traces = {k:raw("trace-recovery-v1/"+k+"/trace.json") for k in ("T4","T8")}
    for path,content in [(LAB+"/results/reference-v1/report.json",report),
                         (REPLAY.relative_to(ROOT).as_posix(),REPLAY.read_bytes())]:
        assert f"/blob/{COMMIT}/{path}" in source
        assert pinned(COMMIT,path)==content==(ROOT/path).read_bytes()
    for item in original["sources"]:
        old=pinned(recovery["historical_source_commit"],item["path"])
        assert sha256(old).hexdigest()==item["sha256"]
        if not item["path"].endswith("/run_lab.py"):
            assert old==(ROOT/item["path"]).read_bytes()
    runner=LAB+"/run_lab.py"
    def clock_section(src):
        return src.split(b'begin = time.perf_counter_ns()',1)[1].split(b'end = time.perf_counter_ns()',1)[0]
    assert clock_section(pinned(recovery["historical_source_commit"],runner))==clock_section((ROOT/runner).read_bytes())
    review=read(REPLAY)
    replay=review["checks"]["67"]
    assert review["archive_sha256"]==PACK["sha256"] and review["commands"]["67"][0]["exit"]==0
    assert replay["reference_report_sha256"]==sha256(report).hexdigest()==recovery["historical_report_sha256"]
    assert replay["fresh_completed_updates"]==30 and replay["target_presentations"]==360 and replay["checks"]==8
    assert original["status"]=="failed" and not original["complete"] and len(original["checks"])==2
    assert original["actual_counts"]["update"]["completed"]==30
    assert original["actual_counts"]["forward_completed_target_presentations"]==360
    assert probe["model_calls"]==probe["optimizer_steps"]==0
    assert recovery["status"]=="complete" and len(recovery["checks"])==6
    assert recovery["ordinary_timing_updates"]==0 and recovery["actual_counts"]["update"]["completed"]==4
    assert recovery["actual_counts"]["target_presentations"]==48
    series = read(SERIES)
    pasted, = re.findall(r"^again = (\{.*?^\})$",source,re.M|re.S)
    assert literal_eval(pasted) == series["replay"]
    sessions,diagnostics,expected = {},{},[]
    for session,run,title in [("reference",original,"首次计时"),("replay",replay,"读者包复跑")]:
        expected.append(title)
        rates={}
        for key,length in [("T4",4),("T8",8)]:
            initial=original["shapes"][key]
            targets=initial["targets_per_update"]
            assert initial["input_shape"]==[2,length] and targets==2*length
            assert initial["targets"]==[s[1:] for s in original["config"]["sequences"][key]]
            assert initial["inputs"]==[s[:-1] for s in original["config"]["sequences"][key]]
            assert initial["counts"]["timed"]["update"]["completed"]==10
            assert initial["timed_final_step"]==13 and initial["diagnostic_final_step"]==5
            row=run["shapes"][key]
            assert row["state_checks"]["S5_branches_equal"]==[]
            assert row["samples_ns"]==series[session][key]
            stat=statistics(row["samples_ns"],targets)
            rates[key]=stat
            if session=="reference":
                for field,v in stat.items():
                    if field in initial["summary"]:
                        assert isclose(v,initial["summary"][field],rel_tol=1e-12)
                recovered=recovery["shapes"][key]
                assert "samples_ns" not in recovered and recovered["state_checks"]["S5_equal_original_timed_S5"]==[]
                diagnostics[key]=inspect_events(recovered,traces[key])
            expected.append(f'{key} {stat["updates_per_second"]:.2f} 次更新/秒 {stat["combined_targets_per_second"]:.2f} 个有效目标/秒')
        ratio=Fraction(rates["T4"]["total_ns"],rates["T8"]["total_ns"])
        sessions[session]=dict(rows=rates,updates_ratio=float(ratio),targets_ratio=float(2*ratio))
    examples=run_examples(archive,source)
    assert examples[1]["stdout"]==expected
    assert sessions["reference"]["updates_ratio"]>1>sessions["replay"]["updates_ratio"]>.5
    return dict(python=sys.version.split()[0],source_commit=COMMIT,archive=digest(archive),data=digest(SERIES),
                runner=digest(Path(__file__)),doc_sha256=digest(DOC),examples=examples,sessions=sessions,
                original_report_sha256=sha256(report).hexdigest(),replay_record_sha256=digest(REPLAY),
                recovery_report_sha256=sha256(raw_recovery).hexdigest(),diagnostics=diagnostics,
                scope="把读者 ZIP 和既有复跑摘要分别核对固定提交。运行正文两个标准库片段，从事件、时间线和原始纳秒独立复算。复跑取归档的 20 个数，未取得当时完整临时报告。未加载检查点、导入模型或新增训练。")


if __name__=="__main__":
    assert __debug__
    data=audit(ARCHIVE)
    write(Path(__file__).with_suffix(".json"),data)
    print(data["examples"][1]["stdout"],data["diagnostics"]["T4"]["update_gaps_us"])
