"""Six predeclared B checks, including three real bounded optimizer calls."""
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
import argparse
import copy
import hashlib
import json
import sys
import traceback
import numpy as np
import torch
import b_flow_experiment_v1 as b

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def identity(path):
    data=path.read_bytes();return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())


def equal_state(a,c):
    if isinstance(a,torch.Tensor):assert torch.equal(a,c)
    elif isinstance(a,dict):
        assert a.keys()==c.keys()
        for k in a:equal_state(a[k],c[k])
    elif isinstance(a,(list,tuple)):
        assert len(a)==len(c)
        for x,y in zip(a,c):equal_state(x,y)
    else:assert a==c


def reject(call,kind=ValueError):
    try:call()
    except kind as exc:return dict(type=type(exc).__name__,message=str(exc))
    raise AssertionError('Expected rejection')


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True)
    out=ap.parse_args().output.resolve()
    if out.exists():ap.error('Use a new directory to preserve evidence')
    out.mkdir(parents=True);torch.set_num_threads(1)
    report=dict(started_at=datetime.now(timezone.utc).isoformat(),checks=[],failure=None,
        inputs=[identity(HERE/name) for name in ['B_EXPERIMENT_DESIGN_V1.md','b-experiment-v1.json','b_flow_experiment_v1.py','b_design_probe_v1.py']],
        optimizer_calls=0,full_training_run=False,pretrained_weights=False,GPU_used=False,
        runtime=dict(python=sys.version,torch=str(torch.__version__),numpy=np.__version__,threads=1))
    saved={}
    try:
        cfg,data_cfg,rows=b.setup();report['dataset']=identity(HERE/cfg['dataset'])
        def b01():
            first,target,motion=b.batch(rows[:2],data_cfg,'cpu')
            tau=torch.tensor([.25,.75]);flags=torch.ones(2,2)
            separate=b.make_model(cfg,'independent',11);coupled=b.make_model(cfg,'coupled',11)
            with torch.no_grad():
                a=separate(target,tau,first,motion,flags);c=coupled(target,tau,first,motion,flags)
                assert torch.equal(a,c) and tuple(a.shape)==(2,8,3,64,64) and torch.isfinite(a).all()
                altered=target.clone();altered[:,3]+=1
                d=separate(altered,tau,first,motion,flags);assert torch.equal(a[:,4],d[:,4])
                for block in coupled.blocks:block.temporal.weight.fill_(.1)
                c=coupled(target,tau,first,motion,flags);d=coupled(altered,tau,first,motion,flags)
                delta=float((c[:,4]-d[:,4]).abs().max());assert delta>1e-6
            counts={name:sum(p.numel() for p in model.parameters()) for name,model in [('independent',separate),('coupled',coupled)]}
            assert counts['coupled']-counts['independent']==4*32*3
            return dict(shape=list(a.shape),parameters=counts,common_initial_function_equal=True,
                        independent_other_frame_exact=True,coupled_other_frame_delta=delta,dependency_perturbation='all temporal weights .1 only in this check')
        def b02():
            first,target,motion=b.batch(rows[:2],data_cfg,'cpu')
            noise=torch.randn(target.shape,generator=torch.Generator().manual_seed(3));velocity=target-noise
            result=b.euler(lambda *args:velocity,noise,first,motion,torch.ones(2,2),32)
            error=float((result-target).abs().max());assert error<5e-6
            return dict(steps=32,max_abs_error=error,scope='constant analytical velocity, no trained predictor')
        def b03():
            model=b.make_model(cfg,'coupled',11);optimizer=b.optimizer_for(model,cfg);generator=torch.Generator().manual_seed(200011)
            values1=b.update(model,optimizer,b.train_rows(rows,0,11,cfg),data_cfg,cfg,generator,2,'cpu');report['optimizer_calls']+=1
            path=out/'after-step1.pt';record=b.save_state(path,model,optimizer,generator,1,11,'coupled',cfg);saved['path']=path
            values2=b.update(model,optimizer,b.train_rows(rows,1,11,cfg),data_cfg,cfg,generator,2,'cpu');report['optimizer_calls']+=1
            expected_model=copy.deepcopy(model.state_dict());expected_optimizer=copy.deepcopy(optimizer.state_dict());expected_rng=generator.get_state().clone()
            state=b.read_state(path,cfg);resumed,opt,rng=b.restore(state,cfg,'cpu')
            repeated=b.update(resumed,opt,b.train_rows(rows,state['step'],11,cfg),data_cfg,cfg,rng,2,'cpu');report['optimizer_calls']+=1
            equal_state(expected_model,resumed.state_dict());equal_state(expected_optimizer,opt.state_dict());equal_state(expected_rng,rng.get_state());equal_state(values2,repeated)
            return dict(step1=values1,step2_continuous=values2,step2_from_disk=repeated,checkpoint=record,
                        model_optimizer_generator_bitwise_equal=True,effective_batch=8,micro_batch=2,complete_optimizer_calls=3)
        def b04():
            outputs=[]
            for speed in [1,2,3]:
                row=next(r for r in rows if r['speed_pixels_per_frame']==speed)
                truth=b.pixel_clip(row,data_cfg);copy_frames=np.repeat(truth[:1],9,axis=0)
                reverse=np.stack([np.frombuffer(b.material.frame_bytes(data_cfg,2*row['positions'][0][0]-x,y,data_cfg['colors'][row['color']]),dtype=np.uint8).reshape(64,64,3) for x,y in row['positions']])
                background=np.broadcast_to(np.array(data_cfg['background'],dtype=np.uint8),truth.shape).copy();background[0]=truth[0]
                scores={key:b.measure(value,row,data_cfg) for key,value in [('target',truth),('copy',copy_frames),('reverse',reverse),('background',background)]}
                assert scores['target']['task_success'] and scores['target']['velocity_error']==0
                assert scores['copy']['horizontal_mae']==4.5*speed and not scores['copy']['direction_correct']
                assert scores['reverse']['horizontal_mae']==9*speed and not scores['reverse']['direction_correct']
                assert scores['background']['valid_future_frames']==0 and scores['background']['horizontal_mae'] is None
                summary=b.summarize([dict(status='ok',metrics=scores['target']),dict(status='ok',metrics=scores['background']),dict(status='failed')])
                assert summary['requested']==3 and summary['success_rate']==1/3 and summary['valid_frame_coverage']==1/3
                outputs.append(dict(speed=speed,copy_future_mae=scores['copy']['horizontal_mae'],reverse_future_mae=scores['reverse']['horizontal_mae'],target_success=True,background_coverage=0,summary=summary))
            return dict(cases=outputs,learned_outputs=False)
        def b05():
            model=b.make_model(cfg,'coupled',11)
            row=rows[0];pixels,metadata=b.generate(model,row,data_cfg,101,2)
            assert pixels.shape==(9,64,64,3) and pixels.dtype==np.uint8
            path=out/'untrained-two-step.npy'
            with path.open('xb') as f:np.save(f,pixels,allow_pickle=False)
            decoded=np.load(path,allow_pickle=False);assert np.array_equal(pixels,decoded)
            assert np.array_equal(pixels[0],b.pixel_clip(row,data_cfg)[0])
            return dict(shape=list(pixels.shape),first_frame_exact=True,file=identity(path),metadata=metadata,
                        trained=False,quality_claimed=False,full_32step_sampling_run=False)
        def b06():
            if 'path' not in saved:raise RuntimeError('B03 must provide checkpoint evidence')
            with patch.object(b,'digest',return_value='invalid'):
                dataset_error=reject(b.setup)
            damaged=out/'deliberately-invalid.pt';damaged.write_bytes(b'invalid checkpoint bytes')
            damaged.with_suffix('.pt.sha256').write_text('0'*64+'\n',encoding='ascii')
            hash_error=reject(lambda:b.read_state(damaged,cfg))
            altered=out/'deliberately-wrong-protocol.pt'
            state=b.read_state(saved['path'],cfg);state['version']='deliberately-wrong-version'
            torch.save(state,altered);altered.with_suffix('.pt.sha256').write_text(b.digest(altered)+'\n',encoding='ascii')
            protocol_error=reject(lambda:b.read_state(altered,cfg))
            model=b.make_model(cfg,'coupled',11);optimizer=b.optimizer_for(model,cfg)
            duplicate=reject(lambda:b.save_state(saved['path'],model,optimizer,torch.Generator(),0,11,'coupled',cfg),FileExistsError)
            return dict(dataset=dataset_error,checkpoint_hash=hash_error,checkpoint_protocol=protocol_error,overwrite=duplicate)
        for index,case in enumerate([b01,b02,b03,b04,b05,b06],1):
            record=dict(id=f'B{index:02d}',passed=False)
            try:record['result']=case();record['passed']=True
            except Exception:record['error']=traceback.format_exc()
            report['checks'].append(record)
    except Exception:report['failure']=traceback.format_exc()
    report['passed']=report['failure'] is None and len(report['checks'])==6 and all(r['passed'] for r in report['checks'])
    report['outputs']=[identity(p) for p in sorted(out.iterdir()) if p.is_file()]
    report['finished_at']=datetime.now(timezone.utc).isoformat();b.write_json(out/'report.json',report)
    print(json.dumps(dict(passed=report['passed'],optimizer_calls=report['optimizer_calls'],checks=[dict(id=r['id'],passed=r['passed']) for r in report['checks']],output=str(out))))
    if not report['passed']:raise SystemExit(1)


if __name__=='__main__':main()
