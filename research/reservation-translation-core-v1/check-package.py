from pathlib import Path
import collections,hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
import torch

R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';sys.path.insert(0,str(L))
from reservation_io import read_jsonl
from reservation_infer import load_bundle,translate
from reservation_score import score_dataset,summarize
torch.set_num_threads(2);torch.use_deterministic_algorithms(True)
P=L/'inference-package-v1';P.mkdir(exist_ok=False)
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
def lines(p,rows):
    with p.open('x',encoding='utf8',newline='\n') as f:
        for row in rows:f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+'\n')
def lock(p,root):return {'path':p.relative_to(root).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
for name in ['reservation_model.py','reservation_io.py','reservation_infer.py','protocol_contract.py','infer_cli.py']:shutil.copyfile(L/name,P/name)
inputs=[];truth=[]
for split in ['test','ood']:
    inputs+=read_jsonl(L/'data-v2/diagnostic'/split/'inputs.jsonl');truth+=read_jsonl(L/'data-v2/diagnostic'/split/'truth.jsonl')
lines(P/'inputs.jsonl',inputs)
for mode in ['teacher','sft','doff','don']:shutil.copyfile(L/'runs/core-v2'/(mode+'-continuous')/'model.pt',P/(mode+'.pt'))
(P/'README.md').write_text('# 原创小模型输入专用包\n\n四个模型均仅训练12步，验证联合率均为0；蒸馏教师未达90%前提。输入为诊断测试8条和新条件OOD8条，非完整测试集。不含真值、渲染器、训练器或语义评分器。使用已有PyTorch 2.9.1 CPU；示例：python -B -X utf8 audit_entry.py --model sft.pt --inputs inputs.jsonl --out results。训练来源校验值仅为元数据。\n',encoding='utf8',newline='\n')
(P/'audit_entry.py').write_text('''import importlib.util,json,runpy,sys
for name in ['reservation_data','reservation_render','reservation_train','reservation_score']:
    assert importlib.util.find_spec(name) is None,name
runpy.run_path('infer_cli.py',run_name='__main__')
assert all(name not in sys.modules for name in ['reservation_data','reservation_render','reservation_train','reservation_score'])
print(json.dumps({'generator':False,'renderer':False,'trainer':False,'semantic_scorer':False}))
''',encoding='utf8',newline='\n')
files=[lock(p,P) for p in sorted(P.iterdir())]
write(P/'manifest.json',{'files':files,'truth_included':False,'models':'original twelve-step diagnostic models only','input_rows':16})
archive=L/'inference-package-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(P.iterdir()):
        info=zipfile.ZipInfo(p.name,date_time=(2026,10,25,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,p.read_bytes())
outside=Path(tempfile.mkdtemp(prefix='llm-zero-translation156-neural-'))
with zipfile.ZipFile(archive) as z:
    assert all('/' not in p and '\\' not in p for p in z.namelist());z.extractall(outside);members=len(z.namelist())
for row in files:assert lock(outside/row['path'],outside)==row
env=os.environ.copy();env.pop('PYTHONPATH',None);env['PYTHONNOUSERSITE']='1';env['PYTHONDONTWRITEBYTECODE']='1'
renamed=[dict(row,id='renamed-'+str(i)) for i,row in enumerate(inputs)];lines(outside/'renamed.jsonl',renamed)
results={};calls=collections.Counter();out_local=L/'runs/inference-v1';out_local.mkdir(exist_ok=False)
for mode in ['teacher','sft','doff','don']:
    model,vocab,bundle=load_bundle(P/(mode+'.pt'));expected=[]
    for i in range(0,len(inputs),8):expected+=translate(model,vocab,inputs[i:i+8],127)
    lines(out_local/(mode+'-responses.jsonl'),expected);calls.update(model.calls)
    graded=score_dataset(inputs,truth,expected);write(out_local/(mode+'-scores.json'),{'summary':summarize(graded),'details':graded})
    reports=[]
    for suffix,input_name in [('original','inputs.jsonl'),('renamed','renamed.jsonl')]:
        command=[sys.executable,'-B','-X','utf8','audit_entry.py','--model',mode+'.pt','--inputs',input_name,'--out',mode+'-'+suffix]
        proc=subprocess.run(command,cwd=outside,env=env,capture_output=True)
        (D/(mode+'-outside-'+suffix+'.log')).write_bytes(proc.stdout+proc.stderr)
        assert proc.returncode==0,proc.stderr.decode('utf8','replace')
        actual=read_jsonl(outside/(mode+'-'+suffix)/'responses.jsonl')
        if suffix=='original':assert actual==expected
        else:assert [{k:v for k,v in row.items() if k!='id'} for row in actual]==[{k:v for k,v in row.items() if k!='id'} for row in expected]
        report=json.loads((outside/(mode+'-'+suffix)/'report.json').read_text('utf8'))
        assert report['calls']==dict(model.calls);calls.update(report['calls']);reports.append(report)
    results[mode]={'rows_equal':16,'renamed_rows_equal_except_ID':16,'selected_step':bundle['selected_step'],
                  'summary':summarize(graded),'local_calls':dict(model.calls),'outside_reports':reports}
write(D/'package-checks.json',{'passed':True,'archive':lock(archive,R),'members':members,'verified_files':len(files),'outside':str(outside),
                             'models':results,'all_inference_calls':dict(calls),'no_generator_renderer_trainer_semantic_scorer':True,
                             'actual_model_input_rows':16*4*3,'neural_backward_calls':0,'updates':0,
                             'scope':'four diagnostic models; project, external directory and changed IDs; test8 plus condition-only OOD8'})
print(json.dumps({'passed':True,'members':members,'models':4,'rows_each':16,'runs_each':3,'outside':str(outside),'calls':dict(calls)}))
