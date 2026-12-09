"""Check the affine output head on all validation candidates. No selection or held-out inference."""
import argparse
import io
from pathlib import Path
import sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE=HERE/"part16-lab112"
sys.path.insert(0,str(ROOT/"labs/112-video-generation"))
import b_cpu_train as train
import b_cpu_matrix as runs
from b_cpu_train import torch, np, sha, save, read, flow


def tiles(tensor):
    a=tensor.detach().cpu().numpy().astype(np.float64)
    assert a.shape==(1,8,3,64,64)
    return a.reshape(8,3,16,4,16,4).transpose(0,2,4,1,3,5).reshape(2048,48)


def probe(name,step,model,checkpoint,row,data):
    folder,report=runs.verify(BASE,name,step,"validation","joint")
    assert report["checkpoint"]==checkpoint
    state=model.state_dict()
    w=state["output.weight"][:,:,0,0].double().numpy()
    b=state["output.bias"].double().numpy()
    assert w.shape==(48,32)
    u,s,_=np.linalg.svd(w,full_matrices=True)
    cutoff=s[0]*48*np.finfo(np.float64).eps
    rank=int((s>cutoff).sum())
    q=u[:,rank:]
    proj=q@q.T
    assert float(abs(proj@w).max())<1e-12 and float(abs(proj@proj-proj).max())<1e-12
    first,target,motion=flow.batch([row],data,"cpu")
    present=torch.ones((1,2))
    noise=torch.randn((1,8,3,64,64),generator=torch.Generator().manual_seed(101))
    reference=tiles(noise)
    truth=tiles(target)
    velocity_checks=[]
    def field(*args):
        v=model(*args)
        velocity_checks.append(float(np.max(np.abs((tiles(v)-b)@proj))))
        return v
    predicted=flow.euler(field,noise,first,motion,present,32)
    y=tiles(predicted)
    expected=(reference+b)@proj
    final_diff=float(abs(y@proj-expected).max())
    target_offset=float(np.mean(((b-truth)@proj)**2))
    projected_mse=float(np.mean(((y-truth)@proj)**2))
    mse=float(np.mean((y-truth)**2))
    rgb=torch.cat([first[:,None],predicted],dim=1)[0].permute(0,2,3,1).add(1).mul(127.5).round().clamp(0,255).byte().numpy()
    with ZipFile(folder/"clips.zip") as z:
        archived=np.load(io.BytesIO(z.read(row["id"]+"__seed101.npy")),allow_pickle=False)
    orig=flow.pixel_clip(row,data)
    result=dict(step=step,checkpoint=checkpoint,rank=rank,threshold=float(cutoff),smallest_singular_value=float(s[-1]),
                null_dimension=48-rank,orthogonality=float(abs(proj@w).max()),speed_max_abs=velocity_checks,
                final_max_abs=final_diff,expected_noise_term=(48-rank)/48,target_offset=target_offset,
                expected_mse_lower_bound=(48-rank)/48+target_offset,observed_projected_mse=projected_mse,
                observed_full_mse=mse,rgb_mse=float(((rgb[1:].astype(float)-orig[1:])**2).mean()),
                same_archived_pixels=bool(np.array_equal(rgb,archived)))
    result["passed"]=bool(len(velocity_checks)==32 and max(velocity_checks)<1e-5 and final_diff<1e-5 and
                          result["same_archived_pixels"] and projected_mse<=mse+1e-12)
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--architecture",required=True,choices=train.ARCHS)
    args=parser.parse_args()
    cfg,data,rows,identity=train.bind(BASE/"pilot-v1")
    row=next(r for r in rows if r["split"]=="validation")
    out=BASE/"head-v1"
    out.mkdir(parents=True,exist_ok=True)
    for seed in train.SEEDS:
        name=f"{args.architecture}-{seed}"
        runs.check_training(BASE,name,identity)
        records=[]
        for step in runs.CHECKPOINTS:
            model,h=runs.model_for(BASE,name,step,cfg,identity)
            records.append(probe(name,step,model,h,row,data))
        save(out/(name+".json"),dict(run=name,source=sha(__file__),protocol=sha(HERE/"part16-lab112-head-protocol.md"),
            validation_id=row["id"],sample_seed=101,points_per_clip=2048,records=records))
        assert all(r["passed"] for r in records)
        print(name,max(r["final_max_abs"] for r in records),flush=True)


if __name__=="__main__":
    main()
