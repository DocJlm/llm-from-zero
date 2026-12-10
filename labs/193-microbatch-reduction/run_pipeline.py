"""Run the fixed two-stage networks in separate CPU processes and record actual messages and gradients."""
import argparse
from collections import deque
from hashlib import sha256
import json
import multiprocessing
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import traceback

import torch
from torch.nn import functional as F

from inspect_run import HERE, PLAN, verify

FRAME = struct.Struct("<cB6d")
DTYPE = torch.float64


class Link:
    def __init__(self, pipe):
        self.pipe = pipe
        self.sent = self.received = 0

    def send(self, kind, index, tensor):
        assert tensor.shape==(1,2,3)
        self.pipe.send_bytes(FRAME.pack(kind.encode(),index,*tensor.detach().reshape(-1).tolist()))
        self.sent += 48

    def receive(self, kind, index):
        if not self.pipe.poll(90):
            raise TimeoutError(f"No {kind}{index} from peer")
        tag, seq, *values = FRAME.unpack(self.pipe.recv_bytes(FRAME.size))
        if (tag,seq)!=(kind.encode(),index):
            raise ValueError(f"Expected {kind}{index}, got {tag!r}{seq}")
        self.received += 48
        return torch.tensor(values,dtype=DTYPE).reshape(1,2,3)


def run_stage(rank,pipe,plan,mask,schedule,objective):
    parameter = torch.tensor(plan[("first_weight","second_weight")[rank]],dtype=DTYPE,requires_grad=True)
    sizes = [sum(m) for m in mask]
    total = sum(sizes)
    active = sum(n>0 for n in sizes)
    stored = deque()
    link = Link(pipe)
    next_id = peak = 0
    notes, losses = [], []
    for action in plan["schedule"][schedule][rank]:
        if action=="F":
            index = next_id
            next_id += 1
            if rank==0:
                x = torch.tensor([plan["inputs"][index]],dtype=DTYPE)
                output = torch.tanh(x@parameter)
                link.send("F",index,output)
                stored.append((index,None,output))
            else:
                hidden = link.receive("F",index).requires_grad_()
                labels = torch.tensor([y if keep else -100 for y,keep in zip(plan["labels"][index],mask[index],strict=True)])
                subtotal = F.cross_entropy((hidden@parameter).reshape(-1,2),labels,reduction="sum",ignore_index=-100)
                # Empty microbatches still backpropagate a connected sum of zero.
                denom = {"token_mean":total, "micro_mean":max(1,sizes[index])*active,
                         "sum_micro_means":max(1,sizes[index])}[objective]
                loss = subtotal/denom
                losses.append(float(loss.detach()))
                stored.append((index,hidden,loss))
            peak = max(peak,len(stored))
        else:
            index,hidden,output = stored.popleft()
            if rank==0:
                output.backward(link.receive("B",index))
            else:
                output.backward()
                link.send("B",index,hidden.grad)
        notes.append(f"{action}{index}")
    assert not stored and next_id==4 and link.sent==link.received==192
    stage = dict(rank=rank,events=notes,peak=peak,sent_payload_bytes=link.sent,
                 received_payload_bytes=link.received,gradient=parameter.grad.tolist())
    if rank==1:
        stage["backprop_objective"]=sum(losses)
        stage["logged_mean"]=sum(losses)/active if objective=="sum_micro_means" else sum(losses)
        stage["backprop_contributions"]=losses
    return stage


def worker(rank,pipe,folder):
    try:
        torch.set_num_threads(1)
        plan = json.loads(PLAN.read_bytes())
        rows = []
        for mask in plan["masks"].values():
            for schedule in plan["schedule"]:
                for objective in plan["objectives"]:
                    rows.append(run_stage(rank,pipe,plan,mask,schedule,objective))
        (folder/f"stage{rank}.json").write_text(json.dumps(rows,allow_nan=False),encoding="utf8")
    except BaseException:
        (folder/f"error{rank}.txt").write_text(traceback.format_exc(),encoding="utf8")
        raise
    finally:
        pipe.close()


def measure(plan):
    ctx = multiprocessing.get_context("spawn")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        ends = ctx.Pipe(duplex=True)
        jobs = []
        try:
            for rank,pipe in enumerate(ends):
                job=ctx.Process(target=worker,args=(rank,pipe,folder))
                job.start()
                jobs.append(job)
            for end in ends: end.close()
            for rank,job in enumerate(jobs):
                job.join(300)
                if job.exitcode!=0:
                    log=folder/f"error{rank}.txt"
                    raise RuntimeError(log.read_text(encoding="utf8") if log.exists() else f"Stage {rank} did not complete")
        finally:
            for end in ends: end.close()
            for job in jobs:
                if job.is_alive(): job.terminate()
                job.join()
        stages=[json.loads((folder/f"stage{r}.json").read_bytes()) for r in (0,1)]
    keys=[(m,s,o) for m in plan["masks"] for s in plan["schedule"] for o in plan["objectives"]]
    runs=[]
    for (mask,schedule,objective),front,back in zip(keys,*stages,strict=True):
        runs.append(dict(mask=mask,schedule=schedule,objective=objective,logged_mean=back.pop("logged_mean"),
                         backprop_objective=back.pop("backprop_objective"),contributions=back.pop("backprop_contributions"),
                         stages=[front,back]))
    return dict(plan_sha256=sha256(PLAN.read_bytes()).hexdigest(),device="cpu",torch=str(torch.__version__),
                optimizer_steps=0,processes=2,boundary_shape=[1,2,3],payload_bytes_per_message=48,frame_bytes=FRAME.size,runs=runs)


if __name__=="__main__":
    if not __debug__: raise RuntimeError("Run without -O to enable the checks")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save",type=Path,required=True,help="new result file")
    args=parser.parse_args()
    if args.save.exists(): parser.error("Choose a new result file")
    plan=json.loads(PLAN.read_bytes())
    report=measure(plan)
    with TemporaryDirectory(dir=args.save.resolve().parent) as tmp:
        checked=Path(tmp)/"report.json"
        checked.write_bytes((json.dumps(report,indent=2,allow_nan=False)+"\n").encode())
        checks=verify(checked,plan)
        with args.save.open("xb") as out: out.write(checked.read_bytes())
    print(json.dumps(checks,indent=2))
