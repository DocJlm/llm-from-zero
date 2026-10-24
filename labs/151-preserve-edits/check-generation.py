from pathlib import Path
import argparse,json,subprocess,sys,time,zipfile
import torch
from spec import canonical,digest,image_digest
from runtime_data import Data
import checkpoint as ck
import generation
def main(data,views,training_root,baseline,out,reuse=None,parent_status=None):
    data=data.resolve();views=views.resolve();training_root=training_root.resolve();out=out.resolve();baseline=baseline.resolve();out.mkdir(parents=True,exist_ok=False);ck.setup(151,1);d=Data(data,views);runs=[];folders={};states={}
    if reuse is not None:
        reuse=reuse.resolve();assert parent_status is not None and type(json.loads(parent_status.read_bytes()).get('exit_code')) is int,'prior parent must be authoritatively terminal'
    def invoke(name,arm,algorithm='cached',selection='single',limit=4,extra=()):
        folder=out/name;reused=reuse is not None and (reuse/name/'summary.json').exists()
        if reused:
            folder=reuse/name;state=ck.load(folder/'generation.pt','generation151-v1')
            assert state['settings']=={'algorithm':algorithm,'steps':8,'seed':151,'limit':limit,'selection':selection,'time_shift':1.0,'threads':1} and state['dataset_sha256']==d.identity
            teacher=ck.load(training_root/(arm+'-full')/'checkpoint.pt','training151-v1');assert state['teacher_payload_sha256']==teacher['payload_sha256']
            expected_stop=int(extra[1]) if extra and extra[0]=='--stop-after' else len(state['requests'])*8;assert state['total_steps']==expected_stop
            elapsed=None
        else:
            cmd=[sys.executable,'-B','-X','utf8',str(Path(__file__).with_name('generate.py')),'--data',str(data),'--views',str(views),'--checkpoint',str(training_root/(arm+'-full')/'checkpoint.pt'),'--algorithm',algorithm,'--selection',selection,'--steps','8','--limit',str(limit),'--out',str(folder),*extra];start=time.perf_counter()
            with (out/(name+'.log')).open('xb') as f:p=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
            assert p.returncode==0,name;elapsed=time.perf_counter()-start
        summary=json.loads((folder/'summary.json').read_bytes());runs.append({'name':name,'folder':str(folder),'arm':arm,'algorithm':algorithm,'selection':selection,'seconds':elapsed,'summary':summary,'reused_from_terminal_parent':reused});folders[name]=folder
        return ck.load(folder/'generation.pt','generation151-v1')
    def compare_exports(a,b):
        left=[json.loads(v) for v in (a/'predictions.jsonl').read_bytes().splitlines()];right=[json.loads(v) for v in (b/'predictions.jsonl').read_bytes().splitlines()];assert len(left)==len(right);different=0
        for x,y in zip(left,right):
            assert {k:v for k,v in x.items() if k!='raw_file_sha256'}=={k:v for k,v in y.items() if k!='raw_file_sha256'}
            assert (a/x['image']).read_bytes()==(b/y['image']).read_bytes()
            members=[]
            for root,row in [(a,x),(b,y)]:
                raw=root/row['raw_file'];assert digest(raw.read_bytes())==row['raw_file_sha256']
                loaded=torch.load(raw,map_location='cpu',weights_only=True);assert ck.identity(loaded['pixels'])==row['raw_sha256']
                with zipfile.ZipFile(raw) as z:members.append({n.split('/',1)[1]:z.read(n) for n in z.namelist()})
            assert members[0]==members[1];different+=x['raw_file_sha256']!=y['raw_file_sha256']
        return different
    first=ck.load(baseline/'generation.pt','generation151-v1');assert first['settings']=={'algorithm':'full','steps':8,'seed':151,'limit':4,'selection':'single','time_shift':1.0,'threads':1};assert first['request_index']==4
    states['clean-full']=first;folders['clean-full']=baseline
    runs.append({'name':'clean-full','folder':str(baseline),'arm':'clean','algorithm':'full','selection':'single','seconds':None,'summary':json.loads((baseline/'summary.json').read_bytes()),'reused_existing_verified_run':True})
    for arm,algorithm in [('text','full'),('text','cached'),('clean','cached'),('noisy','full')]:states[arm+'-'+algorithm]=invoke(arm+'-'+algorithm,arm,algorithm)
    states['oracle']=invoke('oracle','clean','cached','oracle_chain',2);states['rollout']=invoke('rollout','clean','cached','rollout_chain',2)
    cache_comparison=[]
    for arm in ['text','clean']:
        a,b=states[arm+'-full'],states[arm+'-cached'];errors=[];png_equal=[]
        assert a['requests']==b['requests']
        for x,y in zip(a['completed'],b['completed']):
            assert x['noise_seed']==y['noise_seed'] and x['source_pixel_sha256']==y['source_pixel_sha256']
            error=float((x['raw']-y['raw']).abs().max());assert torch.allclose(x['raw'],y['raw'],atol=5e-6,rtol=5e-6);errors.append(error);png_equal.append((generation.pixels(x['raw'])==generation.pixels(y['raw'])).all().item())
        cache_comparison.append({'arm':arm,'max_raw_abs':max(errors),'raw_tolerance':5e-6,'PNG_equal':all(png_equal)})
    oracle_ids=[r['id'] for r in states['oracle']['completed']];roll=states['rollout']['completed'];assert oracle_ids==[roll[1]['id'],roll[3]['id']]
    for i in [1,3]:assert roll[i]['previous_id']==roll[i-1]['id'] and roll[i]['source_pixel_sha256']==image_digest(generation.pixels(roll[i-1]['raw']).tobytes())
    recovery=[];pending={}
    matrix=[('clean','cached','single',4,[0,1,7,9]),('noisy','full','single',4,[0,1,7,9]),('text','cached','single',4,[0,7]),('clean','full','single',4,[9]),('text','full','single',4,[1]),('clean','cached','rollout_chain',2,[9])]
    for arm,algorithm,selection,limit,stops in matrix:
        reference=states['rollout' if selection=='rollout_chain' else arm+'-'+algorithm]
        for stop in stops:
            name=f'{arm}-{algorithm}-{selection}-stop{stop}';part=invoke(name,arm,algorithm,selection,limit,['--stop-after',str(stop)]);pending[name]=part
            restored=invoke(name+'-resume',arm,algorithm,selection,limit,['--resume',str(folders[name]/'generation.pt')])
            assert restored['payload_sha256']==reference['payload_sha256'],name+' final payload mismatch'
            container_differences=compare_exports(folders[name+'-resume'],folders['rollout' if selection=='rollout_chain' else arm+'-'+algorithm])
            recovery.append({'arm':arm,'algorithm':algorithm,'selection':selection,'stop_after_steps':stop,'complete_payload_equal':True,'raw_tensor_and_PNG_exact':True,'export_metadata_equal_except_verified_container_hash':True,'container_hash_differences':container_differences,'final_sha256':restored['payload_sha256']})
    sample=pending['clean-cached-single-stop9'];teacher=ck.load(training_root/'clean-full/checkpoint.pt','training151-v1');s=sample['settings'];bad_results=[];validation_work={'replay_prefills':0}
    def setin(x,path,value):
        target=x
        for k in path[:-1]:target=target[k]
        target[path[-1]]=value
    first_param=next(iter(sample['model']))
    mutations={
        'missing_rng':lambda x:x.pop('rng'),
        'source_identity':lambda x:setin(x,['source_sha256'],'0'*64),
        'dataset_identity':lambda x:setin(x,['dataset_sha256'],'0'*64),
        'teacher_identity':lambda x:setin(x,['teacher_payload_sha256'],'0'*64),
        'changed_seed':lambda x:setin(x,['settings','seed'],152),
        'changed_steps':lambda x:setin(x,['settings','steps'],9),
        'reversed_grid':lambda x:setin(x,['time_grid'],x['time_grid'].flip(0)),
        'grid_dtype':lambda x:setin(x,['time_grid'],x['time_grid'].double()),
        'request_order':lambda x:x['requests'].reverse(),
        'completed_cursor':lambda x:setin(x,['request_index'],2),
        'completed_raw_hash':lambda x:setin(x,['completed',0,'raw_sha256'],'0'*64),
        'completed_source_hash':lambda x:setin(x,['completed',0,'source_pixel_sha256'],'0'*64),
        'completed_noise_seed':lambda x:setin(x,['completed',0,'noise_seed'],0),
        'clip_fraction':lambda x:setin(x,['completed',0,'clip_fraction'],-1),
        'active_id':lambda x:setin(x,['active','id'],x['completed'][0]['id']),
        'active_step_overflow':lambda x:setin(x,['active','step'],8),
        'active_source':lambda x:x['active']['source'].zero_(),
        'active_noise':lambda x:x['active']['epsilon'].zero_(),
        'active_noise_rng':lambda x:setin(x,['active','noise_generators','eta'],torch.zeros(3,dtype=torch.uint8)),
        'active_x_hash':lambda x:setin(x,['active','x_sha256'],'0'*64),
        'active_x_nonfinite':lambda x:x['active']['x'].fill_(float('nan')),
        'cache_checksum':lambda x:setin(x,['active','cache_sha256'],'0'*64),
        'cache_semantic_reseal':lambda x:(x['active']['cache']['layers'][0][0].zero_(),setin(x,['active','cache_sha256'],ck.identity(x['active']['cache']))),
        'cache_shape_reseal':lambda x:(x['active']['cache']['layers'].pop(),setin(x,['active','cache_sha256'],ck.identity(x['active']['cache']))),
        'total_steps':lambda x:setin(x,['total_steps'],10),
        'logical_counters':lambda x:setin(x,['counters','cached_forwards'],10),
        'global_rng_dtype':lambda x:setin(x,['rng','torch'],x['rng']['torch'].float()),
        'model_dtype':lambda x:setin(x,['model',first_param],x['model'][first_param].double()),
    }
    for label,mutate in mutations.items():
        bad=ck.clone(sample);mutate(bad)
        try:generation.validate_state(bad,d,teacher,s,validation_work)
        except (ValueError,RuntimeError,KeyError,TypeError) as e:bad_results.append({'case':label,'error':type(e).__name__,'message':str(e)})
        else:raise AssertionError(label)
    assert len(bad_results)==28
    try:generation.validate_settings(dict(s,algorithm='cached'),'noisy')
    except ValueError:bad_results.append({'case':'noisy_cache_mode','error':'ValueError'})
    else:raise AssertionError('noisy cache allowed')
    reads=0
    for run in runs:
        folder=folders[run['name']];events=json.loads((folder/'read-audit.json').read_bytes());reads+=len(events)
        assert all(e['allowed'] and not e['write'] and e['role'] in ['metadata','generate'] for e in events)
        assert all('/private/' not in e['path'] for e in events)
    rollout_reads=json.loads((folders['rollout']/'read-audit.json').read_bytes());pub={r['id']:r for r in d.public('generate')};forbidden={'data/'+pub[rid]['source'] for rid in oracle_ids}
    assert not any(e['path'] in forbidden for e in rollout_reads),'rollout read oracle intermediate source'
    physical={'full_forwards':0,'cached_forwards':0,'prefills':0,'replay_prefills':0}
    for run in runs:
        for k,v in run['summary']['physical_model_work'].items():physical[k]+=v
        physical['replay_prefills']+=run['summary']['postrun_validation_work']['replay_prefills']
    physical['replay_prefills']+=validation_work['replay_prefills']
    result={'passed':True,'cache_vs_full':cache_comparison,'paired_oracle_and_rollout_second_request_ids':oracle_ids,'actual_generated_first_outputs_used_for_second':True,'oracle_intermediate_files_not_read_by_rollout':True,'recovery_comparisons':recovery,'bad_state_rejections':bad_results,'bad_state_validation_work':validation_work,'physical_model_work':physical,'runs':runs,'actual_read_events':reads,'test_truth_opened':False,'optimizer_updates':0,'scope':'Real small neural Euler sampling after 6 training updates. Full/cached use tolerance. Same-algorithm resume requires exact full payload, raw tensors and PNGs; each container hash is independently verified and normalized ZIP member contents must match. PyTorch archive-root differences are retained. Reused jobs come only from a terminal parent and validated immutable outputs.'}
    (out/'result.json').write_bytes(canonical(result)+b'\n');print(json.dumps({'passed':True,'cache_vs_full':cache_comparison,'resume_cases':len(recovery),'bad_states':len(bad_results),'physical_model_work':physical,'read_events':reads},ensure_ascii=False))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--views',type=Path,required=True);ap.add_argument('--training-root',type=Path,required=True);ap.add_argument('--baseline-clean-full',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--reuse-root',type=Path);ap.add_argument('--reuse-parent-status',type=Path);a=ap.parse_args();main(a.data,a.views,a.training_root,a.baseline_clean_full,a.out,a.reuse_root,a.reuse_parent_status)
