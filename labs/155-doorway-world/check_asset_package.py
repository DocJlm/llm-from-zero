import argparse,concurrent.futures,json,os,shutil,subprocess,sys,tempfile,zipfile
from pathlib import Path
from doorway_world.io import read_json,write_json,digest,lock

def main(core,assets,out):
    lab=Path(__file__).resolve().parent;repo=lab.parents[1];core=Path(core).resolve();assets=Path(assets).resolve();out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False)
    package=out/'package';package.mkdir();old=read_json(core/'package/manifest.json')
    for row in old['files']:
        if row['path']=='cli.py':continue
        p=core/'package'/row['path'];assert digest(p)==row['sha256'];dest=package/row['path'];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
    for name in ['__init__.py','decode.py','reader.py','render.py','spatial.py','surface.py','collision.py']:
        dest=package/'doorway_assets'/name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(lab/'doorway_assets'/name,dest)
    shutil.copyfile(lab/'asset_bundle_cli.py',package/'run.py');shutil.copyfile(repo/'LICENSE.md',package/'BOOK-LICENSE.txt')
    names=['M_single','M_dual0','M_dual1','S_single']
    for name in names:shutil.copytree(assets/'assets'/name,package/'assets'/name)
    for i in range(6):shutil.copytree(core/f'package/outputs/case-{i:02d}',package/f'predictions/case-{i:02d}')
    (package/'ASSETS.txt').write_text('Lab155 original diagnostic assets. Geometry/albedo from predicted parameters; fixed box decoder is a disclosed prior.\n'
        'M/S selected step0; V selected step12. These are not full training quality results.\n'
        'Use python run.py render --asset assets/M_dual1 --targets targets.json --out rendered.\n'
        'Inference and export are available. Training and truth-based score commands are omitted.\n'
        'BVH derives from same-project Lab154 spatial.py; all original project material keeps BOOK-LICENSE.txt.\n'
        'No external PLY checker, data generator, truth, or training engine is bundled.\n',encoding='utf8')
    (package/'README.txt').write_text('Lab155 portable diagnostic inference and persistent assets.\n'
        'Run python run.py --help for infer, export and render. See ASSETS.txt for the output contract and limitations.\n'
        'All included weights are original short diagnostic results, not pretrained upstream models.\n',encoding='utf8')
    for p in package.rglob('*'):
        assert not any(x in p.parts for x in ['truth','geometry.py','data.py','learning.py','score.py','plyfile.py'])
    files=[lock(p,package) for p in sorted(package.rglob('*')) if p.is_file()]
    write_json(package/'manifest.json',{'format':'doorway-asset-package-v1','files':files,'truth_or_generator_included':False,
        'external_PLY_checker_included':False,'source':'original Lab155 diagnostic results; source license retained'})
    archive=out/'doorway-assets-v1.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(package.rglob('*')):
            if p.is_file():
                info=zipfile.ZipInfo(p.relative_to(package).as_posix(),(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
                z.writestr(info,p.read_bytes(),compresslevel=6)
    outside=Path(tempfile.mkdtemp(prefix='llm-zero-doorway155-assets-')).resolve()
    with zipfile.ZipFile(archive) as z:
        for n in z.namelist():assert (outside/n).resolve().is_relative_to(outside)
        z.extractall(outside)
    for row in files:assert digest(outside/row['path'])==row['sha256']
    def run(name):
        cmd=[sys.executable,'-B','-X','utf8',str(outside/'run.py'),'render','--asset',str(outside/'assets'/name),
             '--targets',str(outside/'targets.json'),'--out',str(outside/'reconstructed'/name)]
        env=os.environ.copy();env.pop('PYTHONPATH',None);env['PYTHONNOUSERSITE']='1'
        p=subprocess.run(cmd,cwd=outside,env=env,capture_output=True);log=out/(name+'.log');log.write_bytes(p.stdout+p.stderr)
        if p.returncode:raise RuntimeError(f'See {log}')
        expected=assets/'renders'/name;actual=outside/'reconstructed'/name;count=0
        for f in sorted(expected.iterdir()):
            assert f.read_bytes()==(actual/f.name).read_bytes(),(name,f.name);count+=1
        receipt=read_json(actual/'renders.json');assert receipt['triangle_render_calls']==16 and receipt['neural_forwards']==0
        print('Outside asset '+name+' matched',flush=True)
        return {'asset':name,'exit_code':p.returncode,'command':cmd,'files_identical':count,'triangle_render_calls':16}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:rows=list(pool.map(run,names))
    result={'passed':True,'archive':str(archive),'archive_sha256':digest(archive),'package_members':len(files)+1,
            'outside_directory':str(outside),'comparisons':rows,'matched_output_files':sum(r['files_identical'] for r in rows),
            'triangle_render_calls':64,'new_neural_calls':0,'optimizer_updates':0,'truth_or_generator_included':False,
            'runtime':'existing Python/NumPy/Pillow reused; no original Lab input/source read by replay',
            'network_guard':'Python socket interception only, not an OS sandbox'}
    write_json(out/'checks.json',result);print(json.dumps({k:v for k,v in result.items() if k!='comparisons'}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--core',required=True);p.add_argument('--assets',required=True);p.add_argument('--out',required=True);a=p.parse_args();main(a.core,a.assets,a.out)
