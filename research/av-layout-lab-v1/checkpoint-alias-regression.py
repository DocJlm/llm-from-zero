"""Actual two-update old/fixed comparison; no synthetic training trace."""
from pathlib import Path
import copy,importlib.util,json,sys,torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/141-av-layout';sys.path.insert(0,str(L))
from common import load,read_lines,digest
data=L/'data-v1';worlds=read_lines(data/'worlds.jsonl');requests=read_lines(data/'requests.jsonl');rid=next(r for r in requests if r['split']=='train' and r['mode']=='first');w=next(x for x in worlds if x['id']==rid['world_id']);data_id=digest({'worlds':worlds,'requests':requests});results=[];torch.set_num_threads(1)
for label,path in [('old',D/'source-v1/tiny_model.py'),('fixed',L/'tiny_model.py')]:
    spec=importlib.util.spec_from_file_location('tiny_alias_'+label,path);tm=importlib.util.module_from_spec(spec);spec.loader.exec_module(tm)
    torch.manual_seed(991);m=tm.TinyAV().double().train();opt=tm.optimizer(m)
    def step(seed):
        batch=tm.collate([tm.prepare(w,rid,seed)]);opt.zero_grad(set_to_none=True);loss=tm.loss(m(batch),batch);tm.backward(loss);tm.update(opt,m);return float(loss.detach())
    first=step(61);snap=tm.checkpoint(m,opt,1,data_id,{'kind':'alias-regression'});initial=copy.deepcopy(snap['optimizer']['state'][0]['exp_avg']);tm.restore(snap,m,opt,data_id,{'kind':'alias-regression'});shared=opt.state_dict()['state'][0]['exp_avg'].data_ptr()==snap['optimizer']['state'][0]['exp_avg'].data_ptr();second=step(62)
    changed=not torch.equal(initial,snap['optimizer']['state'][0]['exp_avg']);assert shared==changed==(label=='old')
    results.append({'label':label,'shared_tensor_storage':shared,'saved_optimizer_mutated_after_resume':changed,'saved_step_after_update':snap['optimizer']['state'][0]['step'].item(),'actual_losses':[first,second],'final_weights_sha256':tm.state_sha(m),'calls':dict(tm.COUNTERS)})
assert results[0]['actual_losses']==results[1]['actual_losses'] and results[0]['final_weights_sha256']==results[1]['final_weights_sha256']
(D/'checkpoint-alias-regression.json').write_text(json.dumps({'passed':True,'cases':results,'fix':'Deep-copy optimizer payload before load_state_dict; prior checkpoint stays immutable','total_additional_calls':{'forward':4,'backward':4,'optimizer_updates':4}},ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(results))
