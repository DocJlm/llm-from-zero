import argparse,json,subprocess,sys
from pathlib import Path
from doorway_world.io import read_json,write_json,digest
from doorway_run.common import LAB,plan,selected_run,source_signature,key
from doorway_run.workflow import command_stage,derive
from doorway_assets.decode import export

def main(out):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False);workspace=out/'injected-failure-workspace'
    data=LAB/'data-diagnostic-v1';training=LAB/'results/train-M-v1'
    spec,worlds=plan(data,'test','single');selected,_=selected_run(training,spec['data_manifest_sha256'],'diagnostic')
    ident={'stage':'prediction','source':source_signature(),'weights_sha256':selected['weights_sha256'],
           'input_sha256':digest(data/worlds[0]['single']),'targets_sha256':key(spec['targets']),'chunk_size':1024,'model':'M'}
    # Deliberately inject an actual exit-9 process as the cached prediction failure.
    # This is a failure-handling fixture, not an attempted neural prediction or model quality result.
    root=workspace/'cache'/key(ident)
    failed=command_stage(root,ident,lambda p:['-c','raise SystemExit(9)'])
    assert failed[1]['status']=='failed' and failed[1]['exit_code']==9
    def call(label,expected=0):
        args=[sys.executable,'-B','-X','utf8',str(LAB/'run_cli.py'),'evaluate','--data',str(data),'--run',str(training),'--out',str(workspace),'--mode','single']
        with (out/(label+'.log')).open('xb') as f:proc=subprocess.run(args,cwd=LAB,stdout=f,stderr=subprocess.STDOUT)
        write_json(out/(label+'.status.json'),{'exit_code':proc.returncode,'expected':expected})
        assert (proc.returncode==0)==(expected==0)
        return json.loads((out/(label+'.log')).read_text('utf8').splitlines()[-1]) if expected==0 else None
    first=call('failure-first');summary=read_json(workspace/first['summary'])
    assert summary['complete'] and summary['failed_worlds']==2 and summary['expected_worlds']==2 and summary['rates']['common_image_success']['rate']==0
    assert first['counts_this_process']['neural_encoder_calls']==0 and first['counts_this_process']['prediction_processes']==0 and first['counts_this_process']['cache_hits']==2
    repeat=call('failure-repeat');assert repeat['worlds_this_process']==0 and all(v==0 for v in repeat['counts_this_process'].values())
    queue=workspace/first['queue'];record=queue/'record-00000.json';old=record.read_bytes()
    changed=read_json(record);changed['common_image_success']=True;write_json(record,changed)
    (out/'tampered-record-fixture.json').write_bytes(record.read_bytes());call('tampered-record-rejected',1);record.write_bytes(old)
    # All sixteen deterministic public draws derive from one already accepted probability.
    original=LAB/'results/inference-package-v1/package/outputs/case-00/prediction.json';base=read_json(original);draws=[]
    for i in range(16):
        folder=out/f'draw-{i:02d}';r=derive(original,folder,'sample',i)
        p=read_json(folder/'prediction.json');assert p['parameters']==base['parameters'] and p['input_hash']==base['input_hash']
        assert p['branch']==int((i+.5)/16<base['shelf_probability'])
        export(folder/'prediction.json',folder/'asset')
        draws.append({'draw_index':i,'public_uniform':(i+.5)/16,'branch':p['branch'],'scene_sha256':digest(folder/'asset/scene.json')})
    result={'passed':True,'scope':'explicit injected terminal-failure/corruption fixtures; sampled exports from one existing actual prediction',
            'failure_denominator_worlds':2,'failure_rate':summary['rates']['common_image_success']['rate'],
            'failed_cache_reused':True,'completed_failure_queue_not_retried':True,'tampered_success_record_rejected':True,
            'sample_draws':draws,'sample_exports':16,'source_probability':base['shelf_probability'],
            'new_neural_calls':0,'optimizer_updates':0,'new_triangle_renders':0,'rendered_sample_worlds':0}
    write_json(out/'checks.json',result);print(json.dumps({k:v for k,v in result.items() if k!='sample_draws'}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();main(a.out)
