"""Re-sealed bad sampling state and changed real files must fail before output."""
from pathlib import Path
import argparse,shutil,json,random
import torch
from protocol import *
import checkpoint as ck
import generation,sample,training

def check(views,runs,recovery,output):
    out=new_dir(output);views=Path(views);runs=Path(runs);recovery=Path(recovery);ck.setup(153,2)
    base=ck.load(recovery/'timed-G-step7/state.pt',generation.KIND);between=ck.load(recovery/'timed-G-between/state.pt',generation.KIND);cases=[];bags=[]
    factory=generation.empty_counts
    def counted():value=factory();bags.append(value);return value
    generation.empty_counts=counted
    ids=base['config']['ids'];common={'view':views/'smokeG','key':'smokeG','model_file':runs/'timed-cont-v2/state.pt','arm':'timed','ids':ids}
    def expect(name,path,previous,overrides=None):
        target=out/(name+'-must-not-exist')
        try:sample.execute(out=target,resume=path,previous=previous,**{**common,**(overrides or {})})
        except (ProtocolError,PermissionError,OSError,ValueError,TypeError,KeyError,IndexError,RuntimeError) as exc:
            assert not target.exists(),name+' wrote output before rejection'
            cases.append({'name':name,'rejected_before_output':True,'error':type(exc).__name__+': '+str(exc)});print(name+' rejected',flush=True)
        else:raise AssertionError('not rejected: '+name)
    def reject(name,change,source=None):
        state=ck.clone(base if source is None else source);change(state);path=out/(name+'.pt');ck.save(path,state);expect(name,path,recovery/('timed-G-step7' if source is None else 'timed-G-between'))
    reject('wrong-kind',lambda s:s.update(kind=training.KIND))
    reject('wrong-source',lambda s:s.update(source_sha256='0'*64))
    reject('wrong-runtime',lambda s:s['runtime'].update(threads=4))
    reject('wrong-arm',lambda s:s['config'].update(arm='pooled'))
    reject('wrong-sample-seed',lambda s:s['config'].update(sample_seed=154))
    reject('request-order',lambda s:s['config']['ids'].reverse())
    reject('input-view-identity',lambda s:s.update(view_identity='0'*64))
    reject('training-payload',lambda s:s.update(training_payload_sha256='0'*64))
    reject('model-identity',lambda s:s.update(model_sha256='0'*64))
    reject('short-grid',lambda s:s['grid'].pop())
    reject('boolean-zero-grid',lambda s:s['grid'].__setitem__(0,False))
    reject('reversed-grid',lambda s:s['grid'].reverse())
    reject('float-step-cursor',lambda s:s.update(next_step=7.))
    reject('boolean-request-cursor',lambda s:s.update(cursor=False))
    reject('uncommitted-request-cursor',lambda s:s.update(cursor=1))
    reject('unknown-phase',lambda s:s.update(phase='waiting'))
    reject('premature-completion',lambda s:s.update(phase='done'))
    reject('evaluation-count',lambda s:s.update(evaluations=8))
    reject('encoding-count',lambda s:s.update(encoded_requests=0))
    reject('latent-dtype',lambda s:s.update(x=s['x'].double()))
    reject('latent-NaN',lambda s:s['x'].__setitem__((0,0,0),float('nan')))
    reject('latent-shape',lambda s:s.update(x=s['x'][:,:199]))
    reject('finite-resealed-latent-change',lambda s:s['x'].__setitem__((0,0,0),s['x'][0,0,0]+.1))
    reject('condition-pixels',lambda s:s['conditions']['frames'].__setitem__((0,0,0,0,0),.123))
    reject('condition-digest',lambda s:s.update(condition_sha256='0'*64))
    reject('cache-prefix',lambda s:s['encoded']['prefix'].__setitem__((0,0,0),s['encoded']['prefix'][0,0,0]+1))
    reject('cache-mask',lambda s:s['encoded']['valid'].__setitem__((0,0),False))
    reject('generator-shape',lambda s:s.update(generator_state=torch.zeros(1,dtype=torch.uint8)))
    reject('valid-but-wrong-generator',lambda s:s.update(generator_state=torch.Generator().manual_seed(0).get_state()))
    reject('initial-noise-identity',lambda s:s.update(initial_noise_sha256='0'*64))
    reject('python-RNG',lambda s:s['global_rng'].update(python=random.Random(0).getstate()))
    reject('numpy-RNG-position',lambda s:s['global_rng']['numpy'].update(position=625))
    reject('extra-field',lambda s:s.update(extra=1))
    reject('missing-field',lambda s:s.pop('x'))
    reject('pending-state-between-requests',lambda s:s.update(x=torch.zeros(1,200,4)),between)
    reject('completed-ID',lambda s:s['completed'][0].update(request_id=999),between)
    reject('completed-path-escape',lambda s:s['completed'][0].update(wav='../audio.wav'),between)
    reject('completed-WAV-sha',lambda s:s['completed'][0].update(wav_sha256='0'*64),between)
    reject('completed-projection-claim',lambda s:s['completed'][0].update(projection_fraction=0.),between)
    # Keep the checkpoint unchanged and alter its real committed media.
    for name,mode in [('changed-completed-WAV','wav'),('changed-completed-raw','raw'),('missing-completed-WAV','missing')]:
        previous=out/name;previous.mkdir();entry=between['completed'][0]
        for media in ('wav','raw'):
            target=previous/entry[media];target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((recovery/'timed-G-between'/entry[media]).read_bytes())
        target=previous/entry['wav' if mode=='missing' else mode]
        if mode=='missing':target.unlink()
        else:target.write_bytes(b'changed actual artifact')
        expect(name,recovery/'timed-G-between/state.pt',previous)
    # Inference checks the entire frozen view, including unrequested files.
    for name,family,resign in [('changed-source-PNG','G',False),('resigned-source-PNG','G',True),('changed-unrequested-source-WAV','E',False),('resigned-source-WAV','E',True)]:
        copied=out/name;shutil.copytree(views/('smoke'+family),copied);manifest=parse_json((copied/'manifest.json').read_bytes());role='frame' if family=='G' else 'audio';name_in_view=sorted(k for k,v in manifest['files'].items() if v['role']==role)[-1]
        altered=b'changed source media';(copied/name_in_view).write_bytes(altered)
        if resign:
            manifest['files'][name_in_view].update(sha256=sha(altered),bytes=len(altered));manifest.pop('identity');manifest['identity']=sha(canonical(manifest));(copied/'manifest.json').write_bytes(canonical(manifest))
        source_checkpoint=recovery/('timed-'+family+'-step7/state.pt');selected=sample.contract()['views']['smoke'+family]['request_ids'][:2]
        expect(name,source_checkpoint,source_checkpoint.parent,{'view':copied,'key':'smoke'+family,'ids':selected})
    totals={key:sum(bag[key] for bag in bags) for key in factory()};assert totals['velocity_calls']==0 and totals['rendered_requests']==0
    report={'passed':True,'cases':cases,'case_count':len(cases),'physical_counts':totals,'counter_instrumentation':'counter-factory only; model, encoder and Euler computations unchanged','recovered_model_or_output_mutated':False,'note':'Semantic checks are for this frozen experiment. Digests are not cryptographic authentication against arbitrary coordinated replacement.'}
    write_json(out/'results.json',report);print(json.dumps({'passed':True,'cases':len(cases),'physical_counts':totals}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--views',required=True);p.add_argument('--runs',required=True);p.add_argument('--recovery',required=True);p.add_argument('--output',required=True);a=p.parse_args();check(a.views,a.runs,a.recovery,a.output)
