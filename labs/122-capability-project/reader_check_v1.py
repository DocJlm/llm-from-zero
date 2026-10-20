"""Check a reader extraction by replaying the first eight old-training rows on two saved CPU states."""
from pathlib import Path
import argparse
import hashlib
import json
import torch
from task_v1 import require
from cpu_train_v1 import load_state, new_model, rows, verify_prepared, write_json
from cpu_generate_v1 import generate_batch

HERE=Path(__file__).resolve().parent


def run(output):
    output=Path(output)
    require(not output.exists(),"reader check output already exists")
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    prepared=verify_prepared(HERE/"results/data-stage-v1/prepared")
    examples=rows(prepared,"cpu-old-train")[:8]
    output.mkdir(parents=True)
    states,results={},{}
    calls=steps=0
    for name in ["base","lora-17081"]:
        folder=HERE/"results/cpu-stage-v1"/name
        report=json.loads((folder/"run.json").read_bytes())
        entry=report["checkpoints"][-1]
        checkpoint=folder/entry["path"]
        states[name]=load_state(checkpoint,entry["sha256"],report["identity"])
        model,_,_=new_model(report["identity"],None if name=="base" else states["base"])
        model.load_state_dict(states[name]["model"],strict=True)
        actual,ncalls=generate_batch(model,examples)
        original=[json.loads(line) for line in
            (HERE/"results/generation-stage-v1/scored"/name/"cpu-old-train.jsonl").read_bytes().splitlines()][:8]
        max_error=0.
        for a,b in zip(actual,original):
            require({k:v for k,v in a.items() if k!="trace"}=={k:v for k,v in b.items() if k!="trace"},
                    "reader output changed")
            require(len(a["trace"])==len(b["trace"]),"trace length")
            for x,y in zip(a["trace"],b["trace"]):
                require(all(x[k]==y[k] for k in ["step","input_length","sampled_id"]),"trace identity")
                max_error=max(max_error,abs(x["unrestricted_log_probability"]-y["unrestricted_log_probability"]))
        require(max_error<=1e-6,"reader probabilities differ")
        write_json(output/(name+".json"),actual)
        results[name]={"checkpoint_sha256":entry["sha256"],"rows":len(actual),"forward_batches":ncalls,
                       "generated_steps":sum(x["generated_steps"] for x in actual),"max_logp_error":max_error}
        calls+=ncalls;steps+=results[name]["generated_steps"]
    result={"passed":True,"scope":"two fixed CPU states, first eight old-training rows each; extraction check only",
            "results":results,"generated_attempts":16,"greedy_forward_batches":calls,"generated_steps":steps,
            "optimizer_updates":0,"public_model_execution":False,
            "source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    write_json(output/"report.json",result)
    print(json.dumps(result))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",required=True)
    run(parser.parse_args().output)
