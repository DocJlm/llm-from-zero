"""Check source identities and reading scopes; file existence never creates reading credit."""
from pathlib import Path
from collections import Counter
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];O=R/'research/chatglm-primary-v1';C=R/'.references/chatglm-primary-v1'
sha=lambda b:hashlib.sha256(b).hexdigest()
read=lambda p:json.loads(p.read_bytes())
write=lambda p,v:p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
manifest=R/'research/manifests/chatglm-primary-v1.json';m=read(manifest)
assert len(m['sources'])==58
success=[s for s in m['sources'] if s.get('status')==200];failures=[s for s in m['sources'] if s.get('status')!=200]
assert len(success)==57 and len(failures)==1
assert failures[0]['error']=='HTTP Error 404: Not Found' and failures[0]['requested_path'].endswith('/ChatGLM2-6B/LICENSE')
assert not (R/failures[0]['requested_path']).exists()
for s in success:
    p=R/s['path'];b=p.read_bytes();assert len(b)==s['bytes'] and sha(b)==s['sha256'],s['path']
assert len({s['path'] for s in success})==57
pages=[json.loads(l) for l in (R/'research/reading/chatglm-v2-pages.jsonl').read_text(encoding='utf-8').splitlines()]
assert [p['page'] for p in pages]==list(range(1,20))
for p,original in zip(pages,m['pages']):
    assert p['status']=='full_text_read' and len(p['note'])>50
    b=(R/original['path']).read_bytes();assert sha(b)==original['sha256']==p['extracted_text_sha256'] and len(b)==original['bytes']
images=read(O/'visual-reading.json');assert len(images)==10
assert [x['page'] for x in images]==[2,3,4,5,7,8,9,10,11,12]
for im in images:
    b=(R/im['path']).read_bytes();assert im['actually_viewed'] and b[:8]==b'\x89PNG\r\n\x1a\n' and len(b)==im['bytes'] and sha(b)==im['sha256']
assert sum(p['png_actually_viewed'] for p in pages)==10
records=[json.loads(l) for l in (R/'research/reading/chatglm-primary-files-v1.jsonl').read_text(encoding='utf-8').splitlines()]
counts=Counter(r['status'] for r in records)
assert counts=={'full_text_read':18,'full_text_via_verified_baseline_and_diff':3,'selected_ranges_read':9,'duplicate':4}
for row in records:
    b=(R/row['cache']).read_bytes();assert sha(b)==row['sha256'] and len(b.decode('utf-8').splitlines())==row['lines']
    assert len(row['note'])>30 and row['upstream_code_executed'] is False
    for lo,hi in row.get('line_ranges',[]):assert 1<=lo<=hi<=row['lines']
    if row['status']=='duplicate':assert b==(R/row['baseline']).read_bytes()
    elif 'baseline' in row:assert (R/row['baseline']).exists()
base=read(C/'hf/glm-4-9b-chat/tokenizer_config.json');long=read(C/'hf/glm-4-9b-chat-1m/tokenizer_config.json')
assert len(base)==len(long)==12 and set(base)==set(long)
assert {k for k in base if base[k]!=long[k]}=={'model_max_length','chat_template'}
assert base['model_max_length']==128000 and long['model_max_length']==1024000
historical=read(O/'prior-reading-reconciliation.json');assert historical['record_count']==45 and historical['new_full_reading_credit']==0
assert Counter(r['status'] for r in historical['records'])=={'full_text_read':44,'duplicate':1}
assert sha((R/historical['source']).read_bytes())==historical['source_sha256']
case=read(R/'labs/128-chatglm-context-budget/case-v1.json')
models={x['resolved_repository'].split('/')[-1]:x for x in m['model_entrypoints']}
for r in case['releases']:
    model=models[r['id']];assert r['source']['repository']==model['resolved_repository'] and r['source']['revision']==model['revision']
    config=read(C/'hf'/r['id']/'config.json');assert config['torch_dtype']==r['declared_dtype']
    assert r['source']['config_url']==f"https://huggingface.co/{model['resolved_repository']}/resolve/{model['revision']}/config.json"
planned_lengths=[512,2048,8192,32768,65536,126976];extra=[262144,524288,1000000]
assert max(planned_lengths)+256<=128000 and max(extra)+256<=1024000
planned_cells=(2*len(planned_lengths)+len(extra))*2*3;assert planned_cells==90
assert 2*40*131072*2*128*2==5368709120 and 2*40*1048576*4*128*2==85899345920
inventory=[]
for p in sorted(C.rglob('*')):
    if p.is_file():
        b=p.read_bytes();inventory.append({'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':sha(b)})
assert len(inventory)==91 and not any(p['path'].endswith(('.safetensors','.pt','.bin.index.json')) for p in inventory)
if 'cache_inventory' in m:assert m['cache_inventory']==inventory
else:m['cache_inventory']=inventory;write(manifest,m)
assert not subprocess.check_output(['git','ls-files','--','.references/'],cwd=R)
subprocess.run(['git','check-ignore','-q',str(C/'paper-v2/paper.pdf')],cwd=R,check=True)
report={'passed':True,'scope':'identities, declared reading records and authored arithmetic, not new semantic reading or model execution',
 'http_attempts':58,'http_successes':57,'retained_unavailable':failures,'cache_files_verified':91,'paper_pages':19,'paper_figures_actually_viewed':4,'paper_tables_actually_viewed':10,
 'visual_pngs':10,'file_reading_status_counts':dict(counts),'prior_records_reconciled':45,'prior_new_reading_credit':0,
 'same_author_arithmetic':{'83.3_divided_by_86.4_percent':83.3/86.4*100,'31.49_to_44.62_relative_percent':(44.62/31.49-1)*100,'planned_cells':planned_cells,'planned_warmups':90,'planned_measured_runs':270},
 'model_or_tokenizer_executions':0,'upstream_cache_ignored':True}
write(O/'primary-check.json',report)
print(json.dumps({k:v for k,v in report.items() if k not in ['retained_unavailable','file_reading_status_counts']},ensure_ascii=False))
