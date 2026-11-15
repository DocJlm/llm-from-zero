"""Compare registered C02 slot zero with Diffusers' native public pipeline for each sampler."""
import argparse
import hashlib
from pathlib import Path
import sys

import numpy as np
import torch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"labs/108-image-diffusion"))
from c_sample import load_unet,make_pipe,read,save_json,setup


def check(assets,record,route):
    setup()
    folder=record/("C02-"+route)
    spec=read(folder/"plan.json")
    unet,_=load_unet(assets/"model")
    n=len(spec["times"])
    pipe,times=make_pipe(unet,read(assets/"model/scheduler_config.json"),route,n)
    inputs=[]
    def hook(module,args):
        inputs.append([int(args[1]),hashlib.sha256(args[0].numpy().tobytes()).hexdigest()])
    handle=unet.register_forward_pre_hook(hook)
    generator=torch.Generator().manual_seed(119000000)
    kwargs=dict(batch_size=1,num_inference_steps=n,output_type="np",generator=generator)
    if route!="ddpm1000":kwargs.update(eta=0.,use_clipped_model_output=False)
    try:
        with torch.inference_mode():image=pipe(**kwargs).images
    finally:
        handle.remove()
    first=folder/"slot-00"
    trace=read(first/"trace.json")
    report=read(first/"report.json")
    expected=[report["initial_sha256"]]+[row["state_sha256"] for row in trace[:-1]]
    assert inputs==[[t,h] for t,h in zip(times,expected,strict=True)]
    with np.load(first/"states.npz") as f:
        displayed=np.clip(f["final"]/2+.5,0,1).transpose(0,2,3,1)
        assert np.array_equal(image,displayed)
        assert np.array_equal(f["final_rng"],generator.get_state().numpy())
    return dict(route=route,slot=0,seed=generator.initial_seed(),matching_input_states=n,
                final_display_sha256=hashlib.sha256(image.tobytes()).hexdigest(),matching_final_rng=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--assets",required=True,type=Path)
    p.add_argument("--record",required=True,type=Path)
    p.add_argument("--route",required=True,choices=("ddpm1000","ddim100","ddim50"))
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    result=check(a.assets,a.record,a.route)
    save_json(a.out,result)
    print(result)
