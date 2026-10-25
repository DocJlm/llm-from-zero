"""Rebuild and exercise the documented CPU workflow in a new output directory."""
from pathlib import Path
import argparse,json,subprocess,sys,time
from protocol import new_dir,write_json,Store,parse_json,sha

ROOT=Path(__file__).resolve().parent
def workflow(output):
    out=new_dir(output).resolve();records=[]
    def run(label,script,args,expected=0):
        command=[sys.executable,'-B','-X','utf8',str(ROOT/script)]+[str(x) for x in args];start=time.perf_counter()
        with (out/(label+'.log')).open('xb') as log:process=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        record={'label':label,'command':command,'exit_code':process.returncode,'expected_exit_code':expected,'seconds':time.perf_counter()-start};records.append(record);write_json(out/(label+'.status.json'),record)
        print(label+' terminal '+str(process.returncode),flush=True)
        if process.returncode!=expected:raise RuntimeError('workflow command failed: '+label)
    data=out/'data';views=out/'views';runs=out/'runs';runs.mkdir()
    run('build-data','build-data.py',['--output',data]);master=Store(data)
    assert master.manifest['identity']==parse_json((ROOT/'runtime-contract.json').read_bytes())['master_identity']
    for name,spec in master.files.items():master.read(name,spec['role'])
    run('prepare-views','prepare-views.py',['--data',data,'--output',views,'--contract',out/'runtime-contract-rebuilt.json'])
    assert (out/'runtime-contract-rebuilt.json').read_bytes()==(ROOT/'runtime-contract.json').read_bytes()
    for arm in ('timed','pooled'):
        for suffix,limit,previous in [('cont-v2',6,None),('part-v2',2,None),('resume-v2',6,runs/(arm+'-part-v2')/'state.pt')]:
            args=['--views',views,'--output',runs/(arm+'-'+suffix),'--arm',arm,'--stop-after',limit]
            if previous:args+=['--resume',previous]
            run('train-'+arm+'-'+suffix,'train.py',args)
        for family in ('G','E'):
            run('sample-'+arm+'-'+family,'sample.py',['--view',views/('smoke'+family),'--key','smoke'+family,'--model',runs/(arm+'-cont-v2')/'state.pt','--output',runs/(arm+'-'+family+'-v2'),'--arm',arm])
        run('evaluate-'+arm,'evaluate.py',['--data',data,'--G',runs/(arm+'-G-v2'),'--E',runs/(arm+'-E-v2'),'--output',runs/(arm+'-scores-v2'),'--arm',arm])
    run('check-training','check-training.py',['--views',views,'--runs',runs,'--output',runs/'training-check-v1'])
    run('check-recovery','check-recovery.py',['--views',views,'--runs',runs,'--output',runs/'sampling-recovery-v1'])
    run('check-generation-state','check-generation-state.py',['--views',views,'--runs',runs,'--recovery',runs/'sampling-recovery-v1','--output',runs/'generation-state-check-v1'])
    run('verify-read-audits','verify-read-audits.py',['--views',views,'--runs',runs,'--output',runs/'read-audit-check-v1'])
    run('check-evaluation','check-evaluation.py',['--data',data,'--runs',runs,'--output',runs/'evaluation-check-v2'])
    run('overwrite-refusal','train.py',['--views',views,'--output',runs/'timed-cont-v2','--arm','timed','--stop-after',6],expected=1)
    checks={name:parse_json((runs/name/'results.json').read_bytes())['passed'] for name in ['training-check-v1','sampling-recovery-v1','generation-state-check-v1','read-audit-check-v1','evaluation-check-v2']};assert all(checks.values())
    metrics={arm:parse_json((runs/(arm+'-scores-v2')/'results.json').read_bytes())['overall'] for arm in ('timed','pooled')}
    summary={'passed':True,'commands':records,'terminal_commands':len(records),'expected_refusals':1,'rebuilt_master_identity':master.manifest['identity'],'rebuilt_data_files':len(master.files)+1,'rebuilt_view_contract_exact':True,'checks':checks,'main_metrics':metrics,'full_learning_completed':False,'maximum_training_steps':6,'GPU':False,'audio_listened':False}
    write_json(out/'workflow-result.json',summary);print(json.dumps({'passed':True,'commands':len(records),'main_requests':64,'maximum_training_steps':6}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();workflow(a.output)
