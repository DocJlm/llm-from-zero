import json
import subprocess
import sys
from pathlib import Path
from doorway_world.io import read_json,write_json,digest,json_bytes,confined
from .common import LAB,key,source_signature,inventory,read_receipt,writer_lock,plan,selected_run,process_identity
from .report import reduced,summarize

class StageFailure(RuntimeError):pass

def command_stage(root,identity,command,validate=None):
    """Reuse completed success/failure; preserve any interrupted attempt untouched."""
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    attempts=sorted(root.glob('attempt-*'))
    complete=[p for p in attempts if (p/'COMPLETE.json').exists()]
    if len(complete)>1:raise ValueError('Multiple completed cache attempts')
    if complete:
        p=complete[0];receipt=read_receipt(p,identity)
        return p,receipt,False
    recover=None
    for old in attempts:
        if (old/'process.json').exists():
            process=read_json(old/'process.json')
            if process_identity(process['pid'])==process:raise RuntimeError('Prior stage child is still live; wait for that process: '+str(old))
        if (old/'terminal.json').exists():
            if recover is not None:raise ValueError('Multiple recoverable terminals')
            recover=old
    if recover is not None:
        p=recover
        if read_json(p/'invocation.json')['identity']!=identity:raise ValueError('Interrupted stage identity differs')
        code=read_json(p/'terminal.json')['exit_code'];new=False
    else:
        p=root/f'attempt-{len(attempts):04d}'
        if p.exists():raise ValueError('Noncontiguous attempt inventory')
        p.mkdir();target=list(map(str,command(p)))
        args=[sys.executable,'-B','-X','utf8','-m','doorway_run.worker',str(p.resolve())]
        write_json(p/'invocation.json',{'arguments':args,'target_arguments':target,'identity':identity})
        with (p/'process.log').open('xb') as log:process=subprocess.run(args,cwd=LAB,stdout=log,stderr=subprocess.STDOUT)
        if (p/'process.json').exists():
            actual=read_json(p/'process.json')
            if process_identity(actual['pid'])==actual:raise RuntimeError('Worker remains live after launcher exit; do not restart: '+str(p))
        if not (p/'terminal.json').exists():raise RuntimeError('Worker terminal receipt missing; incomplete attempt retained: '+str(p))
        code=read_json(p/'terminal.json')['exit_code'];new=True
    result=None;error=None
    if code==0:
        try:
            result=json.loads((p/'process.log').read_text('utf8').splitlines()[-1])
            if validate:validate(p,result)
        except (OSError,ValueError,KeyError,IndexError,TypeError) as exc:error=str(exc)
    else:error='Child exit '+str(code)+'; inspect process.log'
    receipt={'identity':identity,'status':'failed' if error else 'complete','exit_code':code,
             'result':result,'error':error,'files':inventory(p)}
    write_json(p/'COMPLETE.json',receipt)
    return p,receipt,new

def require(stage):
    folder,receipt,new=stage
    if receipt['status']!='complete':raise StageFailure(str(folder)+': '+receipt['error'])
    return folder,receipt['result'],new

def derive(prediction,out,branch_mode,draw_index):
    """Select a stable scene from one actual cached probability; no neural re-run."""
    p=read_json(prediction);out=Path(out)
    if out.exists():raise FileExistsError(out)
    if p['kind'] not in ['M','S'] or branch_mode not in ['argmax','sample']:raise ValueError('Scene selection contract')
    if branch_mode=='sample' and (type(draw_index) is not int or not 0<=draw_index<16):raise ValueError('Sample index')
    if branch_mode=='argmax' and draw_index is not None:raise ValueError('Argmax does not take a sample index')
    prob=p['shelf_probability']
    if not isinstance(prob,(int,float)) or not 0<=prob<=1:raise ValueError('Probability')
    p['branch']=int(prob>.5) if branch_mode=='argmax' else int((draw_index+.5)/16<prob)
    p['branch_mode']=branch_mode;p['draw_index']=draw_index
    # Preserve byte-identical existing argmax predictions for independent regression checks.
    out.mkdir(parents=True);write_json(out/'prediction.json',p)
    return {'prediction_sha256':digest(out/'prediction.json'),'branch':p['branch'],'neural_encoder_calls':0,'neural_query_calls':0}

