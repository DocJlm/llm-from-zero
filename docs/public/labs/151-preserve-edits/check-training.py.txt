from pathlib import Path
import argparse,json,subprocess,sys,time
import torch
from spec import canonical
from runtime_data import Data
import checkpoint as ck
import training
def ntensors(x):
    if isinstance(x,torch.Tensor):return 1
    if isinstance(x,dict):return sum(ntensors(v) for v in x.values())
    if isinstance(x,(list,tuple)):return sum(ntensors(v) for v in x)
    return 0
def main(data,views,out):
    out=out.resolve();data=data.resolve();views=views.resolve();out.mkdir(parents=True,exist_ok=False);ck.setup(151,1);d=Data(data,views);runs=[];comparisons=[];states={};rejections={}
    common=['--data',str(data),'--views',str(views),'--updates','6','--batch','4','--micro','2','--warmup','1','--val-every','2','--val-limit','4','--threads','1','--seed','151']
    for arm in ['text','clean','noisy']:
        for suffix,extra in [('full',[]),('prefix',['--stop-after','2']),('resume',['--resume',str(out/(arm+'-prefix')/'checkpoint.pt')])]:
            name=arm+'-'+suffix;cmd=[sys.executable,'-B','-X','utf8',str(Path(__file__).with_name('train.py')),*common,'--arm',arm,'--out',str(out/name),*extra];start=time.perf_counter()
            with (out/(name+'.log')).open('xb') as f:p=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
            runs.append({'name':name,'exit_code':p.returncode,'seconds':time.perf_counter()-start});assert p.returncode==0,name
        full=ck.load(out/(arm+'-full')/'checkpoint.pt','training151-v1');resumed=ck.load(out/(arm+'-resume')/'checkpoint.pt','training151-v1');states[arm]=full
        assert full['payload_sha256']==resumed['payload_sha256'],arm+' complete payload differs'
        training.validate_state(full,d.identity);comparisons.append({'arm':arm,'complete_payload_equal':True,'payload_sha256':full['payload_sha256'],'tensors':ntensors(full),'logical_counters':full['counters'],'Adam_parameter_states':len(full['optimizer']['state']),'inactive_parameters':training.inactive(arm)})
        first=next(iter(full['model']));oid=next(iter(full['optimizer']['state']));pids=[i for g in full['optimizer']['param_groups'] for i in g['params']];unused=next(i for i in pids if i not in full['optimizer']['state'])
        def setin(x,path,value):
            target=x
            for k in path[:-1]:target=target[k]
            target[path[-1]]=value
        mutations={
            'source_hash':lambda x:setin(x,['source_sha256'],'0'*64),
            'plan_hash':lambda x:setin(x,['plan_sha256'],'0'*64),
            'dataset_hash':lambda x:setin(x,['dataset_sha256'],'0'*64),
            'runtime':lambda x:setin(x,['runtime','threads'],2),
            'missing_rng':lambda x:x.pop('rng'),
            'step_overflow':lambda x:setin(x,['step'],7),
            'scheduler_step':lambda x:setin(x,['scheduler','last_step'],5),
            'invalid_learning_rate':lambda x:setin(x,['settings','min_lr'],2),
            'arm_state_mismatch':lambda x:setin(x,['settings','arm'],'text' if arm!='text' else 'clean'),
            'train_ids_order':lambda x:x['train_ids'].reverse(),
            'sampler_position':lambda x:setin(x,['sampler','position'],25),
            'sampler_duplicate':lambda x:setin(x,['sampler','order',0],x['sampler']['order'][1]),
            'torch_rng_shape':lambda x:setin(x,['rng','torch'],torch.zeros(3,dtype=torch.uint8)),
            'numpy_rng_dtype':lambda x:setin(x,['rng','numpy','keys'],x['rng']['numpy']['keys'].float()),
            'numpy_rng_negative':lambda x:x['rng']['numpy']['keys'].fill_(-1),
            'time_rng_dtype':lambda x:setin(x,['generators','time'],x['generators']['time'].float()),
            'model_dtype':lambda x:setin(x,['model',first],x['model'][first].double()),
            'model_nonfinite':lambda x:x['model'][first].fill_(float('nan')),
            'Adam_negative_variance':lambda x:x['optimizer']['state'][oid]['exp_avg_sq'].fill_(-1),
            'Adam_step':lambda x:x['optimizer']['state'][oid]['step'].fill_(5),
            'Adam_missing_active':lambda x:x['optimizer']['state'].pop(oid),
            'Adam_unexpected_inactive':lambda x:x['optimizer']['state'].update({unused:ck.clone(x['optimizer']['state'][oid])}),
            'validation_test_split':lambda x:setin(x,['validation_history',0,'split'],'test'),
            'validation_nonfinite':lambda x:setin(x,['validation_history',0,'weighted_MSE'],float('nan')),
            'best_step':lambda x:setin(x,['best','metrics','step'],5),
            'counter':lambda x:setin(x,['counters','optimizer_updates'],5),
            'wrong_sample_history':lambda x:setin(x,['training_log',0,'request_ids',0],'0'*64),
        }
        rejected=[]
        for label,mutate in mutations.items():
            bad=ck.clone(full);mutate(bad)
            try:training.validate_state(bad,d.identity)
            except (ValueError,RuntimeError,KeyError,TypeError) as e:rejected.append({'case':label,'error':type(e).__name__,'message':str(e)})
            else:raise AssertionError((arm,label))
        assert len(rejected)==27;rejections[arm]=rejected
    draws=[[{'ids':r['request_ids'],'draw_hashes':r['draw_hashes']} for r in states[a]['training_log']] for a in ['text','clean','noisy']];assert draws[0]==draws[1]==draws[2]
    events=0
    for run in runs:
        rows=json.loads((out/run['name']/'read-audit.json').read_bytes());events+=len(rows)
        assert all(e['allowed'] and not e['write'] and e['role'] in ['metadata','train','val'] for e in rows)
        assert all(e['path'] not in ['data/private/truth.jsonl','views/private/test.jsonl','views/public/test.jsonl'] for e in rows)
    result={'passed':True,'comparisons':comparisons,'bad_state_rejections':rejections,'same_sample_and_noise_streams_across_arms':True,'physical_execution':{'optimizer_updates':36,'backward_calls':72,'train_Editor_forwards':72,'validation_Editor_forwards':36,'total_Editor_forwards':108},'runs':runs,'actual_read_events':events,'test_or_combined_truth_opened':False,'training_scope':'Each arm only 6 logical CPU updates, with a separately executed 2+4 recovery path. No image-quality or complete 3000-step learning claim.','GPU':0}
    (out/'result.json').write_bytes(canonical(result)+b'\n');print(json.dumps({'passed':True,'comparisons':comparisons,'rejections_per_arm':27,'physical_execution':result['physical_execution'],'read_events':events},ensure_ascii=False))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--views',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();main(a.data,a.views,a.out)
