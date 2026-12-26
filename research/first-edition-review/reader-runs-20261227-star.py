"""Lab154. Read a diagnostic checkpoint, resume at update 3, split evaluation after one object."""
from pathlib import Path
import json
import sys
from reader_copies import run, invoke, read, stable, checksum,environment,save,ROOT


def check(i,root,log):
    name='154-star-surface'
    work=root/name
    script='run_cli.py'
    assert (work/script).is_file() and not (root/'labs'/name/script).exists()
    guide=(work/'RUN_GUIDE.md').read_text('utf8')
    page=(ROOT/'docs/zh-cn/labs/star-surface.md').read_text('utf8')
    assert 'python -B labs/154-star-surface/run_cli.py train' in guide
    config=read(work/'configs/run-v2-diagnostic-shared.json')
    assert (config['updates'],config['global_batch'],config['world_size'],config['device'])==(6,2,1,'cpu')
    def step(cmd):
        assert 'python -B '+cmd+'\n' in page
        return invoke(work,cmd,log)[0]
    train='run_cli.py train --data data-diagnostic-v1 --config configs/run-v2-diagnostic-shared.json'
    step(train+' --output my-shared')
    checkpoint=work/'my-shared/checkpoint-000003.pt'
    assert checksum(checkpoint)==Path(str(checkpoint)+'.sha256').read_text().strip()
    step(train+' --resume my-shared/checkpoint-000003.pt --output my-resumed')
    step('check_run_recovery.py --first my-shared --second my-resumed --output my-recovery.json')
    recovery=read(work/'my-recovery.json')
    assert recovery['passed'] and recovery['steps_compared']==[4,5,6] and recovery['tensor_leaves']==111
    lengths=[len((work/folder/'rank-0-steps.jsonl').read_text().splitlines()) for folder in ('my-shared','my-resumed')]
    assert lengths==[6,3]
    test='run_cli.py evaluate --data data-diagnostic-v1 --weights my-shared/best-model.pt --split test --resolution 16'
    first=step(test+' --max-objects 1 --output my-test')
    folder=work/'my-test'
    before={p.relative_to(folder).as_posix():checksum(p) for p in folder.rglob('*') if p.is_file()}
    partial=read(folder/'summary.json')
    queue1=read(folder/'queue.json')
    assert json.loads(first)==partial and queue1['next_index']==1
    assert partial['total']==4 and not partial['complete'] and partial['runtime_errors']==0
    assert [x['status'] for x in partial['records']]==['no_surface']+['missing']*3
    assert all(x['included_in_denominator'] for x in partial['records'])
    _,err=invoke(work,test.replace('--resolution 16','--resolution 32')+' --output my-test',log,expected=1)
    assert 'ValueError: Queue identity changed' in err
    assert before=={p.relative_to(folder).as_posix():checksum(p) for p in folder.rglob('*') if p.is_file()}
    second=step(test+' --output my-test')
    after={p.relative_to(folder).as_posix():checksum(p) for p in folder.rglob('*') if p.is_file()}
    final=read(folder/'summary.json')
    queue2=read(folder/'queue.json')
    assert json.loads(second)==final and queue2['next_index']==4
    assert queue1['identity']==queue2['identity'] and queue2['completed'][:1]==queue1['completed']
    assert partial['records'][0]==final['records'][0]
    assert all(after[k]==v for k,v in before.items() if k not in ('queue.json','summary.json'))
    assert final['total']==4 and final['complete'] and final['runtime_errors']==0
    assert all(x['included_in_denominator'] and x['status']=='no_surface' for x in final['records'])
    for k,s in [(1,partial),(3,final)]:
        assert s['counts_this_process']['predict_processes']==2*k
        assert s['counts_this_process']['grading_processes']==k
        assert s['successes']==0 and s['material_error_observed_count']==0
        assert s['material_error_observed_mean'] is None
    selection=read(work/'my-shared/selection.json')
    assert selection['step']==3 and selection['parameter_sha256']==final['parameter_sha256']
    print('objects',queue1['next_index'],queue2['next_index'],'previous files',len(before)-2,'selection',selection['step'])
    return dict(recovery=recovery,updates=lengths,selected=selection,config=config,
                fileCounts=[len(before),len(after)],retained=len(before)-2,refusedResolution=32,
                queueIdentity=stable(queue2['identity']),partial=partial,final=final)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    record=run(Path(sys.argv[1]).resolve(strict=True),20,check)
    save(Path(sys.argv[2]).resolve(strict=True)/'20.json',
         dict(environment=environment(),driver=checksum(Path(__file__)),row=20,record=record))
