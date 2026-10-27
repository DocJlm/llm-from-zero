from pathlib import Path
import hashlib,json,shutil,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/155-doorway-world/seed-spatial-v1'
sys.path.insert(0,str(L));from common import identity
base=L/'reference-run';root=D/'control-cases-v2';root.mkdir();records=[]
def verify(path):return subprocess.run([sys.executable,'-B','-X','utf8',str(L/'verify_saved.py'),str(path)],cwd=R,capture_output=True)
def rewrite(path,name,change):
    obj=json.loads((path/name).read_bytes());change(obj)
    (path/name).write_text(json.dumps(obj,ensure_ascii=False,allow_nan=True)+'\n',encoding='utf-8')
def rehash(path,name):
    rewrite(path,'manifest.json',lambda obj:obj['outputs'].__setitem__(name,identity(path/name)))
def case(name,mutation):
    path=root/name;shutil.copytree(base,path);mutation(path);run=verify(path)
    (root/(name+'.log')).write_bytes(run.stdout+run.stderr)
    assert run.returncode!=0,name
    records.append({'name':name,'exit_code':run.returncode,'rejected':True})
case('missing-result',lambda p:(p/'mechanisms.json').unlink())
case('extra-output',lambda p:(p/'extra.txt').write_text('extra',encoding='utf-8'))
case('corrupt-json',lambda p:(p/'mechanisms.json').write_text('{',encoding='utf-8'))
case('hash-only-tamper',lambda p:rewrite(p,'mechanisms.json',lambda o:o.__setitem__('groups',9)))
def changed_number(p):
    rewrite(p,'mechanisms.json',lambda o:o.__setitem__('numeric_cells',499));rehash(p,'mechanisms.json')
case('rehash-wrong-number',changed_number)
def wrong_count(p):
    rewrite(p,'mechanisms.json',lambda o:o.__setitem__('groups',9));rehash(p,'mechanisms.json')
case('rehash-wrong-count',wrong_count)
def bool_count(p):
    rewrite(p,'mechanisms.json',lambda o:o['actual_execution'].__setitem__('neural_model_calls',False));rehash(p,'mechanisms.json')
case('rehash-bool-for-integer',bool_count)
def omitted_group(p):
    rewrite(p,'mechanisms.json',lambda o:o['checks'].pop(2));rehash(p,'mechanisms.json')
case('rehash-missing-group',omitted_group)
def added_field(p):
    rewrite(p,'summary.json',lambda o:o.__setitem__('extra',1));rehash(p,'summary.json')
case('rehash-extra-field',added_field)
def nan(p):
    rewrite(p,'mechanisms.json',lambda o:o.__setitem__('numeric_cells',float('nan')));rehash(p,'mechanisms.json')
case('rehash-nan',nan)
def overflow(p):
    text=(p/'mechanisms.json').read_text('utf-8');text=text.replace('"numeric_cells": 498','"numeric_cells": 1e999')
    assert '1e999' in text;(p/'mechanisms.json').write_text(text,encoding='utf-8');rehash(p,'mechanisms.json')
case('rehash-overflow-float',overflow)
def duplicate(p):
    path=p/'summary.json';text=path.read_text('utf-8');path.write_text(text.replace('{','{"groups": 20,',1),encoding='utf-8');rehash(p,'summary.json')
case('rehash-duplicate-key',duplicate)
case('wrong-source-identity',lambda p:rewrite(p,'manifest.json',lambda o:o['sources']['run.py'].__setitem__('sha256','0'*64)))
before={p.name:identity(p) for p in base.iterdir()}
overwrite=subprocess.run([sys.executable,'-B',str(L/'run.py'),'--out',str(base)],capture_output=True)
assert overwrite.returncode and before=={p.name:identity(p) for p in base.iterdir()}
(root/'overwrite.log').write_bytes(overwrite.stdout+overwrite.stderr)
optimized=subprocess.run([sys.executable,'-O','-B',str(L/'run.py'),'--out',str(root/'optimized-output')],capture_output=True)
assert optimized.returncode and not (root/'optimized-output').exists()
(root/'optimized.log').write_bytes(optimized.stdout+optimized.stderr)
assert verify(base).returncode==0
out={'passed':True,'tampered_record_cases':records,'overwrite_refused_without_changes':True,
     'disabled_assertions_refused_before_output':True,'original_record_still_passes':True,'neural_model_calls':0}
with (D/'companion-controls-v2.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2);f.write('\n')
print(json.dumps({'passed':True,'tampered_cases':len(records),'overwrite_refused':True,'optimized_execution_refused':True}))
