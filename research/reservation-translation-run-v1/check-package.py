from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
P=L/'queue-package-v1';P.mkdir(exist_ok=False)
names=['reservation_queue.py','queue_cli.py','reservation_model.py','reservation_io.py','reservation_infer.py','protocol_contract.py']
for name in names:shutil.copyfile(L/name,P/name)
shutil.copyfile(L/'runs/core-v2/sft-continuous/model.pt',P/'model.pt');shutil.copyfile(L/'runs/queue-v2/inputs.jsonl',P/'inputs.jsonl')
(P/'README.md').write_text('# 可恢复输入专用队列包\n\n包含一个仅训练12步的原创SFT模型和16条诊断输入，无真值/生成器/训练器/评分器。联合率0/16，不是可用翻译系统。使用已有PyTorch CPU环境。python -B -X utf8 audit_entry.py --model model.pt --inputs inputs.jsonl --out queue --batch-size 4 --max-batches 1；去掉max-batches后续跑。完成后再运行不会加载模型或新增推理。\n',encoding='utf8',newline='\n')
(P/'audit_entry.py').write_text('''import importlib.util,json,runpy,sys
names=['reservation_data','reservation_render','reservation_train','reservation_score','reservation_report']
assert all(importlib.util.find_spec(name) is None for name in names)
runpy.run_path('queue_cli.py',run_name='__main__')
assert all(name not in sys.modules for name in names)
print(json.dumps({'generator_renderer_trainer_semantic_scorer_reporter_imported':False}))
''',encoding='utf8',newline='\n')
def lock(p,root):return {'path':p.relative_to(root).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
files=[lock(p,P) for p in sorted(P.iterdir())]
(P/'manifest.json').write_text(json.dumps({'files':files,'truth_included':False,'input_rows':16},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
archive=L/'queue-package-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(P.iterdir()):
        info=zipfile.ZipInfo(p.name,date_time=(2026,10,25,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,p.read_bytes())
outside=Path(tempfile.mkdtemp(prefix='llm-zero-translation156-queue-'))
with zipfile.ZipFile(archive) as z:
    assert all('/' not in n and '\\' not in n for n in z.namelist());z.extractall(outside);members=len(z.namelist())
for row in files:assert lock(outside/row['path'],outside)==row
env=os.environ.copy();env.pop('PYTHONPATH',None);env['PYTHONNOUSERSITE']='1';env['PYTHONDONTWRITEBYTECODE']='1'
base=[sys.executable,'-B','-X','utf8','audit_entry.py','--model','model.pt','--inputs','inputs.jsonl','--batch-size','4']
reports=[]
for label,folder,extra in [('first','partial',['--max-batches','1']),('relocated','relocated',[]),('repeat','relocated',[])]:
    if label=='relocated':shutil.copytree(outside/'partial',outside/'relocated')
    proc=subprocess.run(base+['--out',folder]+extra,cwd=outside,env=env,capture_output=True)
    (D/('outside-'+label+'.log')).write_bytes(proc.stdout+proc.stderr);assert proc.returncode==0,proc.stderr.decode('utf8','replace')
    outputs=proc.stdout.decode('utf8').splitlines();report=json.loads(outputs[0]);reports.append(report)
assert reports[0]['new_batches']==1 and reports[0]['summary']['pending_rows']==12
assert reports[1]['new_batches']==3 and reports[1]['summary']['pending_rows']==0
assert not reports[2]['model_loaded'] and reports[2]['new_calls']=={} and reports[2]['new_batches']==0
assert (outside/'relocated/responses.jsonl').read_bytes()==(L/'runs/queue-v2/continuous/responses.jsonl').read_bytes()
result={'passed':True,'archive':lock(archive,R),'members':members,'files_verified':len(files),'outside':str(outside),
        'responses_equal_bytes':16,'copied_partial_queue_resumed':True,'completed_reopen_no_model_load':True,
        'no_generator_renderer_trainer_scorer_reporter_import':True,'invocations':reports,
        'observed_committed_calls':reports[1]['summary']['calls_committed'],'neural_backward_calls':0,'updates':0}
(D/'package-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'passed':True,'members':members,'outside':str(outside),'rows_equal':16,'updates':0}))
