import argparse,copy,json,math,os,subprocess,sys
from pathlib import Path
import numpy as np
import torch
from doorway_world.io import read_json,write_json,digest
from doorway_run.common import LAB,plan,selected_run,writer_lock,process_identity
from doorway_run.workflow import command_stage,derive
from doorway_run.report import summarize,aggregate,reduced
from doorway_run.distributed_contract import execution,resume

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False);checks=[]
    def check(name,value):
        assert value,name
        checks.append(name)
    def rejects(name,fn,error=ValueError):
        try:fn()
        except error:checks.append(name);return
        raise AssertionError('Accepted '+name)
    plans={}
    for split,pairs in [('test',40),('OOD',64)]:
        for mode,factor in [('single',1),('dual',2)]:
            p,_=plan(LAB/'data-cpu-v1',split,mode);plans[split+'-'+mode]=p
            check('CPU plan '+split+' '+mode,p['layout_pairs']==pairs and p['worlds']==2*pairs and p['unique_input_hashes']==pairs*factor)
    write_json(out/'CPU-plans.json',plans)
    diag,rows=plan(LAB/'data-diagnostic-v1','test','single')
    selection,_=selected_run(LAB/'results/train-M-v1',diag['data_manifest_sha256'],'diagnostic')
    check('validation-selected step0 retained',selection['selected_step']==0 and not selection['full_learning_budget_completed'])
    rejects('unfinished training cannot enter test',lambda:selected_run(LAB/'results/half-M-v1',diag['data_manifest_sha256'],'diagnostic'))
    rejects('diagnostic weight cannot grade CPU cohort',lambda:selected_run(LAB/'results/train-M-v1',plans['test-single']['data_manifest_sha256'],'cpu-v1'))
    rejects('absent OOD cannot invent a cohort',lambda:plan(LAB/'data-diagnostic-v1','OOD','single'))
    # Pure report fixtures: these are not predictions, training seeds or model results.
    expected=[{'world':f'g{g}b{b}','group':f'g{g}','branch':b,'ood_factor':None} for g in range(2) for b in [0,1]]
    identity={'expected':expected,'selected':{**selection,'seed':17},'mode':'dual','split':'test','source':'fixture-only',
              'data_manifest_sha256':'fixture-only','branch_mode':'argmax','draw_index':None}
    records=[]
    for i,e in enumerate(expected):
        image={'rgb_MAE':0.,'Z_MAE_m':0.,'valid_coverage':1.,'ROI_rgb_MAE':0.,'ROI_Z_MAE_m':0.}
        score={'world':e['world'],'group':e['group'],'observation_mode':'dual','status':'scored','images':{'summary':{'seen':image,'novel':image}},
               'geometry_targets':{'F1':1.},'geometry_walls_separate':{'F1':1.},'joint_success':e['branch']==0,
               'branch':{'probability':.5,'truth':e['branch'],'Brier':.25,'BCE':math.log(2),'selected':0,'correct':e['branch']==0}}
        records.append(reduced(score,e,'M','dual'))
    report=summarize(identity,records);cal=report['calibration']
    check('paired bootstrap keeps both branches together',report['rates']['joint_success']['paired_layout_bootstrap_95']==[.5,.5])
    check('paired calibration exact theoretical baseline',cal['Brier_full_cohort']==.25 and cal['BCE_full_cohort']==math.log(2) and cal['argmax_accuracy_full_cohort']==.5 and cal['ECE_full_cohort']==0)
    check('empty bins not zero-error observations',sum(b['count'] for b in cal['bins'])==4 and sum(b['mean_probability'] is None for b in cal['bins'])==9)
    check('public 16 draws balance at one half',all(sum(r['branch']['sampled_branches'])==8 for r in report['records']))
    partial=summarize(identity,records[:1]);check('pending denominator retained and CI withheld',partial['expected_worlds']==4 and partial['pending_worlds']==3 and partial['rates']['joint_success']['rate']==.25 and partial['rates']['joint_success']['paired_layout_bootstrap_95'] is None)
    broken=copy.deepcopy(records);broken[0].update(status='runtime_failure',common_image_success=False,observed_constraint_success=False,joint_success=False,images={},branch=None,geometry_targets=None)
    failure=summarize(identity,broken);check('failed row remains full denominator',failure['failed_worlds']==1 and failure['rates']['joint_success']['rate']==.25 and failure['geometry_F1']['geometry_targets']['F1_full_cohort_mean'] is None and failure['calibration']['ECE_full_cohort'] is None)
    single=copy.deepcopy(identity);single['mode']='single'
    check('single has no full-hidden-truth joint rate',summarize(single,records)['rates']['joint_success']['rate'] is None)
    v=copy.deepcopy(identity);v['selected']['model']='V'
    vreport=summarize(v,[{**r,'branch':None,'geometry_targets':None,'geometry_walls_separate':None,'joint_success':None} for r in records])
    check('V missing geometry and joint are null',vreport['calibration'] is None and vreport['rates']['joint_success']['rate'] is None and vreport['geometry_F1']['geometry_targets']['F1_full_cohort_mean'] is None)
    rejects('duplicate world rejected',lambda:summarize(identity,records+[records[0]]))
    wrong=copy.deepcopy(records);wrong[0]['truth_branch']=1
    rejects('changed truth branch rejected',lambda:summarize(identity,wrong))
    agg=aggregate([report]);check('missing seeds keep mean and std null',agg['missing_seeds']==[29,43] and all(x['mean'] is None and x['sample_std'] is None for x in agg['across_seed_rates'].values()))
    rejects('duplicate seed rejected',lambda:aggregate([report,report]))
    three=[]
    for seed,rate in [(17,.25),(29,.5),(43,.75)]:
        s=copy.deepcopy(report);s['identity']['selected']['seed']=seed;s['rates']['joint_success']['rate']=rate;three.append(s)
    combined=aggregate(three);check('three-seed arithmetic fixture',combined['across_seed_rates']['joint_success']=={'mean':.5,'sample_std':.25})
    three[2]['complete']=False;check('unfinished third seed blocks mean',aggregate(three)['across_seed_rates']['joint_success']['mean'] is None)
    write_json(out/'report-fixtures.json',{'scope':'synthetic arithmetic fixtures, not trained-model evidence','base':report,'partial':partial,'failed':failure,'V':vreport,'three_seed_arithmetic':combined})
    contracts=[];backwards=0
    for profile in ['cpu-v1','gpu-scaled-v1']:
        for size in [1,2,4,8]:
            for precision in ['fp32','bf16']:
                c=execution(profile,size,precision=precision);contracts.append(c)
                ids=[i for rank in c['ranks'] for i in rank['global_group_indices']]
                check('complete group partition '+profile+str(size)+precision,ids==list(range(c['global_groups'])) and all(sum(not m['no_sync'] for m in r['microbatches'])==1 for r in c['ranks']))
    # Real CPU scalar autograd, simulating DDP's rank average. No neural network or optimizer.
    for size in [1,2,4,8]:
        c=execution('cpu-v1',size,micro_groups=1);grads=[]
        for rank in c['ranks']:
            x=torch.tensor(2.,dtype=torch.float64,requires_grad=True)
            for micro in rank['microbatches']:
                targets=torch.tensor([2*g+b for g in micro['groups'] for b in [0,1]],dtype=torch.float64)
                ((x-targets).square().sum()*micro['loss_sum_scale']).backward();backwards+=1
            grads.append(float(x.grad))
        check('global denominator gradient equivalence '+str(size),abs(sum(grads)/size-2*(2-7.5))<1e-12)
    rejects('diagnostic pair cannot split over eight ranks',lambda:execution('diagnostic',8))
    saved={'profile':'cpu-v1','model':'M','seed':17,'precision':'fp32','global_worlds':16,'data_sha256':'d','source_sha256':'s','config_sha256':'c','world_size':2,
           'update':100,'model_state':{},'optimizer_state':{},'scheduler_state':{},'scaler_state':None,'CPU_RNG':{},'CUDA_RNG_by_rank':[{},{}],'global_schedule_cursor':100,'best_validation':{}}
    check('same-precision resume contract',resume(saved,saved)['identity_compatible'])
    rejects('precision migration not silent resume',lambda:resume(saved,{**saved,'precision':'bf16'}))
    rejects('rank change requires equivalence experiment',lambda:resume(saved,{**saved,'world_size':4}))
    check('rank-change does not claim numerical validation',resume(saved,{**saved,'world_size':4},True)['executed_runtime_validation'] is False)
    write_json(out/'distributed-contracts.json',{'contracts':contracts,'CPU_scalar_autograd_calls':backwards,'neural_calls':0,'optimizer_updates':0,'actual_DDP_or_BF16_runs':0})
    # OS liveness and lock checks use one actual owned helper, no assumed stale-lock recovery.
    lockdir=out/'lock-fixture';code='import os,json; from pathlib import Path; from doorway_run.common import writer_lock,process_identity;\nwith writer_lock(Path('+repr(str(lockdir.resolve()))+')):\n print(json.dumps(process_identity(os.getpid())),flush=True); input()'
    helper=subprocess.Popen([sys.executable,'-B','-X','utf8','-c',code],cwd=LAB,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    try:
        live=json.loads(helper.stdout.readline());check('actual worker identified by OS',live is not None and process_identity(live['pid'])==live)
        def acquire():
            with writer_lock(lockdir):pass
        rejects('concurrent queue writer rejected',acquire,RuntimeError)
        pending=out/'pending-stage';(pending/'attempt-0000').mkdir(parents=True)
        write_json(pending/'attempt-0000/process.json',live)
        rejects('live prior stage is not restarted',lambda:command_stage(pending,{'fixture':1},lambda p:['-c','print("{}")']),RuntimeError)
    finally:helper.stdin.write('\n');helper.stdin.flush();helper.wait(timeout=15)
    check('actual worker observed terminal',process_identity(live['pid']) is None)
    with writer_lock(lockdir):checks.append('OS lock released after termination')
    stage=command_stage(pending,{'fixture':1},lambda p:['-c','print("{}")'])
    check('terminal incomplete attempt retained before new attempt',stage[0].name=='attempt-0001' and (pending/'attempt-0000/process.json').exists())
    check('completed stage reused',command_stage(pending,{'fixture':1},lambda p:['-c','raise Exception()'])[2] is False)
    receipt=(stage[0]/'COMPLETE.json').read_bytes();(out/'recovery-COMPLETE.json').write_bytes(receipt)
    # Remove only this named test receipt to simulate a lost parent commit after worker terminal.
    (stage[0]/'COMPLETE.json').unlink()
    recovered=command_stage(pending,{'fixture':1},lambda p:['-c','raise Exception()'])
    check('worker terminal recovered without duplicate execution',not recovered[2] and (stage[0]/'COMPLETE.json').read_bytes()==receipt)
    bad=out/'failed-stage';failed=command_stage(bad,{'fixture':2},lambda p:['-c','raise SystemExit(7)'])
    check('failed child terminal exit retained',failed[1]['exit_code']==7 and failed[1]['status']=='failed')
    check('failed stage not silently retried',command_stage(bad,{'fixture':2},lambda p:['-c','print("{}")'])[2] is False)
    (stage[0]/'unexpected.txt').write_text('fixture corruption','utf8')
    rejects('cache extra file rejected',lambda:command_stage(pending,{'fixture':1},lambda p:['-c','print("{}")']))
    result={'passed':True,'checks':checks,'count':len(checks),'CPU_scalar_autograd_calls':backwards,'neural_forwards':0,'optimizer_updates':0,
            'quality_scope':'protocol/arithmetic/process fixtures only; CPU full-data plans not model evaluations'}
    write_json(out/'checks.json',result);print(json.dumps(result))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();main(a.out)
