from pathlib import Path
import hashlib,json,math
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/133-index-pool';T=L/'training-run-v1'
def read(p):return json.loads(p.read_bytes())
s=read(T/'summary.json');manifest=read(T/'dataset-manifest.json')
assert hashlib.sha256((L/'train.py').read_bytes()).hexdigest()==s['script_sha256']
assert hashlib.sha256((T/'dataset.pt').read_bytes()).hexdigest()==manifest['file_sha256']
data=torch.load(T/'dataset.pt',weights_only=True)
for name,row in manifest['tensors'].items():
 v=data[name]
 assert list(v.shape)==row['shape']
 assert hashlib.sha256(v.contiguous().numpy().tobytes()).hexdigest()==row['raw_tensor_sha256']
assert torch.equal(data['queries'],data['keys'][torch.arange(512)[:,None],data['targets']]+data['noise'])
assert ((data['targets']>=0)&(data['targets']<torch.tensor([16,32,64,96,128])[None,:])).all()
parts=[set(data[k].tolist()) for k in ['train_ids','validation_ids','test_ids']]
assert [len(p) for p in parts]==[384,64,64] and len(set.union(*parts))==512
rows=[]
for seed in [133,134,135]:
 d=T/f'seed-{seed}';logs=[json.loads(x) for x in (d/'training.jsonl').read_text().splitlines()]
 assert [x['step'] for x in logs]==list(range(1,1025))
 assert all(math.isfinite(x['KL_before_update']) and math.isfinite(x['grad_norm_before_clip']) for x in logs)
 assert all(x['lr']==.001*min(x['step']/32,1.) for x in logs)
 report=read(d/'report.json')
 assert [v['step'] for v in report['validation']]==[256,512,768,1024]
 assert report['selected_step']==min(report['validation'],key=lambda v:(v['mean_KL'],v['step']))['step']==256
 assert report['resume_step513_exact_parameters_optimizer_and_RNG']
 best=torch.load(d/'best-validation.pt',weights_only=True)
 final=torch.load(d/'final-step1024.pt',weights_only=True)
 resume=torch.load(d/'resume-step512.pt',weights_only=True)
 assert best['selected_step']==256 and final['step']==1024 and resume['step']==512
 assert sum(v.numel() for v in best['model'].values())==1152
 group=final['optimizer']['param_groups'][0]
 assert group['betas']==(.9,.999) and group['eps']==1e-8 and group['weight_decay']==0.
 assert len(report['test']['per_sequence_KL_recall_mass'])==64 and report['test']['query_count']==320
 rows.append({'seed':seed,'log_steps':len(logs),'selected_step':256,'optimizer_betas':group['betas'],'optimizer_epsilon':group['eps'],
              'resume_checkpoint_step':512,'final_checkpoint_step':1024,'artifacts_consistent':True})
result={'passed':True,'synthetic_dataset_reconstruction_exact':True,'identity_splits_disjoint':True,
 'rows':rows,'data_tensor_hashes_verified':len(manifest['tensors']),'training_log_rows':3072,
 'model_forward_calls':0,'backward_calls':0,'optimizer_steps':0,'new_training_runs':0}
(D/'training-artifact-checks.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(result,ensure_ascii=False))
