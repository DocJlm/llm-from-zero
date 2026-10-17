"""Small original EMA and worker partition checks, not a training run."""
from pathlib import Path
from datetime import datetime, timezone
from types import SimpleNamespace
from abc import abstractmethod
from unittest.mock import patch
import ast
import hashlib
import json
import platform
import traceback
import numpy as np
import torch
from torch import nn
from torch.utils.data import IterableDataset

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/multimodal-latent-image'
OUT=ROOT/'research/latent-image-execution-check-v1.json'
assert not OUT.exists()
inventory={r['path']:r for part in ['implementation','condition-deps','data']
           for r in json.loads((ROOT/f'research/manifests/multimodal-latent-image-{part}-v1.json').read_bytes())['files']}
checks=[];loaded=[]


def ident(p):
    b=p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def load(rel,names,extra=None,parent=None):
    p=BASE/rel;identity=ident(p)
    assert identity['sha256']==inventory[identity['path']]['sha256']
    body=ast.parse(p.read_text(encoding='utf-8')).body
    if parent:body=next(n for n in body if isinstance(n,ast.ClassDef) and n.name==parent).body
    nodes=[n for n in body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names]
    assert {n.name for n in nodes}==set(names)
    ns=dict(torch=torch,nn=nn,np=np,IterableDataset=IterableDataset,abstractmethod=abstractmethod)
    ns.update(extra or {})
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),ns)
    loaded.append(dict(source=identity,parent=parent,definitions=[dict(name=n.name,start=n.lineno,end=n.end_lineno) for n in nodes]))
    return ns


def record(name,**evidence):checks.append(dict(name=name,passed=True,**evidence))


report=dict(created_at=datetime.now(timezone.utc).isoformat(),source=ident(Path(__file__)),
            environment=dict(python=platform.python_version(),torch=torch.__version__,numpy=np.__version__,device='cpu'),
            loaded_definitions=loaded,checks=checks,optimizer_steps=0,full_models_run=False,lightning_trainer_run=False,
            worker_processes_started=0,weights_or_datasets_downloaded=False)
try:
    EMA=load('condition-deps-v1/ldm/modules/ema.py',{'LitEma'})['LitEma']
    batch_end=load('implementation-v1/ldm/ldm/models/diffusion/ddpm.py',{'on_train_batch_end'},parent='DDPM')['on_train_batch_end']
    model=nn.Linear(1,1,bias=False)
    with torch.no_grad():model.weight.zero_()
    ema=EMA(model);holder=SimpleNamespace(use_ema=True,model=model,model_ema=ema)
    snapshots=[]
    for value in [0.,1.,1.]:
        with torch.no_grad():model.weight.fill_(value)
        batch_end(holder)
        snapshots.append(dict(model_weight=model.weight.item(),ema_weight=ema.weight.item(),ema_calls=ema.num_updates.item()))
    expected=[0.,.75,12/13]
    assert all(abs(row['ema_weight']-e)<1e-7 for row,e in zip(snapshots,expected))
    other=nn.Linear(1,1,bias=False)
    with torch.no_grad():other.weight.zero_()
    update_only=EMA(other)
    with torch.no_grad():other.weight.fill_(1.)
    update_only(other)
    assert abs(update_only.weight.item()-9/11)<1e-7
    record('Original batch-end hook counts every call even without a parameter change',
           manual_parameter_sequence=[0.,1.,1.],observed=snapshots,expected=expected,
           ema_called_only_at_parameter_change=update_only.weight.item(),expected_update_only=9/11,
           boundary='One parameter set manually, original hook and EMA executed; no optimizer or Lightning loop. Models have no random forward.')

    different=nn.Linear(1,1,bias=False)
    with torch.no_grad():different.weight.zero_()
    different_ema=EMA(different)
    different.double()
    with torch.no_grad():different.weight.fill_(1.)
    different_ema(different)
    assert different_ema.num_updates.item()==1 and different_ema.weight.dtype==torch.float32
    assert different_ema.weight.item()==0.
    record('Converting only model dtype leaves the original EMA buffer unchanged in this path',
           model_dtype=str(different.weight.dtype),ema_dtype=str(different_ema.weight.dtype),
           model_weight=different.weight.item(),stored_ema_weight=different_ema.weight.item(),
           ema_call_count=different_ema.num_updates.item(),
           boundary='Original type_as creates a local converted tensor for this mismatch; ordinary same-dtype behavior is the previous check.')

    base=load('data-v1/ldm/data/base.py',{'Txt2ImgIterableBaseDataset'})['Txt2ImgIterableBaseDataset']
    class ManualIds(base):
        def __iter__(self):return iter(self.sample_ids)
    worker=load('implementation-v1/ldm/main.py',{'worker_init_fn'},{'Txt2ImgIterableBaseDataset':base})['worker_init_fn']
    partitions=[];old_numpy_state=np.random.get_state()
    try:
        for worker_id in range(3):
            ds=ManualIds(num_records=10,valid_ids=list(range(10)))
            info=SimpleNamespace(dataset=ds,id=worker_id,num_workers=3)
            np.random.seed(42)
            with patch('torch.utils.data.get_worker_info',return_value=info):worker(worker_id)
            partitions.append(ds.sample_ids)
    finally:np.random.set_state(old_numpy_state)
    assert partitions==[[0,1,2],[3,4,5],[6,7,8]]
    assert sorted(set(range(10))-set(sum(partitions,[])))==[9]
    record('Original iterable worker partition loses the remainder in the finite case',
           records=10,workers=3,partitions=partitions,missing_ids=[9],
           boundary='Mock worker metadata in one process; no DataLoader worker, real image loading, rank sharding or distributed run.')
    report.update(passed=True,check_count=len(checks))
except Exception as exc:
    report.update(passed=False,check_count=len(checks),error=repr(exc),traceback=traceback.format_exc())
    raise
finally:
    OUT.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps(dict(output=ident(OUT),passed=report.get('passed'),checks=len(checks))))
