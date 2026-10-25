"""Actual field/view producer and object-queue recovery, with retained fault copies."""
import argparse,copy,json,shutil
from pathlib import Path
import numpy as np
from star3d.io import load_json,write_json,digest
from star3d_run.artifacts import validate_progress
from star3d_run.workflow import run_child,evaluate
from star3d_run.report import aggregate

LAB=Path(__file__).resolve().parent

def main(output):
    out=Path(output).resolve()
    if out.exists():raise FileExistsError(out)
    out.mkdir(parents=True);checks=[];executions=[];counts={'encoder_calls':0,'query_calls':0}
    def check(name,value):
        assert value,name
        checks.append({'name':name,'passed':True})
    def reject(name,fn):
        try:fn()
        except (ValueError,FileNotFoundError,RuntimeError) as e:
            checks.append({'name':name,'passed':True,'error':str(e)});return
        raise AssertionError(name)
    data=LAB/'data-diagnostic-v1';manifest=load_json(data/'manifest.json')
    oid=next(x['object_id'] for x in manifest['objects'] if x['split']=='test')
    inp=data/'public'/oid/'L0';renamed=out/'renamed-public-input';shutil.copytree(inp,renamed)
    weights={k:LAB/'results'/v/'best-model.pt' for k,v in [('field','run-v2-shared-v1'),('views','run-v2-view-v1')]}
    def predict(kind,target,label,max_chunks=None,source=None):
        args=['predict','--input',source or inp,'--weights',weights[kind],'--output',target,'--resolution',16,'--chunk-size',1024]
        if max_chunks is not None:args+=['--max-chunks',max_chunks]
        r=run_child(args,out/(label+'.log'));executions.append({'label':label,**r})
        for k in counts:counts[k]+=r[k]
        return r
    def equal_arrays(a,b):
        sa=validate_progress(a,complete=True);sb=validate_progress(b,complete=True)
        assert sa['identity']==sb['identity']
        for x,y in zip(sa['chunks'],sb['chunks']):
            with np.load(a/x['path']) as u,np.load(b/y['path']) as v:
                assert u.files==v.files
                for key in u.files:assert np.array_equal(u[key],v[key]),key
        return True
    for kind in ['field','views']:
        full=out/(kind+'-continuous');part=out/(kind+'-resumed');ren=out/(kind+'-renamed')
        predict(kind,full,kind+'-continuous');predict(kind,part,kind+'-prefix',1)
        check(kind+'_prefix_is_incomplete',validate_progress(part)['status']=='interrupted')
        predict(kind,part,kind+'-suffix');check(kind+'_resume_arrays_bitwise',equal_arrays(full,part))
        r=predict(kind,part,kind+'-noop');check(kind+'_complete_noop',r['encoder_calls']==r['query_calls']==r['new_units']==0)
        predict(kind,ren,kind+'-renamed',source=renamed);check(kind+'_input_rename_arrays_bitwise',equal_arrays(full,ren))
        for fault in ['offset','duplicate','missing','reorder','status','checksum','range']:
            target=out/f'{kind}-bad-{fault}';shutil.copytree(full,target);state=load_json(target/'progress.json')
            if fault=='offset':state['next_offset']-=1
            elif fault=='duplicate':state['chunks'].append(copy.deepcopy(state['chunks'][-1]))
            elif fault=='missing':state['chunks'].pop(0)
            elif fault=='reorder':state['chunks'][0],state['chunks'][1]=state['chunks'][1],state['chunks'][0]
            elif fault=='status':state['status']='unknown'
            elif fault=='checksum':state['chunks'][0]['sha256']='0'*64
            else:
                row=state['chunks'][0];p=target/row['path']
                with np.load(p) as f:arrays={k:f[k] for k in f.files}
                arrays['material'][...,0]=2;np.savez_compressed(p,**arrays);row['sha256']=digest(p)
            write_json(target/'progress.json',state)
            reject(kind+'_reject_'+fault,lambda:validate_progress(target,complete=True))
        reject(kind+'_producer_rejects_completed_corruption',lambda:predict(kind,out/f'{kind}-bad-checksum',kind+'-bad-producer'))
    queue=out/'view-test-queue'
    a=evaluate(data,weights['views'],queue,'test',16,4096,max_objects=1)
    write_json(out/'queue-prefix-summary.json',a)
    check('queue_prefix_keeps_all_four_objects',not a['complete'] and a['total']==4 and a['missing_or_failed']==3)
    interrupted=queue/'object-0001/grade-000';interrupted.mkdir(parents=True)
    (interrupted/'INTERRUPTED-FIXTURE.txt').write_text('Simulated interrupted grader before COMPLETE; not model evidence.\n','utf8')
    b=evaluate(data,weights['views'],queue,'test',16,4096)
    write_json(out/'queue-suffix-summary.json',b)
    check('queue_resume_preserves_first_and_finishes',b['complete'] and b['runtime_errors']==0 and b['total']==4 and b['counts_this_process']['predict_processes']==6)
    check('incomplete_grade_attempt_retained',interrupted.exists() and (queue/'object-0001/grade-001/COMPLETE.json').exists())
    c=evaluate(data,weights['views'],queue,'test',16,4096)
    write_json(out/'queue-noop-summary.json',c)
    check('completed_queue_zero_child_work',all(x==0 for x in c['counts_this_process'].values()))
    replay=out/'queue-parent-crash-fixture';shutil.copytree(queue,replay);state=load_json(replay/'queue.json')
    state['completed']=[];state['next_index']=0;write_json(replay/'queue.json',state)
    d=evaluate(data,weights['views'],replay,'test',16,4096)
    write_json(out/'queue-reuse-summary.json',d)
    check('completed_grade_reused_after_parent_crash',d['runtime_errors']==0 and d['counts_this_process']=={'encoder_calls':0,'query_calls':0,'predict_processes':8,'grading_processes':0})
    check('replayed_records_unchanged',b['records']==d['records'])
    state=load_json(replay/'queue.json');state['next_index']=0;write_json(replay/'queue.json',state)
    reject('queue_cursor_corruption_rejected',lambda:evaluate(data,weights['views'],replay,'test',16,4096))
    seed_report=aggregate([b]);write_json(out/'actual-seed-summary.json',seed_report)
    check('actual_seed_summary_has_no_invented_seeds',not seed_report['complete'] and seed_report['missing_seeds']==[29,43] and seed_report['mean_rate'] is None)
    for r in [a,b,c,d]:
        for k in counts:counts[k]+=r['counts_this_process'][k]
    write_json(out/'checks.json',{'passed':True,'checks':checks,'producer_executions':executions,'counts':counts,'optimizer_updates':0,
        'faults':'Copied artifacts and simulated interruptions are explicit fixtures; scores use actual seed17 diagnostic weights.'})
    print(json.dumps({'passed':True,'checks':len(checks),'counts':counts}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);main(p.parse_args().output)
