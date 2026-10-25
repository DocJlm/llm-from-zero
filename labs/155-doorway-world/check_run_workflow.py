import argparse,json,subprocess,sys
from pathlib import Path
from doorway_world.io import read_json,write_json,digest
from doorway_run.common import LAB
from doorway_run.report import aggregate

def main(out):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False);workspace=out/'workspace';calls=[];summaries=[]
    def run(model,mode,label,limit=None,sample=None):
        args=[sys.executable,'-B','-X','utf8',str(LAB/'run_cli.py'),'evaluate','--data',str(LAB/'data-diagnostic-v1'),
              '--run',str(LAB/f'results/train-{model}-v1'),'--out',str(workspace),'--mode',mode]
        if limit is not None:args+=['--max-worlds',str(limit)]
        if sample is not None:args+=['--branch-mode','sample','--draw-index',str(sample)]
        with (out/(label+'.log')).open('xb') as log:r=subprocess.run(args,cwd=LAB,stdout=log,stderr=subprocess.STDOUT)
        write_json(out/(label+'.status.json'),{'exit_code':r.returncode,'arguments':args})
        assert r.returncode==0,label
        receipt=json.loads((out/(label+'.log')).read_text('utf8').splitlines()[-1]);calls.append({'label':label,**receipt})
        print(label+' '+json.dumps(receipt['counts_this_process']),flush=True)
        return receipt
    first=run('M','single','M-single-first',1)
    assert not first['complete'] and first['completed_worlds']==1 and first['counts_this_process']['neural_encoder_calls']==1
    queue=workspace/first['queue'];initial=read_json(queue/'queue.json')
    write_json(out/'recovery-fixture-before.json',initial)
    # Deliberately simulate loss of the last cursor commit after completed stage receipts.
    # This is an orchestration fixture, not a claimed natural machine crash.
    write_json(queue/'queue.json',{**initial,'completed':[]})
    again=run('M','single','M-single-recovered')
    assert again['complete'] and again['counts_this_process']['neural_encoder_calls']==0 and again['counts_this_process']['triangle_render_calls']==0
    assert read_json(queue/'queue.json')['completed'][0]==initial['completed'][0]
    summaries.append(read_json(workspace/again['summary']))
    for model,mode in [('M','dual'),('S','single'),('V','single'),('V','dual')]:
        receipt=run(model,mode,model+'-'+mode)
        assert receipt['complete'] and receipt['failed_worlds']==0
        summaries.append(read_json(workspace/receipt['summary']))
    # Completed evaluation of the same selected hash reuses the existing queue, even in a new process.
    for model,mode in [('M','single'),('M','dual'),('S','single'),('V','single'),('V','dual')]:
        receipt=run(model,mode,model+'-'+mode+'-repeat')
        assert receipt['worlds_this_process']==0 and all(v==0 for v in receipt['counts_this_process'].values())
    sample=run('M','single','M-sample0',sample=0)
    assert sample['counts_this_process']['neural_encoder_calls']==0 and sample['complete']
    sampled=read_json(workspace/sample['summary']);assert len({r['branch']['selected'] for r in sampled['records']})==1
    for summary in summaries:
        ident=summary['identity'];model=ident['selected']['model'];mode=ident['mode']
        if mode=='single':
            refs=[next(r for r in row['stage_refs'] if r['identity']['stage']=='prediction')['path'] for row in summary['records']]
            assert refs[0]==refs[1]
            assert summary['rates']['joint_success']['rate'] is None
        if model=='V':assert summary['geometry_F1']['geometry_targets']['F1_full_cohort_mean'] is None and summary['calibration'] is None
        combined=aggregate([summary]);assert combined['missing_seeds']==[29,43]
        write_json(out/f'{model}-{mode}-seeds.json',combined)
    # Compare real queued argmax predictions with the already accepted independent asset batch.
    md=next(s for s in summaries if s['identity']['selected']['model']=='M' and s['identity']['mode']=='dual')
    for i,row in enumerate(md['records']):
        prior=read_json(LAB/f'results/asset-controls-v1/scores/M_dual{i}-truth{i}.json')
        assert row['geometry_targets']==prior['geometry_targets'] and row['images']==prior['images']['summary'] and row['joint_success']==prior['joint_success']
    totals={k:sum(c['counts_this_process'][k] for c in calls) for k in calls[0]['counts_this_process']}
    result={'passed':True,'calls':calls,'totals':totals,'actual_diagnostic_configurations':5,'worlds':10,'extra_sample_worlds':2,
            'layout_pairs':1,'M_dual_joint_success':md['rates']['joint_success'],'same_argmax_asset_metrics_as_previous_batch':True,
            'completed_queues_not_rerun':True,'cursor_recovery_reused_completed_stages':True,'all_single_inputs_reused_for_two_truths':True,
            'full_CPU_test_OOD_evaluations':0,'complete_training_runs':0,'optimizer_updates':0,'GPU_runs':0}
    write_json(out/'checks.json',result);print(json.dumps({'passed':True,'totals':totals,'M_dual_joint_success':result['M_dual_joint_success']}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();main(a.out)
