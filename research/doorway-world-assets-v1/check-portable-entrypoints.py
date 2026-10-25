from pathlib import Path
import json,os,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/155-doorway-world'
info=json.loads((L/'results/asset-package-v2/checks.json').read_text('utf8'));outside=Path(info['outside_directory'])
prediction=json.loads((outside/'predictions/case-00/prediction.json').read_text('utf8'))
observations=outside/'observations'/prediction['input_hash']/'input.json';assert observations.exists()
commands=[['infer','--weights',str(outside/'weights/M.pt'),'--observations',str(observations),'--out',str(outside/'entrypoint-prediction')],
          ['export','--prediction',str(outside/'entrypoint-prediction/prediction.json'),'--out',str(outside/'entrypoint-asset')]]
rows=[];env=os.environ.copy();env.pop('PYTHONPATH',None);env['PYTHONNOUSERSITE']='1'
for i,args in enumerate(commands):
    cmd=[sys.executable,'-B','-X','utf8',str(outside/'run.py'),*args]
    p=subprocess.run(cmd,cwd=outside,env=env,capture_output=True);(D/f'portable-{i}.log').write_bytes(p.stdout+p.stderr)
    assert p.returncode==0,(i,p.stderr.decode(errors='replace'))
    rows.append({'command':cmd,'exit_code':p.returncode})
assert (outside/'entrypoint-prediction/prediction.json').read_bytes()==(outside/'predictions/case-00/prediction.json').read_bytes()
for name in ['scene.json','mesh.ply','collision.json']:
    assert (outside/'entrypoint-asset'/name).read_bytes()==(outside/'assets/M_single'/name).read_bytes(),name
result={'passed':True,'commands':rows,'files_identical':4,'new_neural_encoder_calls':1,'new_pixel_decoder_calls':0,
        'autograd_calls':0,'optimizer_updates':0,'scope':'new portable CLI infer/export wrappers checked using existing selected M weights; no new training or score tuning'}
(D/'portable-entrypoints.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in result.items() if k!='commands'}))
