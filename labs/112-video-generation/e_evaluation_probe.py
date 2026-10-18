"""Bounded CPU checks of metric algebra and selected unmodified VBench definitions."""
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import argparse
import ast
import hashlib
import json
import logging
import math
import sys
import traceback
import warnings
import e_evaluation_interfaces_v1 as reader

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def identity(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    out = parser.parse_args().output.resolve()
    if out.exists(): parser.error('Choose a new output directory; keep first-run evidence')
    out.mkdir(parents=True)
    inputs = json.loads((HERE/'e-inputs-v1.json').read_bytes())
    report = dict(started_at=datetime.now(timezone.utc).isoformat(), command=sys.argv,
                  inputs=[identity(HERE/p) for p in ['E_EVALUATION_SPEC_V1.md', 'e-inputs-v1.json',
                          'e_evaluation_probe.py', 'e_evaluation_interfaces_v1.py']],
                  source_commit=inputs['source_commit'], nodes=[], source_files=[], checks=[],
                  weights_loaded=False, real_videos_evaluated=0, full_metric_pipeline_run=False,
                  GPU_used=False, distributed_backend_initialized=False, training_updates=0,
                  prior_checks_rerun=False, failure=None)
    try:
        import numpy as np
        import torch
        import cv2
        torch.set_num_threads(1)
        report['runtime'] = dict(python=sys.version, numpy=np.__version__, torch=torch.__version__,
                                 opencv=cv2.__version__, device='cpu', threads=1)
        manifest = json.loads((ROOT/'research/manifests/multimodal-video-evaluation-code-v1.json').read_bytes())
        assert manifest['repositories']['vbench-code']['commit'] == inputs['source_commit']
        sources = {r['source_path']: r for r in manifest['files'] if r['repository']=='vbench-code'}
        used = set()

        def load(file, names, env, owner=None, constants=False):
            row = sources[file]; path = ROOT/row['path']; actual = identity(path)
            assert all(actual[k] == row[k] for k in ['path','bytes','sha256'])
            if file not in used: report['source_files'].append(actual); used.add(file)
            source = path.read_text(encoding='utf8'); tree = ast.parse(source)
            pool = tree.body if owner is None else next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name==owner).body
            if constants:
                nodes = [n for n in pool if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in names for t in n.targets)]
                found = {t.id for n in nodes for t in n.targets if isinstance(t,ast.Name)}
            else:
                nodes = [n for n in pool if isinstance(n,ast.FunctionDef) and n.name in names]
                found = {n.name for n in nodes}
            assert found == set(names)
            for node in nodes:
                report['nodes'].append(dict(file=file, owner=owner, start=node.lineno,end=node.end_lineno,
                    name=(node.targets[0].id if constants else node.name),
                    sha256=hashlib.sha256(ast.get_source_segment(source,node).encode()).hexdigest()))
            exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),env)

        def close(value, expected):
            assert math.isclose(value,expected,rel_tol=1e-9,abs_tol=1e-9),(value,expected)

        def rejected(call, exception=ValueError):
            try: call()
            except exception as exc: return dict(type=type(exc).__name__,message=str(exc))
            raise AssertionError('Expected rejection')

        def e01():
            scalar = reader.gaussian_squared_w2([0],[[1]],[1],[[4]])
            noncommuting = reader.gaussian_squared_w2([0,0],[[4,0],[0,1]],[0,0],[[2,1],[1,2]])
            close(scalar,2); close(noncommuting,9-2*math.sqrt(10+4*math.sqrt(3)))
            a=reader.population_moments([[-1],[-1],[1],[1]])
            b=reader.population_moments([[-math.sqrt(2)],[0],[0],[math.sqrt(2)]])
            same_moments=reader.gaussian_squared_w2(*a,*b); close(same_moments,0)
            bad = rejected(lambda:reader.psd_sqrt([[1,2],[2,1]]))
            return dict(scalar=scalar,noncommuting=noncommuting,different_distributions_same_moments=same_moments,
                        ddof=0,negative_eigenvalue_rejected=bad)

        def e02():
            ref=np.array([[-1.],[1.]]); gen=ref[::-1]
            pooled=reader.gaussian_squared_w2(*reader.population_moments(ref),*reader.population_moments(gen))
            batches=[reader.gaussian_squared_w2(*reader.population_moments(ref[i:i+1]),
                        *reader.population_moments(gen[i:i+1])) for i in range(2)]
            close(pooled,0);close(float(np.mean(batches)),4)
            return dict(pooled=pooled,one_element_population_batches=batches,mean_batch=4,
                        conditional_squared_error=4,scope='finite scalar counterexample, not I3D features')

        def e03():
            frames={k:[np.full((2,2,3),v,dtype=np.uint8) for v in values] for k,values in
                    {'static':[0,0,0],'flashes':inputs['flicker_levels'],'single':[0]}.items()}
            env=dict(np=np,cv2=cv2,get_frames=lambda p:frames[p])
            load('vbench/temporal_flickering.py',['mae_seq','calculate_mae','cal_score'],env)
            static=env['cal_score']('static');flashes=env['cal_score']('flashes')
            close(static,1);close(flashes,0)
            with warnings.catch_warnings(record=True) as captured:
                warnings.simplefilter('always'); single=env['cal_score']('single')
            assert math.isnan(single) and captured
            return dict(static=static,flashes=flashes,single_frame='NaN',warnings=[str(w.message) for w in captured],
                        reader_rejection=rejected(lambda:reader.video_preflight(1,8,['a'],['a'])))

        def e04():
            env=dict(np=np)
            load('vbench/dynamic_degree.py',['get_score','set_params','check_move'],env,owner='DynamicDegree')
            obj=SimpleNamespace();image=torch.zeros(1,3,20,20);flow=torch.zeros(1,2,20,20)
            flow[0,0,0,:]=10
            top=env['get_score'](obj,image,flow);close(top,10)
            env['set_params'](obj,torch.zeros(1,3,256,256),16)
            params=dict(obj.params)
            results=[env['check_move'](obj,seq) for seq in [[6]*15,[7]*3+[0]*12,[7]*4+[0]*11]]
            assert results==[False,False,True]
            env['set_params'](obj,torch.zeros(1,3,256,256),2)
            short=env['check_move'](obj,[0]);assert short is True
            return dict(top5_percent_mean=top,params_T16=params,threshold_cases=results,
                        params_T2=obj.params,zero_flow_T2_classified_moving=short,RAFT_called=False)

        def e05():
            features={'a':torch.tensor([[1.,0.],[1.,0.]]),
                      'b':torch.tensor([[1.,0.],[0.,1.],[1.,0.],[0.,1.]]),
                      'negative':torch.tensor([[1.,0.],[-1.,0.]])}
            env=dict(torch=torch,F=torch.nn.functional,tqdm=lambda xs,**kw:xs,get_rank=lambda:0,
                     dino_transform=lambda size:lambda x:x,load_video=lambda name:features[name],
                     logger=logging.getLogger('E05'),load_dimension_info=lambda *a,**k:(['a','b'],None),
                     distribute_list_to_rank=lambda xs:xs,get_world_size=lambda:2,gather_list_of_dict=lambda xs:xs)
            load('vbench/subject_consistency.py',['subject_consistency','compute_subject_consistency'],env)
            model=torch.nn.Identity();weighted,records=env['subject_consistency'](model,['a','b'],'cpu',False)
            close(weighted,3/8);close(records[0]['video_results'],1);close(records[1]['video_results'],1/6)
            with patch.object(torch.hub,'load',return_value=model):
                distributed, gathered=env['compute_subject_consistency']('unused','cpu',{'read_frame':False})
            close(distributed,7/12)
            negative,_=env['subject_consistency'](model,['negative'],'cpu',False);close(negative,0)
            return dict(single_process_weighted=weighted,simulated_gather_mean=distributed,per_video=records,
                        negative_cosine_clipped=negative,real_distributed_run=False,feature_model='identity')

        def e06():
            labels=[[['red ball','ball']],[['blue ball','ball']]]+[[['','']]]*6
            empty=[[['','']]]*8
            env=dict(np=np,tqdm=lambda xs,**kw:xs,get_rank=lambda:0,
                     load_video=lambda p,**kw:np.full((8,2,2,3),0 if p=='partial' else 1,dtype=np.uint8),
                     get_dect_from_grit=lambda model,arr:labels if arr[0,0,0,0]==0 else empty)
            load('vbench/color.py',['check_generate','color'],env)
            eligible,success=env['check_generate']('red','ball',labels);assert (eligible,success)==(2,1)
            info=dict(auxiliary_info={'color':'red'},prompt='a red ball',video_list=['partial','empty'])
            score,records=env['color'](None,[info],'cpu');close(score,.5);assert len(records)==1
            failure=rejected(lambda:env['color'](None,[dict(info,video_list=['empty'])],'cpu'),ZeroDivisionError)
            return dict(eligible_frames=eligible,successful_frames=success,total_frames=8,conditional_score=score,
                        coverage=.25,all_frame_success=.125,requested_videos=2,retained_videos=1,
                        all_ineligible_exception=failure,detector_called=False)

        def e07():
            env={}
            load('scripts/constant.py',['TASK_INFO','DIM_WEIGHT','NORMALIZE_DIC','SEMANTIC_WEIGHT',
                        'QUALITY_WEIGHT','QUALITY_LIST','SEMANTIC_LIST'],env,constants=True)
            load('scripts/cal_final_score.py',['get_nomalized_score','get_quality_score',
                        'get_semantic_score','get_final_score'],env)
            bounds=env['NORMALIZE_DIC'];raw={k:(v['Min']+v['Max'])/2 for k,v in bounds.items()}
            def calculate(values):
                reader.validate_scores(values,env['TASK_INFO'])
                n=env['get_nomalized_score'](values);q=env['get_quality_score'](n);s=env['get_semantic_score'](n)
                return dict(quality=q,semantic=s,total=env['get_final_score'](q,s))
            midpoint=calculate(raw);close(midpoint['total'],.5)
            motion=calculate(dict(raw,**{'dynamic degree':1}));close(motion['total']-.5,2/65)
            only_q=calculate({k:v['Max'] if k in env['QUALITY_LIST'] else v['Min'] for k,v in bounds.items()})
            close(only_q['total'],.8)
            unclipped=env['get_nomalized_score'](dict(raw,scene=1))['scene'];assert unclipped>1
            missing=dict(raw);missing.pop('color')
            return dict(midpoint=midpoint,dynamic_only_change=motion,quality_only=only_q,scene_raw1_normalized=unclipped,
                        missing_rejection=rejected(lambda:calculate(missing)),
                        nonfinite_rejection=rejected(lambda:calculate(dict(raw,color=float('nan')))))

        def e08():
            row=inputs['human_alignment_table_A4_subject'];x=np.array(row['vbench']);y=np.array(row['human'])
            assert len(set(x))==len(x) and len(set(y))==len(y)
            rx=np.argsort(np.argsort(x))+1;ry=np.argsort(np.argsort(y))+1
            spearman=float(np.corrcoef(rx,ry)[0,1]);pearson=float(np.corrcoef(x,y)[0,1])
            close(spearman,.8);assert round(pearson,4)==row['printed_rho']
            return dict(model_order=row['model_order'],vbench=x.tolist(),human=y.tolist(),
                        ranks_vbench=rx.tolist(),ranks_human=ry.tolist(),spearman=spearman,pearson=pearson,
                        printed_rho=row['printed_rho'],scope='four published rounded aggregate points only')

        def e09():
            env=dict(np=np);load('vbench/utils.py',['get_frame_indices'],env)
            short=env['get_frame_indices'](8,3,sample='middle');regular=env['get_frame_indices'](4,16,sample='middle')
            assert short==[0,1,2,2,2,2,2,2] and regular==[1,5,9,13]
            fps_rows=[dict(input_fps=f,interval=max(1,round(f/8)),effective_rate=f/max(1,round(f/8))) for f in [12,20]]
            assert [r['effective_rate'] for r in fps_rows]==[6,10]
            reject=[rejected(lambda:reader.video_preflight(t,f,expected,observed,short_protocol=protocol))
                    for t,f,expected,observed,protocol in [(0,8,['a'],['a'],False),(2,0,['a'],['a'],False),
                        (2,float('nan'),['a'],['a'],False),(2,8,['a','b'],['a'],False),(49,8,['a'],['a'],True)]]
            return dict(padded_indices=short,regular_indices=regular,fps_rounding=fps_rows,rejections=reject,
                        custom_49frames=reader.video_preflight(49,8,['a'],['a']))

        for index,case in enumerate([e01,e02,e03,e04,e05,e06,e07,e08,e09],1):
            row=dict(id=f'E{index:02d}',passed=False)
            try: row['result']=case();row['passed']=True
            except Exception: row['error']=traceback.format_exc()
            report['checks'].append(row)
        assert len(report['checks'])==inputs['expected_checks']
    except Exception:
        report['failure']=traceback.format_exc()
    report['passed']=report['failure'] is None and all(r['passed'] for r in report['checks']) and len(report['checks'])==inputs['expected_checks']
    report['finished_at']=datetime.now(timezone.utc).isoformat()
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
    print(json.dumps(dict(output=str(out),passed=report['passed'],checks=[dict(id=r['id'],passed=r['passed']) for r in report['checks']],failure=report['failure']),ensure_ascii=False))
    if not report['passed']: raise SystemExit(1)


if __name__=='__main__':main()
