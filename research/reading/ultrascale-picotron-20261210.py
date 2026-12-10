"""Exercise two pinned Picotron schedules on a two-process CPU pipe and compare every gradient with a single-graph CPU reference."""
import ast
from hashlib import sha1, sha256
import json
import multiprocessing
from pathlib import Path
import struct
import traceback
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import torch
from torch.nn import functional as F

HERE=Path(__file__).resolve().parent
REF=HERE.parents[1]/".references/ultrascale-pipeline"
SCHEDULES=("train_step_pipeline_afab","train_step_pipeline_1f1b")
BLOBS={"pipeline_parallel.py":"f3f8203876e6432d29353283f9a8364706865d6d",
       "pp_communications.py":"fcbd31b8442963c51b57f2892c255cf6add4e447",
       "train.py":"cbe0fc73a3e61d5cbfdf74fede1edee56f7165da"}
DTYPE=torch.float64
SHAPE=(1,2,3)


def original(name):
    raw=(REF/name).read_bytes()
    assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==BLOBS[name]
    return ast.parse(raw)


def install(nodes,ns,file):
    exec(compile(ast.Module(body=nodes,type_ignores=[]),file,"exec"),ns)


def fixture():
    x=torch.tensor([[[1.,-.3],[.5,2.]], [[-.4,.7],[1.1,.2]], [[1.4,.9],[-.3,.4]], [[.2,-1.],[1.3,-.1]]],dtype=DTYPE)
    y=torch.tensor([[0,1],[1,1],[0,0],[1,0]])
    w=torch.tensor([[.3,-.1,.7],[.4,.8,-.2]],dtype=DTYPE,requires_grad=True)
    v=torch.tensor([[.1,.9],[-.2,.5],[.6,-.4]],dtype=DTYPE,requires_grad=True)
    return x,y,w,v


class Batches:
    def __init__(self,x,y):
        self.x,self.y=x,y
        self.grad_acc_steps=len(x)
        self.index=0

    def __next__(self):
        i=self.index
        self.index+=1
        return dict(input_ids=self.x[i:i+1],position_ids=torch.arange(2)[None,:],target_ids=self.y[i:i+1])


def worker(rank,folder,pipe):
    torch.set_num_threads(1)
    sent=received=0

    def send(tensor):
        nonlocal sent
        assert tensor.shape==SHAPE and tensor.dtype==DTYPE
        pipe.send_bytes(struct.pack("<6d",*tensor.detach().reshape(-1).tolist()))
        sent+=1

    def receive():
        nonlocal received
        if not pipe.poll(90): raise TimeoutError("CPU training peer did not send the next tensor")
        values=struct.unpack("<6d",pipe.recv_bytes(48))
        received+=1
        return torch.tensor(values,dtype=DTYPE).reshape(SHAPE).requires_grad_()

    def communicate(operation,device,dtype,tensor=None,shapes=None):
        if operation=="send_forward" and rank==0 or operation=="send_backward" and rank==1:
            send(tensor)
        elif operation=="recv_forward" and rank==1 or operation=="recv_backward" and rank==0:
            return receive()
        return None

    def exchange(operation,send_tensor,recv_shapes,device,dtype):
        if operation=="send_fwd_recv_bwd" and rank==0 or operation=="send_bwd_recv_fwd" and rank==1:
            send(send_tensor)
            return receive()
        return None

    try:
        group=SimpleNamespace(pp_rank=rank,pp_world_size=2,pp_is_first_stage=rank==0,pp_is_last_stage=rank==1,
                              cp_dp_world_size=1)
        ns=dict(torch=torch,pgm=SimpleNamespace(process_group_manager=group),F=F,
                pipeline_communicate=communicate,bidirectional_pipeline_communicate=exchange)
        tree=original("pipeline_parallel.py")
        backward=next(n for cls in tree.body if isinstance(cls,ast.ClassDef) and cls.name=="PipelineParallel"
                      for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=="backward")
        install([backward,*[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in SCHEDULES]],ns,"fixed-picotron-schedule")
        reports=[]
        for schedule in SCHEDULES:
            for m in (1,4):
                x,y,w,v=fixture()
                x,y=x[:m],y[:m]
                parameter=w if rank==0 else v
                outstanding=peak=0
                actions=[]
                def forward(input_ids,position_ids,hidden_states):
                    nonlocal outstanding,peak
                    actions.append("F")
                    outstanding+=1
                    peak=max(peak,outstanding)
                    return torch.tanh(input_ids@w) if rank==0 else hidden_states@v
                def backward_step(input_tensor,output_tensor,output_tensor_grad):
                    nonlocal outstanding
                    actions.append("B")
                    outstanding-=1
                    assert outstanding>=0
                    return ns["backward"](None,input_tensor,output_tensor,output_tensor_grad)
                model=SimpleNamespace(forward=forward,backward=backward_step)
                loader=Batches(x,y)
                start_sent,start_received=sent,received
                logged=ns[schedule](model,loader,SHAPE,"cpu",DTYPE)
                assert loader.index==m and outstanding==0 and actions.count("B")==m
                _,_,refw,refv=fixture()
                ref_loss=F.cross_entropy((torch.tanh(x@refw)@refv).reshape(-1,2),y.flatten())
                mean_grad,=torch.autograd.grad(ref_loss,refw if rank==0 else refv)
                delta=float((parameter.grad-m*mean_grad).abs().max())
                assert delta<1e-12
                assert abs(logged-(float(ref_loss.detach()) if rank==1 else 0))<1e-12
                assert sent-start_sent==received-start_received==m
                reports.append(dict(sent_payload_bytes=48*m,received_payload_bytes=48*m,schedule=schedule,microbatches=m,rank=rank,log=logged,
                     full_batch_mean=float(ref_loss.detach()),actions="".join(actions),peak_live_outputs=peak,
                     gradient=parameter.grad.tolist(),max_error_vs_m_times_full_batch_gradient=delta))
        (folder/f"rank-{rank}.json").write_bytes(json.dumps(reports).encode())
    except BaseException:
        (folder/f'error-{rank}.txt').write_text(traceback.format_exc(),encoding='utf8')
        raise
    finally:
        pipe.close()


