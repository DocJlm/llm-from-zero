"""Post-training control: copy the noisy input as the epsilon prediction for the 72 KL development images."""
import argparse
from pathlib import Path

import numpy as np
import torch

from b_first_train import MATERIAL, digest, read, save_json, setup, tensor_sha
from b_models import FirstStage


@torch.inference_mode()
def measure(folder, first_stage):
    report = read(folder / "report.json")
    assert report["job"] == "DE-KL-101"
    weight = first_stage / "train/AT-KL-101/step-3000.pt"
    inputs = report["binding"]["inputs"]
    assert digest(weight) == inputs["weights_sha256"]
    setup(101)
    encoder = FirstStage("KL").eval()
    encoder.load_state_dict(torch.load(weight,map_location="cpu",weights_only=True)["raw"])
    data = torch.from_numpy(np.load(MATERIAL/"dev.npy")).permute(0,3,1,2).contiguous().float() / 127.5 - 1
    moments = torch.cat([encoder.encoder(batch) for batch in data.split(32)])
    mu, logvar = moments.chunk(2,dim=1)
    sigma = (logvar.clamp(-12,4) * .5).exp()
    abar = torch.cumprod(1 - torch.linspace(.0001,.1,256,dtype=torch.float64),dim=0)
    cells = {}
    for t, original in report["results"]["dev"]["by_time"].items():
        path = folder / f"dev-t{int(t):03d}.npz"
        assert digest(path) == original["array_sha256"]
        with np.load(path) as arrays:
            eps = torch.from_numpy(arrays["noise"])
            xi = torch.from_numpy(arrays["posterior"])
        clean = (mu + sigma * xi) * inputs["runtime_scale"]
        a = abar[int(t) - 1].float()
        xt = a.sqrt() * clean + (1 - a).sqrt() * eps
        assert tensor_sha(xt) == original["noisy_sha256"]
        errors = (xt.double() - eps.double()).square()
        cells[t] = dict(coordinates=errors.numel(), copy_input=errors.mean().item(), zero=original["scores"]["zero"]["mse"],
                        ema_given=original["scores"]["ema_given"]["mse"], noisy_sha256=tensor_sha(xt))
    return dict(route="KL", training_seed=101, split="dev", rows=len(data), optimizer_updates=0,
                evaluation_receipt=digest(folder/"report.json"), source_sha256=digest(Path(__file__)), times=cells)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("evaluation","first-stage","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    a=parser.parse_args()
    result=measure(a.evaluation,a.first_stage)
    save_json(a.out,result)
    for k in ("1","64","256"):
        print(k,result["times"][k])
