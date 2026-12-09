"""Regenerate the selected paired motion with archived CPU weights and compare every RGB byte."""
import argparse
import json
from pathlib import Path

import b_flow_experiment_v1 as flow
import b_read_motion as reader
import torch

LAB=Path(__file__).resolve().parent
BASE=LAB.parents[1]/"research/first-edition-review/part16-lab112"


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--train-seed",type=int,choices=[11,29,47],default=11)
    parser.add_argument("--sample-seed",type=int,choices=[101,103,107,109],default=101)
    parser.add_argument("--condition",choices=list(reader.inputs()),default="x24_y40_teal_left_s1")
    args=parser.parse_args()
    if not __debug__:
        raise RuntimeError("Enable checks")
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.backends.fp32_precision="ieee"
    torch.backends.mkldnn.matmul.fp32_precision="ieee"
    torch.backends.mkldnn.conv.fp32_precision="ieee"
    cfg,data,_=flow.setup()
    lock=json.loads((BASE/"selection-v1/selection.json").read_bytes())
    assert flow.digest(BASE/"selection-v1/selection.json")==json.loads((BASE/"selection-v1/COMMITTED.json").read_bytes())["selection"]
    row=reader.inputs()[args.condition]
    for arch in ("independent","coupled"):
        run=f"{arch}-{args.train_seed}"
        winner=lock["choices"][run]
        checkpoint=BASE/"training-v1"/run/f"step-{winner['step']:06}.pt"
        if flow.digest(checkpoint)!=winner["checkpoint"]:
            raise ValueError("Unexpected checkpoint")
        state=flow.read_state(checkpoint,cfg)
        assert (state["architecture"],state["seed"],state["step"])==(arch,args.train_seed,winner["step"])
        if state["torch_version"]!=str(torch.__version__) or state["device"]!="cpu":
            raise ValueError("Use the recorded CPU PyTorch version")
        model=flow.make_model(cfg,arch,args.train_seed)
        model.load_state_dict(state["model"],strict=True)
        pixels,extra=flow.generate(model,row,data,args.sample_seed,cfg["sample_steps"])
        key=f"{run}-{args.sample_seed}-{args.condition}"
        saved=(reader.PUBLIC/(key+".rgb")).read_bytes()
        if pixels.tobytes()!=saved:
            raise ValueError("Replay differs from archived pixels: "+key)
        print(json.dumps(dict(key=key,step=state["step"],identical_rgb=True,sha256=reader.sha(saved),**extra)))


if __name__=="__main__":
    main()