def evaluate(data,run,out,split='test',mode='dual',max_worlds=None,branch_mode='argmax',draw_index=None,chunk_size=1024):
    if max_worlds is not None and (type(max_worlds) is not int or max_worlds<0):raise ValueError('World budget')
    if branch_mode not in ['argmax','sample'] or (branch_mode=='argmax' and draw_index is not None) or (branch_mode=='sample' and (type(draw_index) is not int or not 0<=draw_index<16)):raise ValueError('Branch mode/index')
    if type(chunk_size) is not int or not 1<=chunk_size<=6144:raise ValueError('Chunk size')
    data=Path(data).resolve();run=Path(run).resolve();out=Path(out).resolve()
    spec,worlds=plan(data,split,mode);selected,weights=selected_run(run,spec['data_manifest_sha256'],spec['profile'])
    if selected['model']=='S' and mode!='single':raise ValueError('S only accepts single-view observations')
    if selected['model']=='V' and branch_mode!='argmax':raise ValueError('V has no sampled persistent branch')
    identity={k:spec[k] for k in ['data_manifest_sha256','split','mode','expected']}
    identity.update(selected=selected,source=source_signature(),branch_mode=branch_mode,draw_index=draw_index,chunk_size=chunk_size)
    counts={k:0 for k in ['neural_encoder_calls','neural_query_calls','triangle_render_calls','prediction_processes','selection_processes','export_processes','render_processes','score_processes','cache_hits','failed_processes']}
    with writer_lock(out):
        root_meta=out/'workspace.json'
        if root_meta.exists():
            if read_json(root_meta)!={'format':'doorway-evaluation-cache-v1'}:raise ValueError('Cache root format')
        else:write_json(root_meta,{'format':'doorway-evaluation-cache-v1'})
        folder=out/'queues'/key(identity);folder.mkdir(parents=True,exist_ok=True)
        target=folder/'targets.json'
        if target.exists() and target.read_bytes()!=json_bytes(spec['targets']):raise ValueError('Target camera file changed')
        if not target.exists():write_json(target,spec['targets'])
        state_path=folder/'queue.json'
        if state_path.exists():
            state=read_json(state_path)
            if state['identity']!=identity:raise ValueError('Queue identity changed')
        else:
            state={'identity':identity,'completed':[]};write_json(state_path,state)
            write_json(folder/'selection-provenance.json',{'run_result_sha256':digest(run/'result.json'),
                       'config_sha256':digest(run/'config.json'),'selected':selected,'selection_scope':'validation only; test/OOD do not select'})
        entries=state['completed'];records=[]
        if len(entries)>len(worlds):raise ValueError('Queue overflow')
        for i,entry in enumerate(entries):
            if entry['world']!=worlds[i]['world']:raise ValueError('Queue ordering or duplicate record')
            path=confined(folder,entry['record'])
            if digest(path)!=entry['sha256']:raise ValueError('Completed record bytes changed')
            record=read_json(path)
            for ref in record['stage_refs']:
                stage=confined(out,ref['path']);receipt=read_receipt(stage,ref['identity'])
                if digest(stage/'COMPLETE.json')!=ref['receipt_sha256']:raise ValueError('Completed stage receipt changed')
            records.append(record)
        used=0
        while len(entries)<len(worlds) and (max_worlds is None or used<max_worlds):
            index=len(entries);world=worlds[index];expected=spec['expected'][index];refs=[]
            def stage(label,ident,command,validate=None):
                cache_id={'stage':label,'source':identity['source'],**ident}
                result=command_stage(out/'cache'/key(cache_id),cache_id,command,validate)
                p,receipt,new=result
                refs.append({'path':p.relative_to(out).as_posix(),'identity':cache_id,'receipt_sha256':digest(p/'COMPLETE.json')})
                if new:counts[label+'_processes']+=1
                else:counts['cache_hits']+=1
                if new and receipt['status']!='complete':counts['failed_processes']+=1
                if new and receipt['status']=='complete':
                    for k in ['neural_encoder_calls','neural_query_calls','triangle_render_calls']:counts[k]+=receipt['result'].get(k,0)
                return require(result)
            try:
                observation=confined(data,world[mode]);input_sha=digest(observation)
                pred_id={'weights_sha256':selected['weights_sha256'],'input_sha256':input_sha,'targets_sha256':digest(target),
                         'chunk_size':chunk_size,'model':selected['model']}
                def validate_prediction(p,result):
                    if result['weights_sha256']!=selected['weights_sha256'] or result['input_hash']!=input_sha or result['kind']!=selected['model'] or result['selected_step']!=selected['selected_step'] or result['input_images']!=(1 if mode=='single' else 2):raise ValueError('Prediction origin mismatch')
                    if read_json(p/'output/prediction.json')!=result:raise ValueError('Prediction result mismatch')
                raw,_,_=stage('prediction',pred_id,lambda p:[LAB/'cli.py','infer','--weights',weights,'--observations',observation,
                    '--out',p/'output','--targets',target,'--chunk-size',chunk_size],validate_prediction)
                raw=raw/'output'
                if selected['model']!='V':
                    select,_,_=stage('selection',{'prediction_sha256':digest(raw/'prediction.json'),'branch_mode':branch_mode,'draw_index':draw_index},
                        lambda p:[LAB/'run_cli.py','derive','--prediction',raw/'prediction.json','--out',p/'output','--branch-mode',branch_mode]+(['--draw-index',draw_index] if draw_index is not None else []))
                    pred=select/'output/prediction.json'
                    asset,_,_=stage('export',{'prediction_sha256':digest(pred)},lambda p:[LAB/'asset_cli.py','export','--prediction',pred,'--out',p/'output'])
                    asset=asset/'output'
                    renders,_,_=stage('render',{'scene_sha256':digest(asset/'scene.json'),'targets_sha256':digest(target)},
                        lambda p:[LAB/'asset_cli.py','render','--asset',asset,'--targets',target,'--out',p/'output'])
                    render=renders/'output'
                    score_id={'scene_sha256':digest(asset/'scene.json'),'renders_sha256':digest(render/'renders.json'),
                              'data_manifest_sha256':spec['data_manifest_sha256'],'world':world['world'],'mode':mode}
                    scored,result,_=stage('score',score_id,lambda p:[LAB/'asset_cli.py','score','--asset',asset,'--renders',render,
                        '--data',data,'--world',world['world'],'--mode',mode,'--out',p/'score.json'])
                else:
                    score_id={'prediction_sha256':digest(raw/'prediction.json'),'data_manifest_sha256':spec['data_manifest_sha256'],'world':world['world'],'mode':mode}
                    scored,result,_=stage('score',score_id,lambda p:[LAB/'asset_cli.py','score-pixels','--predictions',raw,
                        '--data',data,'--world',world['world'],'--mode',mode,'--out',p/'score.json'])
                record=reduced(result,expected,selected['model'],mode)
                record['score_path']=(scored/'score.json').relative_to(out).as_posix()
            except StageFailure as exc:
                record={**expected,'truth_branch':expected['branch'],'branch':None,'status':'runtime_failure','reason':str(exc),
                        'common_image_success':False,'observed_constraint_success':False,
                        'joint_success':False if selected['model']!='V' and mode=='dual' else None,'images':{}}
            record['stage_refs']=refs
            record_path=folder/f'record-{index:05d}.json';write_json(record_path,record)
            entries.append({'world':world['world'],'record':record_path.name,'sha256':digest(record_path)})
            write_json(state_path,state);records.append(record);used+=1
            print('Completed '+world['world']+' '+record['status'],flush=True)
        summary=summarize(identity,records)
        write_json(folder/'summary.json',summary)
        invocation=folder/'calls';invocation.mkdir(exist_ok=True);call=invocation/f'{len(list(invocation.glob("*.json"))):04d}.json'
        receipt={'queue':folder.relative_to(out).as_posix(),'summary':(folder/'summary.json').relative_to(out).as_posix(),
                 'counts_this_process':counts,'worlds_this_process':used,'complete':summary['complete'],'expected_worlds':len(worlds),
                 'completed_worlds':len(entries),'failed_worlds':summary['failed_worlds'],'optimizer_updates':0,'autograd_calls':0,
                 'scope':summary['quality_scope'],'cache_guard':'Python inference socket guard; separate prediction/grading processes, not OS sandbox'}
        receipt['count_scope']='Neural/render counts are from successful child receipts only. Failed or interrupted attempts can have unknown partial work; retained separately, never assumed zero.'
        write_json(call,receipt)
        if 'torch' in sys.modules:raise AssertionError('Queue must not import neural runtime or run inference in grading process')
        return receipt
