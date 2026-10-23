"""Bounded CPU equivalence and recovery diagnostics, not online policy training."""
from pathlib import Path
import argparse,copy,hashlib,json,sys,tempfile,time,traceback,shutil
from contextlib import contextmanager
import torch
from request_data import load_dataset,data_sha
from prefix_model import PrefixDecoder,run_path,objective,prepare,forest
from task_data import TOKEN

METHODS=['independent','padded','merged']

@contextmanager
def checkpoint_directory(output,report):
    folder=Path(tempfile.mkdtemp(prefix='checkpoint-',dir=output))
    assert folder.resolve().parent==output.resolve()
    try:
        yield folder
    finally:
        # Windows scanners can briefly hold a just-closed file; retry only cleanup.
        # Never rerun numerical work due to a cleanup observation failure.
        failures=[]
        for attempt in range(6):
            try:
                assert folder.resolve().parent==output.resolve()
                shutil.rmtree(folder);break
            except PermissionError as e:
                failures.append(str(e))
                if attempt==5:raise
                time.sleep(0.2*(attempt+1))
        report['checkpoint_cleanup']={'attempts':attempt+1,'transient_errors':failures,'removed':not folder.exists()}

def main():
    if not __debug__:raise SystemExit('run without -O')
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    if a.out.exists():raise SystemExit('output exists; no overwrite')
    rows=load_dataset(a.data)[:32];dataset_hash=data_sha(rows);a.out.mkdir(parents=True)
    started=time.perf_counter();torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    counts={'root_forward_attempts':0,'root_forward_completed':0,'backward_calls':0,'optimizer_steps':0}
    report={'passed':False,'scope':'Original398976parameter decoder,8SFTworlds/32teacher requests;no model rollout,MiniMax weights,online RL or speed benchmark.','counts':counts,'data_sha256':dataset_hash,'device':'cpu','torch':torch.__version__}
    def model(dtype,state=None):
        m=PrefixDecoder().to(dtype)
        if state is not None:m.load_state_dict(state)
        m.register_forward_pre_hook(lambda *unused:counts.__setitem__('root_forward_attempts',counts['root_forward_attempts']+1))
        m.register_forward_hook(lambda *unused:counts.__setitem__('root_forward_completed',counts['root_forward_completed']+1))
        return m
    def gradients(loss,m):
        counts['backward_calls']+=1
        return [x.detach().clone() for x in torch.autograd.grad(loss,tuple(m.parameters()))]
    def compare(actual,expected,atol,rtol):
        if len(actual)!=len(expected):raise AssertionError('different tensor counts')
        worst={'max_abs':0.,'tensor_index':-1}
        for i,(x,y) in enumerate(zip(actual,expected)):
            diff=float((x-y).abs().max())
            if diff>worst['max_abs']:worst={'max_abs':diff,'tensor_index':i}
            assert torch.isfinite(x).all() and torch.isfinite(y).all()
            assert torch.allclose(x,y,atol=atol,rtol=rtol),(i,diff,atol,rtol)
        return worst
    def evaluate(m,records,method,padding=0):
        outputs=run_path(m,records,method,padding);loss=objective(outputs,records)
        gs=gradients(loss,m)
        return [x.detach() for x in outputs],loss.detach(),gs
    def literal_loss(outputs,records):
        # Independent request-level normalization using gathered log-probabilities.
        groups={}
        for output,r in zip(outputs,records):
            positions=[i for i,v in enumerate(r['response_mask'][1:]) if v]
            targets=torch.tensor([r['input_ids'][i+1] for i in positions])
            lp=output[positions].log_softmax(-1).gather(-1,targets[:,None]).squeeze(-1)
            groups.setdefault(r['world_id'],[]).append(-lp.mean()/4)
        return torch.stack([sum(v) for v in groups.values()]).mean()
    try:
        phase='gradient-equivalence';report['phase']=phase;comparisons=[];base64=None
        for seed in [137,138,139]:
            for dtype,atol,rtol in [(torch.float64,1e-9,1e-7),(torch.float32,1e-6,1e-4)]:
                torch.manual_seed(seed);initial=model(dtype);state=copy.deepcopy(initial.state_dict())
                assert sum(p.numel() for p in initial.parameters())==398976
                reference=None
                for method in METHODS:
                    m=model(dtype,state);output,loss,grad=evaluate(m,rows,method)
                    manual=literal_loss(output,rows);assert torch.allclose(loss,manual,atol=atol,rtol=rtol)
                    if reference is None:reference=(output,loss,grad)
                    errors={'logits':compare(output,reference[0],atol,rtol),'loss':compare([loss],[reference[1]],atol,rtol),'gradients':compare(grad,reference[2],atol,rtol)}
                    comparisons.append({'seed':seed,'dtype':str(dtype),'method':method,'loss':float(loss),'parameter_tensors':len(grad),'errors':errors})
                if seed==137 and dtype==torch.float64:base64=(state,reference)
                print(json.dumps({'phase':phase,'seed':seed,'dtype':str(dtype),'passed':True}),flush=True)
        report['gradient_equivalence']=comparisons
        state,reference=base64;phase='edge-cases';report['phase']=phase;edge=[]
        cases={}
        r=copy.deepcopy(rows[:4])
        for i,x in enumerate(r):x['context_epoch']='no-share-'+str(i)
        cases['no-shared-state']=r
        r=[]
        for i in range(4):
            x=copy.deepcopy(rows[0]);x.update(request_id='copy-'+str(i),parent_request_id=None);r.append(x)
        cases['all-shared-state']=r
        r=copy.deepcopy(rows[:4]);r[0]['position_ids']=[i+3 for i in r[0]['position_ids']];cases['different-positions']=r
        r=copy.deepcopy(rows[:4]);r[0]['model_version']='cache-identity-other-version';cases['different-version-identity']=r
        r=copy.deepcopy(rows[:4]);r[0]['ancestor_indices']=[list(range(max(0,i-1),i+1)) for i in range(len(r[0]['input_ids']))];cases['different-attention-mask']=r
        r=copy.deepcopy(rows[:4]);n=len(r[0]['prompt_ids']);r[0]['response_ids'][0]=TOKEN['PAD'];r[0]['input_ids'][n]=TOKEN['PAD'];cases['PAD-emitted-as-response']=r
        r=copy.deepcopy(rows[:4]);x=copy.deepcopy(r[0]);x.update(request_id=r[3]['request_id'],parent_request_id=r[2]['request_id'],context_epoch=r[3]['context_epoch']);r[3]=x;cases['rewrite-same-tokens-new-epoch']=r
        for name,records in cases.items():
            ref=None
            for method in METHODS:
                got=evaluate(model(torch.float64,state),records,method)
                if ref is None:ref=got
                errors={'logits':compare(got[0],ref[0],1e-9,1e-7),'loss':compare([got[1]],[ref[1]],1e-9,1e-7),'gradients':compare(got[2],ref[2],1e-9,1e-7)}
                edge.append({'case':name,'method':method,'errors':errors})
            packed=prepare(records,'merged')
            if name=='no-shared-state':assert packed['computed_positions']==packed['unshared_positions']
            if name=='all-shared-state':assert packed['computed_positions']*4==packed['unshared_positions']
            # For every mapped node, explicitly reconstruct token/position/ancestor identity.
            nodes,mappings=forest(records)
            for record,mapping in zip(records,mappings):
                for i,node in enumerate(mapping):
                    assert nodes[node]['token']==record['input_ids'][i] and nodes[node]['position']==record['position_ids'][i]
                    assert nodes[node]['allowed']==[mapping[j] for j in record['ancestor_indices'][i]]
        report['edge_cases']=edge
        report['version_edge_scope']='Different labels prohibit cache reuse;all requests here deliberately use the same diagnostic weights. This is not an off-policy/multi-checkpoint inference check.'
        padded=[]
        for method in ['padded','merged']:
            got=evaluate(model(torch.float64,state),rows,method,7)
            padded.append({'method':method,'extra_padding':7,'logits':compare(got[0],reference[0],1e-9,1e-7),'gradients':compare(got[2],reference[2],1e-9,1e-7)})
        report['padding']=padded
        parts=[]
        for i in range(0,32,4):
            m=model(torch.float64,state);output=run_path(m,rows[i:i+4],'merged');parts.append(gradients(objective(output,rows[i:i+4])/8,m))
        accumulated=[sum(p[i] for p in parts) for i in range(len(parts[0]))]
        report['world_accumulation']=compare(accumulated,reference[2],1e-9,1e-7)
        m=model(torch.float64,state);wrong=run_path(m,rows,'wrong-flat');wrong_loss=objective(wrong,rows);wrong_g=gradients(wrong_loss,m)
        flat_error=max(float((x.detach()-y).abs().max()) for x,y in zip(wrong,reference[0]));assert flat_error>1e-5
        duplicate=cases['all-shared-state'];m=model(torch.float64,state);out=run_path(m,duplicate,'merged')
        good=objective(out,duplicate);bad=objective(out,duplicate,wrong_dedup=True);assert abs(float(good.detach()-bad.detach()))>0.1
        report['wrong_controls']={'flat_sibling_leak_logit_error':flat_error,'flat_loss':float(wrong_loss.detach()),'correct_loss':float(reference[1]),'flat_gradient_error':max(float((x-y).abs().max()) for x,y in zip(wrong_g,reference[2])),'dedup_correct_loss':float(good.detach()),'dedup_wrong_loss':float(bad.detach()),'both_rejected':True}
        # All gradients/logits passed before diagnostic updates; performance remains separate.
        phase='five-step-update-and-restore';report['phase']=phase;training=[]
        def optimizer(m):return torch.optim.AdamW(m.parameters(),lr=1e-4,betas=(.9,.95),eps=1e-8,weight_decay=0)
        def step(m,opt,method):
            opt.zero_grad(set_to_none=True);loss=objective(run_path(m,rows,method),rows)
            counts['backward_calls']+=1;loss.backward()
            torch.nn.utils.clip_grad_norm_(m.parameters(),1.,error_if_nonfinite=True)
            opt.step();counts['optimizer_steps']+=1
            return float(loss.detach())
        with checkpoint_directory(a.out,report) as temp:
            folder=Path(temp);assert folder.resolve().parent==a.out.resolve()
            for seed in [137,138,139]:
                torch.manual_seed(seed);initial=model(torch.float64);state=copy.deepcopy(initial.state_dict());reference_params=None
                for method in METHODS:
                    m=model(torch.float64,state);opt=optimizer(m);losses=[];checkpoint=folder/(str(seed)+'-'+method+'.pt')
                    for i in range(5):
                        losses.append(step(m,opt,method))
                        if i==1:
                            with checkpoint.open('wb') as stream:
                                torch.save({'model':m.state_dict(),'optimizer':opt.state_dict(),'rng':torch.get_rng_state(),'request_sha256':dataset_hash,'next_step':2,'request_maps':prepare(rows,'merged')['maps'],'source':'fixed_synthetic_batch_not_online_RL'},stream)
                    target=[p.detach().clone() for p in m.parameters()];target_rng=torch.rand(4)
                    with checkpoint.open('rb') as stream:
                        saved=torch.load(stream,map_location='cpu',weights_only=True)
                    assert saved['request_sha256']==dataset_hash and saved['next_step']==2 and saved['request_maps']==prepare(rows,'merged')['maps']
                    restored=model(torch.float64);restored.load_state_dict(saved['model']);opt2=optimizer(restored);opt2.load_state_dict(saved['optimizer']);torch.set_rng_state(saved['rng'])
                    replay=[step(restored,opt2,method) for _ in range(saved['next_step'],5)]
                    assert replay==losses[2:] and torch.equal(torch.rand(4),target_rng)
                    assert all(torch.equal(x,y) for x,y in zip(target,restored.parameters()))
                    s1,s2=opt.state_dict(),opt2.state_dict();assert s1['param_groups']==s2['param_groups']
                    for key in s1['state']:
                        for field in s1['state'][key]:assert torch.equal(s1['state'][key][field],s2['state'][key][field])
                    if reference_params is None:reference_params=target
                    error=compare(target,reference_params,1e-9,1e-7)
                    training.append({'seed':seed,'method':method,'dtype':'float64','steps':5,'replayed_steps':3,'losses':losses,'five_step_parameter_error':error,'model_Adam_RNG_cursor_maps_restore_exact':True,'checkpoint_sha256':hashlib.sha256(checkpoint.read_bytes()).hexdigest()})
                print(json.dumps({'phase':phase,'seed':seed,'passed':True}),flush=True)
            report['diagnostic_updates']=training
        assert not folder.exists();report['temporary_checkpoints_removed']=True
        packed=prepare(rows,'merged');report['workload']={k:packed[k] for k in ['unshared_positions','computed_positions','padded_slots']}
        report['workload']['original_loss_terms']=sum(sum(r['response_mask']) for r in rows)
        report.update(passed=True,phase='complete',parameters=398976,full_training_runs=0,real_model_generated_responses=0,GPU_calls=0,measured_speedup=None)
    except Exception as e:
        report['error']={'type':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()}
    data=(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode();(a.out/'results.json').write_bytes(data)
    provenance={'orig_argv':sys.orig_argv,'python':sys.version,'duration_seconds':time.perf_counter()-started,'results_sha256':hashlib.sha256(data).hexdigest(),'sources':{n:hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in ['check-model.py','prefix_model.py','request_data.py','task_data.py']}}
    (a.out/'provenance.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'passed':report['passed'],'phase':report['phase'],'counts':counts,'error':report.get('error',{}).get('message')}),flush=True)
    return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
