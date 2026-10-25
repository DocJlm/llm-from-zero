import argparse,concurrent.futures,json,os,shutil,subprocess,sys,tempfile,zipfile
from pathlib import Path
import numpy as np
from doorway_world.io import read_json,write_json,digest,lock
from doorway_world.cameras import all_cameras,K

def main(data,results,out):
    lab=Path(__file__).resolve().parent;out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False)
    package=out/'package';package.mkdir();src=package/'doorway_world';src.mkdir()
    for name in ['__init__.py','io.py','cameras.py','inputs.py','model.py','infer.py']:shutil.copyfile(lab/'doorway_world'/name,src/name)
    shutil.copyfile(lab/'cli.py',package/'cli.py')
    (package/'requirements.txt').write_text('numpy==2.3.5\nPillow==12.3.0\ntorch==2.9.1\n',encoding='utf8')
    (package/'README.txt').write_text('Original Lab155 diagnostic inference package. Use cli.py infer; generate/train are not included.\nSelected M/S may be step0. No mesh or collision exporter yet. No quality claim.\n',encoding='utf8')
    (package/'weights').mkdir()
    for kind in ['M','S','V']:
        for suffix in ['', '.sha256']:shutil.copyfile(Path(results)/f'train-{kind}-v1'/('best-model.pt'+suffix),package/'weights'/(kind+'.pt'+suffix))
    index=read_json(Path(data)/'truth/index.json');test=[r for r in index['worlds'] if r['split']=='test']
    firstgroup=test[0]['group'];pair=sorted([r for r in test if r['group']==firstgroup],key=lambda r:r['branch'])
    inputs={r[k] for r in pair for k in ['single','dual']}
    for rel in inputs:shutil.copytree((Path(data)/rel).parent,(package/rel).parent)
    cams=all_cameras();requested=[name for name in cams if not name.startswith('T')]
    write_json(package/'targets.json',{'format':'doorway-target-cameras-v1','size':[96,64],'units':'metres',
                                      'views':[{'id':name,'K':K.tolist(),'c2w':cams[name].tolist()} for name in requested]})
    jobs=[('M',pair[0]['single']),('M',pair[0]['dual']),('M',pair[1]['dual']),('S',pair[0]['single']),('V',pair[0]['dual']),('V',pair[1]['dual'])]
    filelocks=[lock(p,package) for p in sorted(package.rglob('*')) if p.is_file()]
    write_json(package/'manifest.json',{'format':'doorway-inference-package-v1','files':filelocks,
        'input_truth_or_generator_included':False,'own_original_diagnostic_weights':True})
    for p in package.rglob('*'):
        assert not any(x in p.parts for x in ['truth','data.py','geometry.py','learning.py'])
    archive=out/'doorway-inference-v1.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(package.rglob('*')):
            if p.is_file():
                info=zipfile.ZipInfo(p.relative_to(package).as_posix(),(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
                z.writestr(info,p.read_bytes(),compresslevel=6)
    outside=Path(tempfile.mkdtemp(prefix='llm-zero-doorway155-')).resolve()
    with zipfile.ZipFile(archive) as z:
        for n in z.namelist():
            assert (outside/n).resolve().is_relative_to(outside)
        z.extractall(outside)
    for row in filelocks:assert digest(outside/row['path'])==row['sha256']
    commands=[];predictions=[]
    def run(task):
        root,tag,i,kind,obs=task;target=root/'outputs'/f'case-{i:02d}'
        cmd=[sys.executable,'-B','-X','utf8',str(root/'cli.py'),'infer','--weights',str(root/'weights'/f'{kind}.pt'),
             '--observations',str(root/obs),'--out',str(target)]
        if kind=='V':cmd+=['--targets',str(root/'targets.json')]
        env=os.environ.copy();env.pop('PYTHONPATH',None);env['PYTHONNOUSERSITE']='1'
        result=subprocess.run(cmd,cwd=root,env=env,capture_output=True)
        log=out/f'{tag}-{i:02d}.log';log.write_bytes(result.stdout+result.stderr)
        if result.returncode:raise RuntimeError(f'{tag}/{i}: see {log}')
        pred=read_json(target/'prediction.json')
        print(f'Inference {tag}/{i} completed',flush=True)
        return {'scope':tag,'case':i,'command':cmd,'exit_code':result.returncode,'log':str(log),'prediction':pred}
    tasks=[(root,tag,i,kind,obs) for root,tag in [(package,'local'),(outside,'outside')] for i,(kind,obs) in enumerate(jobs)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:commands=list(pool.map(run,tasks))
    equal_files=0
    for i,(kind,_) in enumerate(jobs):
        a=package/'outputs'/f'case-{i:02d}';b=outside/'outputs'/f'case-{i:02d}'
        for p in sorted(a.iterdir()):
            assert p.read_bytes()==(b/p.name).read_bytes(),(i,p.name);equal_files+=1
    renamed=outside/'unrelated-directory-name';shutil.copytree((outside/pair[0]['single']).parent,renamed)
    extra=run((outside,'renamed',99,'M','unrelated-directory-name/input.json'));commands.append(extra)
    assert (outside/'outputs/case-99/prediction.json').read_bytes()==(outside/'outputs/case-00/prediction.json').read_bytes()
    result={'passed':True,'package':str(archive),'package_sha256':digest(archive),'package_members':len(filelocks)+1,
            'outside_directory':str(outside),'compared_output_files':equal_files,'renamed_input_identical':True,
            'truth_or_generator_in_package':False,'runtime':'existing Python/Torch reused; package has no original Lab data/source dependency',
            'network_guard':'Python socket methods only; not OS sandbox',
            'actual_neural_encoder_calls':sum(r['prediction']['neural_encoder_calls'] for r in commands),
            'actual_neural_query_calls':sum(r['prediction']['neural_query_calls'] for r in commands),
            'commands':commands,'optimizer_updates':0,'asset_scoring_done':False}
    write_json(out/'check.json',result);print(json.dumps({k:v for k,v in result.items() if k!='commands'}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--results',required=True);p.add_argument('--out',required=True);a=p.parse_args();main(a.data,a.results,a.out)
