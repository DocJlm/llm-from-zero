from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';sys.path.insert(0,str(L))
from reservation_io import read_jsonl
from reservation_score import score_dataset,summarize,group_bootstrap
P=L/'scorer-package-v2';P.mkdir(exist_ok=False)
for name in ['protocol_contract.py','reservation_score.py','score_cli.py']:shutil.copyfile(L/name,P/name)
inputs=read_jsonl(L/'data-v2/diagnostic/test/inputs.jsonl');truth=read_jsonl(L/'data-v2/diagnostic/test/truth.jsonl')
controls=[{'id':r['id'],'instruction_lang':r['instruction_lang'],'response':r['reference']} for r in truth[:7]]
bad=json.loads(controls[-1]['response']);bad['qty']+=1;controls[-1]['response']=json.dumps(bad,ensure_ascii=False,sort_keys=True,separators=(',',':'))
for name,rows in [('inputs',inputs),('truth',truth),('controls',controls)]:
    with (P/(name+'.jsonl')).open('x',encoding='utf8',newline='\n') as f:
        for row in rows:f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+'\n')
(P/'README.md').write_text('# 独立评分器校验包\n\n这是含真值的评估包，controls是原创参考正对照、1条JSON数量改错和1条缺失，不是模型输出。包中不含数据生成器、神经模型或推理器。8条应得到joint=6/8，语义已识别7条，缺失1条。只1个语义组，bootstrap区间为空。\n',encoding='utf8',newline='\n')
(P/'audit_entry.py').write_text('''import importlib.util,json,runpy,sys
assert importlib.util.find_spec('reservation_data') is None
assert importlib.util.find_spec('reservation_render') is None
runpy.run_path('score_cli.py',run_name='__main__')
assert 'reservation_data' not in sys.modules and 'reservation_render' not in sys.modules
assert 'torch' not in sys.modules
print(json.dumps({'generator_imported':False,'renderer_imported':False,'torch_imported':False}))
''',encoding='utf8',newline='\n')
def lock(p,base):return {'path':p.relative_to(base).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
files=[lock(p,P) for p in sorted(P.iterdir()) if p.is_file()]
(P/'manifest.json').write_text(json.dumps({'files':files,'purpose':'scorer controls only, includes explicit truth, no translation model'},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
zip_path=L/'scorer-package-v2.zip'
with zipfile.ZipFile(zip_path,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(P.iterdir()):
        info=zipfile.ZipInfo(p.name,date_time=(2026,10,25,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,p.read_bytes())
outside=Path(tempfile.mkdtemp(prefix='llm-zero-translation156-score-'))
with zipfile.ZipFile(zip_path) as z:
    assert all('/' not in n and '\\' not in n for n in z.namelist());z.extractall(outside);members=len(z.namelist())
for row in files:assert lock(outside/row['path'],outside)==row
env=os.environ.copy();env.pop('PYTHONPATH',None);env['PYTHONNOUSERSITE']='1';env['PYTHONDONTWRITEBYTECODE']='1'
cmd=[sys.executable,'-B','-X','utf8','audit_entry.py','--inputs','inputs.jsonl','--truth','truth.jsonl','--responses','controls.jsonl','--out','results']
proc=subprocess.run(cmd,cwd=outside,env=env,capture_output=True);(D/'outside-scorer-v2.log').write_bytes(proc.stdout+proc.stderr);assert proc.returncode==0,proc.stderr.decode('utf8','replace')
expected_rows=score_dataset(inputs,truth,controls);expected={'summary':summarize(expected_rows),'bootstrap':group_bootstrap(expected_rows)}
actual=json.loads((outside/'results/summary.json').read_text('utf8'));assert actual==expected
assert actual['summary']['joint_rate']==.75 and actual['summary']['missing']==1 and actual['summary']['recognized']==7 and actual['bootstrap']['interval'] is None
actual_rows=read_jsonl(outside/'results/details.jsonl')
# JSON arrays restore as lists; protocol_contract error paths use tuples in memory.
# Compare the serialized contract, preserving every key, value and row order.
expected_json_rows=json.loads(json.dumps(expected_rows,ensure_ascii=False))
assert actual_rows==expected_json_rows
differences=[i for i,(a,b) in enumerate(zip(actual_rows,expected_rows)) if a!=b]
assert differences==[6]
assert actual_rows[6]['errors']==json.loads(json.dumps(expected_rows[6]['errors']))
with (D/'package-v1-diagnosis.json').open('x',encoding='utf8',newline='\n') as f:
    json.dump({'cause':'JSON array decodes to list, in-memory error path is tuple',
      'differing_row_indices':differences,'before_repr':repr(expected_rows[6]['errors']),
      'serialized_repr':repr(actual_rows[6]['errors']),
      'summary_unchanged':True,'correction':'compare complete JSON-normalized rows; do not weaken scorer'},f,ensure_ascii=False,indent=2)
    f.write('\n')
# IDs are join metadata; consistently renaming them changes no graded properties.
rename={r['id']:f'blind-{i}' for i,r in enumerate(inputs)}
for rows in [inputs,truth,controls]:
    for r in rows:r['id']=rename[r['id']]
renamed=score_dataset(inputs,truth,controls);assert summarize(renamed)==expected['summary']
result={'passed':True,'outside_directory':str(outside),'command':cmd,'exit_code':proc.returncode,'package':lock(zip_path,R),'members':members,'files_checked':len(files),'scores':actual,'rows_equal':8,'renamed_IDs_same_summary':True,
 'no_generator_or_renderer_or_torch_import':True,'model_outputs':False,'model_forward':0,'autograd':0,'updates':0,'scope':'scorer-only evaluation package with explicit truth and constructed controls'}
with (D/'package-checks-v2.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'members':members,'outside':str(outside),'joint_control':'.75=6/8','model_outputs':False}))
