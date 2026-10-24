from pathlib import Path
import argparse,sys,json,hashlib
p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--out',required=True);a=p.parse_args()
root=Path(a.root).resolve();sys.path.insert(0,str(root))
import protocol,scene,scoring,model
import torch,numpy,PIL
modules=[protocol,scene,scoring,model]
for m in modules:assert Path(m.__file__).resolve().parent==root,m.__file__
torch.set_num_threads(2);torch.manual_seed(152)
net=model.BoatFlow().eval();x=torch.randn(1,3,13,32,32);source=torch.zeros(1,3,32,32);tokens=torch.tensor([protocol.encode(protocol.prompt(1,-1))]);time=torch.tensor([.5])
with torch.no_grad():out=net(x,source,tokens,time,'concat')
assert list(out.shape)==[1,3,13,32,32] and torch.isfinite(out).all();assert sum(p.numel() for p in net.parameters())==74256
report={'passed':True,'module_files':[{'name':m.__name__,'path':Path(m.__file__).name,'sha256':hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest()} for m in modules],'all_imported_from_requested_extracted_root':True,'torch':torch.__version__,'numpy':numpy.__version__,'Pillow':PIL.__version__,'CPU_threads':2,'neural_entries':1,'neural_completed':1,'autograd_calls':0,'optimizer_updates':0,'default_model_shape':list(out.shape),'parameters':74256,'output_float32_sha256':hashlib.sha256(out.numpy().tobytes()).hexdigest(),'scope':'One fresh default model forward to check extracted imports and runnable core; not full training or learned video'}
dest=Path(a.out);dest.parent.mkdir(parents=True,exist_ok=True)
with dest.open('x',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
print(report)
