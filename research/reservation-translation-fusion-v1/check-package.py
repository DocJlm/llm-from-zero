from pathlib import Path
from collections import Counter
import hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
P=L/'fusion-package-v1';P.mkdir(exist_ok=False)
files=['reservation_candidates.py','candidate_cli.py','reservation_queue.py','queue_cli.py','reservation_model.py','reservation_io.py','reservation_infer.py','protocol_contract.py',
       'reservation_fusion_io.py','reservation_fusion.py','fusion_infer_cli.py']
for name in files:shutil.copyfile(L/name,P/name)
for mode in ['teacher','sft','doff','don']:shutil.copyfile(L/'runs/core-v2'/(mode+'-continuous')/'model.pt',P/(mode+'.pt'))
shutil.copyfile(L/'runs/fusion-v1/continuous/model.pt',P/'fusion.pt')
shutil.copyfile(L/'runs/fusion-eval-v1/inputs.jsonl',P/'inputs.jsonl')
(P/'README.md').write_text('# 四候选与融合输入专用包\n\n四个提供者和融合模型均为原创12步诊断，联合率0/16。包中只有模型、16条输入、候选/推理代码，没有真值、生成器、训练器或语义评分器。先运行audit_entry.py candidate_cli.py generate，再运行audit_entry.py fusion_infer_cli.py；参数见工具help。候选生成与融合成本分别记录，不把复用当新生成。需要已有PyTorch CPU环境。\n',encoding='utf8',newline='\n')
(P/'audit_entry.py').write_text('''import importlib.util,json,runpy,sys
forbidden=['reservation_data','reservation_render','reservation_train','reservation_fusion_train','reservation_score','reservation_report']
assert all(importlib.util.find_spec(name) is None for name in forbidden)
entry=sys.argv.pop(1)
assert entry in {'candidate_cli.py','fusion_infer_cli.py'}
runpy.run_path(entry,run_name='__main__')
assert all(name not in sys.modules for name in forbidden)
print(json.dumps({'generator_trainer_semantic_scorer_imported':False}))
''',encoding='utf8',newline='\n')
def lock(p,base):return {'path':p.relative_to(base).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
locks=[lock(p,P) for p in sorted(P.iterdir())]
(P/'manifest.json').write_text(json.dumps({'files':locks,'truth_included':False,'model_count':5,'input_rows':16},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
archive=L/'fusion-package-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(P.iterdir()):
        info=zipfile.ZipInfo(p.name,date_time=(2026,10,25,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,p.read_bytes())
outside=Path(tempfile.mkdtemp(prefix='llm-zero-translation156-fusion-'))
with zipfile.ZipFile(archive) as z:
    assert all('/' not in name and '\\' not in name for name in z.namelist());z.extractall(outside);members=len(z.namelist())
for row in locks:assert lock(outside/row['path'],outside)==row
env=os.environ.copy();env.pop('PYTHONPATH',None);env['PYTHONNOUSERSITE']='1';env['PYTHONDONTWRITEBYTECODE']='1'
def invoke(label,args):
    command=[sys.executable,'-B','-X','utf8','audit_entry.py',*args]
    proc=subprocess.run(command,cwd=outside,env=env,capture_output=True);(D/(label+'.log')).write_bytes(proc.stdout+proc.stderr)
    assert proc.returncode==0,proc.stderr.decode('utf8','replace')
    return json.loads(proc.stdout.decode('utf8').splitlines()[0])
def readrows(path):return [json.loads(s) for s in path.read_text('utf8').splitlines() if s]
def writerows(path,rows):
    with path.open('x',encoding='utf8',newline='\n') as f:
        for row in rows:f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+'\n')
generate=['candidate_cli.py','generate','--inputs','inputs.jsonl','--models','teacher.pt','sft.pt','doff.pt','don.pt','--out','candidates']
first=invoke('outside-candidates',generate);assert first['new_provider_rows']==64
actual=readrows(outside/'candidates/candidates.jsonl');expected=readrows(L/'runs/fusion-eval-v1/neural-candidates.jsonl');assert actual==expected
repeat=invoke('outside-candidates-repeat',generate);assert repeat['new_provider_rows']==0 and all(c=={} for c in repeat['new_provider_calls'])
fusion=invoke('outside-fusion',['fusion_infer_cli.py','--model','fusion.pt','--inputs','inputs.jsonl','--candidates','candidates/candidates.jsonl','--out','fused'])
assert (outside/'fused/responses.jsonl').read_bytes()==(L/'runs/fusion-eval-v1/fusion_neural-responses.jsonl').read_bytes()
rows=readrows(outside/'inputs.jsonl')
for i,(row,candidate) in enumerate(zip(rows,actual)):row['id']=candidate['id']='renamed-'+str(i)
writerows(outside/'renamed-inputs.jsonl',rows);writerows(outside/'renamed-candidates.jsonl',actual)
renamed=invoke('outside-fusion-renamed',['fusion_infer_cli.py','--model','fusion.pt','--inputs','renamed-inputs.jsonl','--candidates','renamed-candidates.jsonl','--out','renamed'])
assert [{k:v for k,v in r.items() if k!='id'} for r in readrows(outside/'renamed/responses.jsonl')]==[{k:v for k,v in r.items() if k!='id'} for r in readrows(outside/'fused/responses.jsonl')]
calls=Counter()
for c in first['new_provider_calls']:calls.update(c)
fusion_calls=Counter(fusion['calls']);fusion_calls.update(renamed['calls'])
result={'passed':True,'archive':lock(archive,R),'members':members,'files_verified':len(locks),'outside':str(outside),
        'new_provider_input_rows':64,'provider_calls':dict(calls),'candidate_rows_equal':16,'provider_reopen_new_rows':0,
        'fusion_rows_equal_bytes':16,'renamed_fusion_rows_equal_except_ID':16,'fusion_calls':dict(fusion_calls),
        'forbidden_imports_absent':True,'neural_backward_calls':0,'updates':0,'scope':'fresh four-provider generation and fusion outside project, then candidate reuse and renamed IDs'}
(D/'package-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'passed':True,'members':members,'outside':str(outside),'new_provider_rows':64,'fusion_rows':32}))
