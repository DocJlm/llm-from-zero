"""Join scored groups and checkpoints using CPU receipts. Include undetectable targets."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean,stdev

HERE=Path(__file__).resolve().parent
BASE=HERE/"part16-lab112"


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def collect():
    lock=BASE/"selection-v1/selection.json"
    assert read(lock.with_name("COMMITTED.json"))["selection"]==sha(lock)
    choices=read(lock)["choices"]
    assert len(choices)==6
    training=read(HERE/"part16-lab112-training.json")
    output={}
    counter=Counter()
    head=[]
    raw_size=0
    for name,candidate in choices.items():
        audit={}
        assert candidate["step"]==200
        tr=read(BASE/"training-v1"/name/"report.json")
        assert candidate["training"]["report"]==training["training"][name]["report"]==sha(BASE/"training-v1"/name/"report.json")
        assert tr["updates"]==2000
        diag=read(BASE/"head-v1"/(name+".json"))
        assert diag["source"]==sha(HERE/"part16-lab112-head.py") and diag["protocol"]==sha(HERE/"part16-lab112-head-protocol.md")
        assert diag["validation_id"]=="x30_y08_teal_left_s1" and diag["sample_seed"]==101
        for a,t in zip(candidate["candidates"],diag["records"],strict=True):
            assert a["checkpoint"]==t["checkpoint"] and a["step"]==t["step"] and t["passed"]
            assert t["rank"]==32 and t["null_dimension"]==16 and t["same_archived_pixels"]
            assert t["final_max_abs"]<1e-5 and max(t["speed_max_abs"])<1e-5
            head.append(t)
        for stage in ("validation","held"):
            path=BASE/"audit-v1"/stage/(name+".json")
            r=read(path)
            assert r["source"]==sha(HERE/"part16-lab112-evaluation.py") and r["run"]==name and r["stage"]==stage
            assert len(r["results"])==(10 if stage=="validation" else 8)
            audit[stage]=sha(path)
            for key,entry in r["results"].items():
                root=BASE/(stage+"-v1")/name/(f"step-{int(key):06}" if stage=="validation" else key)
                result=read(root/"report.json")
                assert entry["report"]==sha(root/"report.json") and result["archive"]==entry["archive"]
                raw_size+=(root/"clips.zip").stat().st_size
                if stage=="held":
                    assert result["selection"]==sha(lock) and result["checkpoint"]==candidate["checkpoint"]
                s=entry["summary"]
                assert s["requested"]==s["evaluated"] and not s["failed"]
                assert s["successful"]==s["valid_future_frames"]==0 and s["conditional_horizontal_mae"] is None
                assert len(entry["groups"])==10 and len(entry["families"])==2 and len(entry["sample_seeds"])==4
                counter["validation" if stage=="validation" else key]+=s["requested"]
                counter["actual_calls"]+=result["actual_calls"]
                if stage=="held" and key.endswith("--joint"):
                    assert all(v["requested"]==4 for v in entry["conditions"].values())
        output[name]=dict(steps=tr["updates"],cpu_seconds_wall=tr["training_seconds"],process_peak_bytes=tr["resources_after"]["process_peak_bytes"],
                          validation_choice=candidate["step"],audit=audit)
    summaries={}
    for arch in ("independent","coupled"):
        rows=[read(BASE/"audit-v1/held"/f"{arch}-{seed}.json")["results"] for seed in (11,29,47)]
        groups={}
        for key in rows[0]:
            s=[r[key]["summary"] for r in rows]
            summary={n:sum(a[n] for a in s) for n in ("requested","successful","valid_future_frames","requested_future_frames","failed")}
            for metric in ("mean_future_mse","mean_foreground_mse","mean_unclipped_outside_fraction"):
                inputs=[a[metric] for a in s]
                summary[metric]=dict(values=inputs,mean=mean(inputs),between_seeds_sd=stdev(inputs))
            summary["conditional_horizontal_mae"]=None
            groups[key]=summary
        summaries[arch]=groups
    assert len(head)==60 and counter["actual_calls"]==491520
    assert counter["validation"]==9600 and counter["test--joint"]==960 and counter["test_speed_ood--joint"]==480
    assert sum(v for k,v in counter.items() if k!="actual_calls")==15360
    return dict(scope="Original synthetic squares, single-threaded CPU jobs running concurrently. No real-video inference.",
                selection=sha(lock),runs=output,counts=counter,stored_npys=15360,zip_bytes=raw_size,
                updates=12000,training_presentations=96000,training_future_frames=768000,
                evaluated_future_frames=15360*8,learning_seeds=[11,29,47],aggregate=summaries,
                all_checked_first_frames_match=True,detected=0,successes=0,location_error=None,
                posthoc_projection=dict(checkpoints=len(head),rank=32,orthogonal_dimension=16,
                    replay_samples=len(head),replayed_speed_calls=32*len(head),max_end_error=max(r["final_max_abs"] for r in head),
                    max_speed_error=max(max(r["speed_max_abs"]) for r in head),
                    ranges={k:[min(r[k] for r in head),max(r[k] for r in head)] for k in
                            ("expected_mse_lower_bound","observed_full_mse","observed_projected_mse","rgb_mse")}))


if __name__=="__main__":
    assert __debug__
    result=collect()
    (HERE/"part16-lab112-summary.json").write_bytes((json.dumps(result,indent=2,allow_nan=False)+"\n").encode())
    print(result["counts"],result["zip_bytes"],result["posthoc_projection"])
    for k,r in result["aggregate"].items():
        for split in ("test--joint","test_speed_ood--joint"):
            print(k,split,*(r[split][m]["mean"] for m in ("mean_future_mse","mean_foreground_mse","mean_unclipped_outside_fraction")))
