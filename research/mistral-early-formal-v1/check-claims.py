from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def ident(p):
 b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def check(rows):
 for x in rows:
  now=ident(R/x['path']);assert now['bytes']==x['bytes'] and now['sha256']==x['sha256'],x['path']
 return len(rows)
tables={x['name']:x for x in read(R/'research/mistral-intake-v1/selected-cells.json')['tables']}
assert tables['mistral_arch']['rows']['model']==[4096,32,128,14336,32,8,4096,8192,32000]
assert tables['mixtral_arch']['rows']['model']==[4096,32,128,14336,32,8,32768,32000,8,2]
m7=tables['mistral_table2'];a=m7['rows']['Mistral7B'];b=m7['rows']['Llama2-13B']
assert sum(x>y for x,y in zip(a,b))==11
assert [(k,x,y) for k,x,y in zip(m7['labels'],a,b) if x<y]==[('NQ',28.8,29.0)]
mix=tables['mixtral_table2'];a=mix['rows']['Mixtral8x7B'];b=mix['rows']['Llama2-70B']
assert sum(x>y for x,y in zip(a,b))==9
assert [k for k,x,y in zip(mix['labels'],a,b) if x<y]==['HellaSwag','WinoGrande','TriviaQA']
assert all(x!=y for x,y in zip(m7['rows']['Mistral7B'],mix['rows']['Mistral7B']))
text=(R/'docs/zh-cn/papers/mixtral.md').read_text('utf8')
for name in ['MMLU','HellaSwag','WinoGrande','TriviaQA','HumanEval','GSM8K']:
 i=mix['labels'].index(name);assert f'| {name} | {b[i]} | {a[i]} |' in text
bold=tables['mixtral_BOLD']['rows'];x=bold['Mixtral8x7B'];y=bold['Llama2-70B']
assert [sum(x[i]>y[i] for i in range(0,10,2)),sum(x[i]<y[i] for i in range(0,10,2)),sum(x[i]==y[i] for i in range(0,10,2))]==[3,1,1]
assert [sum(x[i]>y[i] for i in range(1,10,2)),sum(x[i]<y[i] for i in range(1,10,2))]==[3,2]
shared=2*32000*4096+32*(4096**2*2+4096*1024*2)+65*4096+32*4096*8
assert shared==1605636096
expert=3*4096*14336;assert expert==176160768
assert shared+32*8*expert==46702792704 and shared+32*2*expert==12879925248
assert [2*32*s*h*128*2//(1024**2) for s,h in [(4096,8),(32768,8),(32768,32)]]==[512,4096,16384]
old=read(R/'research/manifests/mistral-intake-v1.json')
source_count=check(old['primary_sources']+old['connector_responses']+old['derived_files'])
old=read(R/'research/manifests/mistral-early-code-v1.json')
code_count=check(old['code_files']+old['HF_metadata_and_files']+old['images']+old['discovery_responses'])
lab=read(R/'research/manifests/label-window-cpu-v1.json');lab_files=check(lab['Lab_files'])
sys.path.insert(0,str(R/'labs/160-label-window'));from verify_saved import verify
verified=verify(R/'labs/160-label-window/reference-run');assert verified['passed']
row={'passed':True,'adopted_numeric_checks':['two_architecture_tables','7B11of12_and_NQ_exception','Mixtral9of12_and_three_exceptions','same_name7B12changed_cells','six_displayed_benchmark_rows','BOLD_direction_counts','shared_and_expert_parameter_counts','three_KV_budgets'],
 'original_source_records':source_count,'code_source_records':code_count,'CPU_Lab_files_preserved':lab_files,'CPU_reference_verified':verified,
 'primary_reading_credit':0,'paper_benchmarks_reproduced':False,
 'page_provenance':{'models/mistral-early':['mistral-intake-v1','mistral-early-code-v1','label-window-cpu-v1'],'papers/mistral-7b':['mistral7b-v1','85448190c8cecaa746e6153020fc7f80bc65b160','27d67f1b5f57dc0953326b2601d68371d40ea8da'],
 'papers/mixtral':['mixtral-v1','eb3d6c271eedd52a30e9d2125c959b97a36d9f72','fc7ac94680e38d7348cfa806e51218e6273104b0'],'labs/label-window':['label-window-cpu-v1','labs/160-label-window/DESIGN.md']}}
with (D/'claims-check.json').open('x',encoding='utf8') as f:json.dump(row,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'source_records':source_count+code_count,'CPU_Lab_files_preserved':lab_files,'numeric_groups':8}))
