"""Full deterministic continuations from Euler and inter-request boundaries."""
from pathlib import Path
import argparse,json
import torch
from protocol import *
import checkpoint as ck
import generation,training,sample

def check(views,runs,output):
    out=new_dir(output);views=Path(views);runs=Path(runs);comparisons=[];totals=generation.empty_counts();checkpoints=[]
    def execute(label,**kw):
        r=sample.execute(out=out/label,**kw)
        for key,value in r['physical_counts'].items():totals[key]+=value
        print(label+' '+r['phase'],flush=True);return r
    for arm in ('timed','pooled'):
        for family in ('G','E'):
            key='smoke'+family;prefix=arm+'-'+family;ids=sample.contract()['views'][key]['request_ids'][:2]
            common={'view':views/key,'key':key,'model_file':runs/(arm+'-cont-v2')/'state.pt','arm':arm,'ids':ids}
            base_name=prefix+'-continuous';execute(base_name,**common);base=ck.load(out/base_name/'state.pt',generation.KIND)
            for label,limits in [('step0',{'stop_evals':0}),('step1',{'stop_evals':1}),('step7',{'stop_evals':7}),('step32',{'stop_evals':32}),('between',{'stop_requests':1})]:
                paused_name=prefix+'-'+label;execute(paused_name,**common,**limits);paused=out/paused_name;checkpoint=paused/'state.pt';before=sha(checkpoint.read_bytes())
                completed_name=paused_name+'-resumed';execute(completed_name,**common,resume=checkpoint,previous=paused);final=ck.load(out/completed_name/'state.pt',generation.KIND)
                assert ck.identity(base)==ck.identity(final),(prefix,label)
                file_count=0
                for entry in base['completed']:
                    for media in ('wav','raw'):
                        name=entry[media];assert (out/base_name/name).read_bytes()==(out/completed_name/name).read_bytes();file_count+=1
                assert before==sha(checkpoint.read_bytes())
                comparisons.append({'arm':arm,'family':family,'pause':label,'all_state_fields_exact':True,'waveform_and_raw_files_exact':file_count,'input_checkpoint_unchanged':True,'final_payload_sha256':ck.identity(final)})
                checkpoints.append({'relative_path':paused_name+'/state.pt','phase':sample.parse_json((paused/'summary.json').read_bytes())['phase'],'file_sha256':before})
    report={'passed':True,'continuations':len(comparisons),'comparisons':comparisons,'physical_counts':totals,'pause_checkpoints':checkpoints,'scope':'two fixed requests per arm/family; separate from the 64 main quality requests','optimizer_updates':0,'media_listened':False}
    write_json(out/'results.json',report);print(json.dumps({'passed':True,'continuations':len(comparisons),'physical_counts':totals}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--views',required=True);p.add_argument('--runs',required=True);p.add_argument('--output',required=True);a=p.parse_args();check(a.views,a.runs,a.output)
