"""Fresh, complete short CPU workflow. All outputs go to a new directory."""
from pathlib import Path
import argparse,json,subprocess,sys,time
from spec import canonical,digest
def main(data,out):
    data=data.resolve();out=out.resolve();out.mkdir(parents=True,exist_ok=False);root=Path(__file__).resolve().parent;runs=[]
    def run(name,args,expected=0):
        start=time.perf_counter();cmd=[sys.executable,'-B','-X','utf8',str(root/args[0]),*map(str,args[1:])]
        with (out/(name+'.log')).open('xb') as f:p=subprocess.run(cmd,cwd=root,stdout=f,stderr=subprocess.STDOUT)
        row={'name':name,'command':[args[0],*map(str,args[1:])],'exit_code':p.returncode,'seconds':time.perf_counter()-start};runs.append(row);print(json.dumps(row,ensure_ascii=False),flush=True)
        assert (p.returncode==0 if expected==0 else p.returncode!=0),name
    views=out/'views'
    run('views',['prepare-views.py','--data',data,'--out',views])
    run('read-boundaries',['check-views.py','--data',data,'--views',views,'--out',out/'view-check'])
    run('training',['check-training.py','--data',data,'--views',views,'--out',out/'training'])
    run('baseline',['generate.py','--data',data,'--views',views,'--checkpoint',out/'training/clean-full/checkpoint.pt','--algorithm','full','--steps','8','--limit','4','--out',out/'baseline-clean-full'])
    run('generation',['check-generation.py','--data',data,'--views',views,'--training-root',out/'training','--baseline-clean-full',out/'baseline-clean-full','--out',out/'generation'])
    run('evaluation',['check-evaluation.py','--data',data,'--views',views,'--generation-record',out/'generation/result.json','--out',out/'evaluation'])
    run('gallery',['make-gallery.py','--data',data,'--views',views,'--generation-record',out/'generation/result.json','--out',out/'gallery'])
    run('overwrite-refusal',['prepare-views.py','--data',data,'--out',views],expected=1)
    assert 'FileExistsError' in (out/'overwrite-refusal.log').read_text(encoding='utf8')
    records={n:json.loads((out/n/'result.json').read_bytes()) for n in ['view-check','training','generation','evaluation']};assert all(r['passed'] for r in records.values())
    result={'passed':True,'stages':runs,'source_files':{p.name:digest(p.read_bytes()) for p in sorted(root.glob('*.py'))},'views_manifest_sha256':digest((views/'manifest.json').read_bytes()),'training_payloads':{x['arm']:x['payload_sha256'] for x in records['training']['comparisons']},'training_physical':records['training']['physical_execution'],'generation_physical':records['generation']['physical_model_work'],'generation_resume_cases':len(records['generation']['recovery_comparisons']),'generation_bad_states':len(records['generation']['bad_state_rejections']),'evaluation_primary_requests':records['evaluation']['primary_request_count'],'evaluation_primary_counts':records['evaluation']['primary_counts'],'scope':'Real short CPU workflow only; full learning and 1-8GPU remain design. Tensor checkpoints/raw arrays are local outputs, not downloaded or bundled weights.'}
    (out/'result.json').write_bytes(canonical(result)+b'\n');print(json.dumps({k:v for k,v in result.items() if k not in ['stages','source_files']},ensure_ascii=False))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();main(a.data,a.out)