def non_pipeline(m):
    tree=original("train.py")
    step=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="train_step")
    ns=dict(torch=torch,F=F,pgm=SimpleNamespace(process_group_manager=SimpleNamespace(cp_dp_world_size=1)))
    install([step],ns,"fixed-picotron-train-step")
    inputs,labels,w,v=fixture()
    table=inputs.reshape(-1,2)
    ids=torch.arange(2*m).reshape(m,2)
    def model(input_ids):
        return torch.tanh(table[input_ids]@w)@v
    logged=ns["train_step"](model,Batches(ids,labels[:m]),"cpu")
    return dict(microbatches=m,logged=logged,gradients=[w.grad.tolist(),v.grad.tolist()])


def verify():
    for name in BLOBS: original(name)
    context=multiprocessing.get_context("spawn")
    with TemporaryDirectory() as temp:
        folder=Path(temp).resolve()
        ends=context.Pipe(duplex=True)
        processes=[]
        try:
            for rank in (0,1):
                process=context.Process(target=worker,args=(rank,folder,ends[rank]))
                process.start()
                processes.append(process)
            for end in ends: end.close()
            for rank,process in enumerate(processes):
                process.join(240)
                if process.exitcode!=0:
                    error=folder/f"error-{rank}.txt"
                    details=error.read_text(encoding="utf8") if error.exists() else "no worker traceback"
                    raise RuntimeError(f"worker {rank}: {process.exitcode}, {details}")
        finally:
            for end in ends: end.close()
            for process in processes:
                if process.is_alive(): process.terminate()
                process.join()
        rows=[r for rank in (0,1) for r in json.loads((folder/f"rank-{rank}.json").read_bytes())]
    no_pp=[non_pipeline(m) for m in (1,4)]
    for row in rows:
        baseline=next(b for b in no_pp if b["microbatches"]==row["microbatches"])
        assert abs(baseline["logged"]-row["full_batch_mean"])<1e-12
        ref=torch.tensor(baseline["gradients"][row["rank"]],dtype=DTYPE)
        grad=torch.tensor(row["gradient"],dtype=DTYPE)
        assert float((grad-row["microbatches"]*ref).abs().max())<1e-12
    names=["ultra_blog.md","pp_afab.svg","pp_afab2.svg","pp_1f1b.svg","pp_1f1b_scaling.png",*BLOBS]
    return dict(space_revision="c93890dd4b22356ee18ed9b863e6f2d0909729bc",picotron_revision="59714b1bf25541dbeb6f5a721ed15f6d0768e786",
                file_sha256={n:sha256((REF/n).read_bytes()).hexdigest() for n in names},source_blobs=BLOBS,torch=str(torch.__version__),
                transport="local multiprocessing duplex Pipe, six little-endian float64 elements per payload",world_size=2,device="cpu",dtype="float64",optimizer_steps=0,runs=rows,non_pipeline=no_pp)


if __name__=="__main__":
    data=verify()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(data,indent=2)+"\n").encode())
    print([(r["schedule"],r["rank"],r["microbatches"],r["actions"],r["peak_live_outputs"]) for r in data["runs"]])
