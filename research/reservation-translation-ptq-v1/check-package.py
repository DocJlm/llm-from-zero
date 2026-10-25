from pathlib import Path
from collections import Counter
import hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
P=L/'ptq-package-v1';P.mkdir(exist_ok=False)
files=['reservation_backend_queue.py','backend_queue_cli.py','reservation_backend.py','reservation_quant_read.py','reservation_queue.py','reservation_model.py','reservation_io.py',
       'reservation_infer.py','reservation_fusion.py','reservation_fusion_io.py','reservation_candidates.py','protocol_contract.py','backend_probe_cli.py','reservation_memory.py']
for name in files:shutil.copyfile(L/name,P/name)
shutil.copyfile(L/'runs/core-v2/sft-continuous/model.pt',P/'base.pt');shutil.copyfile(L/'runs/fusion-v1/continuous/model.pt',P/'fusion.pt')
for kind in ['base','fusion']:
    for bits in [4,8]:shutil.copyfile(L/'ptq-v1'/kind/f'int{bits}/selected.qpack',P/f'{kind}{bits}.qpack')
shutil.copyfile(L/'runs/fusion-eval-v1/inputs.jsonl',P/'inputs.jsonl');shutil.copyfile(L/'runs/fusion-eval-v1/neural-candidates.jsonl',P/'candidates.jsonl')
(P/'README.md').write_text('# FP32与教学量化输入专用包\n\n包含SFT/F原始小模型、四份int4/int8存储包及16条无真值输入。所有后端回读为FP32计算，不是原生低比特加速。候选沿用原FP32提供者输出。无量化写入器、校准器、训练器、生成器或语义评分器。用audit_entry.py包装backend_queue_cli.py；完成队列复开不加载模型。所有模型仅短诊断，联合率仍0/16，不能称量化无损。\n',encoding='utf8',newline='\n')
(P/'audit_entry.py').write_text('''import importlib.util,json,runpy,sys
forbidden=['reservation_quant_pack','reservation_ptq_calibrate','reservation_train','reservation_fusion_train','reservation_data','reservation_render','reservation_score','reservation_report','reservation_backend_report']
assert all(importlib.util.find_spec(name) is None for name in forbidden)
runpy.run_path('backend_queue_cli.py',run_name='__main__')
assert all(name not in sys.modules for name in forbidden)
print(json.dumps({'writer_calibration_training_generator_scorer_imported':False}))
''',encoding='utf8',newline='\n')
def lock(p,base):return {'path':p.relative_to(base).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
locks=[lock(p,P) for p in sorted(P.iterdir())]
(P/'manifest.json').write_text(json.dumps({'files':locks,'truth_included':False,'native_low_bit_execution':False,'input_rows':16},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
archive=L/'ptq-package-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(P.iterdir()):
        info=zipfile.ZipInfo(p.name,date_time=(2026,10,26,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,p.read_bytes())
outside=Path(tempfile.mkdtemp(prefix='llm-zero-translation156-ptq-'))
with zipfile.ZipFile(archive) as z:
    assert all('/' not in n and '\\' not in n for n in z.namelist());z.extractall(outside);members=len(z.namelist())
for row in locks:assert lock(outside/row['path'],outside)==row
env=os.environ.copy();env.pop('PYTHONPATH',None);env['PYTHONNOUSERSITE']='1';env['PYTHONDONTWRITEBYTECODE']='1'
cases=[('base-fp32','base','base.pt'),('base-int4','ptq-base','base4.qpack'),('base-int8','ptq-base','base8.qpack'),
       ('fusion-fp32','fusion','fusion.pt'),('fusion-int4','ptq-fusion','fusion4.qpack'),('fusion-int8','ptq-fusion','fusion8.qpack')]
reports={};calls=Counter()
for name,backend,model in cases:
    base=[sys.executable,'-B','-X','utf8','audit_entry.py','--backend',backend,'--model',model,'--inputs','inputs.jsonl','--batch-size','4']
    if backend.endswith('fusion'):base+=['--candidates','candidates.jsonl']
    values=[]
    for stage,folder,extra in [('first',name+'-partial',['--max-batches','1']),('relocated',name+'-relocated',[]),('reopen',name+'-relocated',[])]:
        if stage=='relocated':shutil.copytree(outside/(name+'-partial'),outside/(name+'-relocated'))
        process=subprocess.run(base+['--out',folder]+extra,cwd=outside,env=env,capture_output=True)
        (D/('outside-'+name+'-'+stage+'.log')).write_bytes(process.stdout+process.stderr);assert process.returncode==0,process.stderr.decode('utf8','replace')
        value=json.loads(process.stdout.decode('utf8').splitlines()[0]);values.append(value);calls.update(value['new_calls'])
    assert values[0]['new_batches']==1 and values[1]['new_batches']==3 and values[1]['summary']['pending_rows']==0
    assert values[2]['new_calls']=={} and not values[2]['model_loaded']
    assert (outside/(name+'-relocated')/'responses.jsonl').read_bytes()==(L/'runs/ptq-probes-v1'/name/'queue/responses.jsonl').read_bytes()
    reports[name]={'rows_equal':16,'partial_copied_to_new_directory':True,'completed_reopen_no_inference':True,'invocations':values}
result={'passed':True,'archive':lock(archive,R),'members':members,'files_verified':len(locks),'outside':str(outside),'backends':reports,
        'new_model_input_rows':96,'actual_calls':dict(calls),'forbidden_imports_absent':True,'native_low_bit_execution':False,'neural_backward_calls':0,'updates':0}
(D/'package-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps({'passed':True,'members':members,'outside':str(outside),'rows':96}))
