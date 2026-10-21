"""Verify fixed identities and adopted arithmetic; do not infer reading from file presence."""
from pathlib import Path
import hashlib,json,math,re,subprocess
R=Path(__file__).resolve().parents[1];C=R/'.references/glm130b-primary-v1';O=R/'research/glm130b-primary-v1'
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda b:hashlib.sha256(b).hexdigest()
M=R/'research/manifests/glm130b-primary-v1.json';m=read(M)
pages=[json.loads(x) for x in (R/'research/reading/glm130b-v2-pages.jsonl').read_text(encoding='utf-8').splitlines()]
files=[json.loads(x) for x in (R/'research/reading/glm130b-primary-files-v1.jsonl').read_text(encoding='utf-8').splitlines()]
assert len(pages)==56 and [x['page'] for x in pages]==list(range(1,57))
assert all(x['status']=='full_text_read' and len(x['note'])>30 for x in pages)
assert sum(x['png_actually_viewed'] for x in pages)==31
for row in pages:
 assert sha((C/'paper-v2'/f'page-{row["page"]:02}.txt').read_bytes())==row['extracted_text_sha256']
 for name in row.get('viewed_images',[]):assert (R/name).is_file()
assert sum(x['status']=='full_text_read' for x in files)==15 and sum(x['status']=='selected_ranges_read' for x in files)==2
for row in files:
 p=R/row['cache'] if 'cache' in row else C/'repo'/row['path'];assert sha(p.read_bytes())==row['sha256']
for row in m['sources']:
 assert row.get('status')==200,row
 b=(R/row['path']).read_bytes();assert len(b)==row['bytes'] and sha(b)==row['sha256']
text=(C/'paper-v2/layout.txt').read_text(encoding='utf-8')
figures=set(map(int,re.findall(r'Figure\s+(\d+):',text)));tables=set(map(int,re.findall(r'Table\s+(\d+):',text)))
assert figures==tables==set(range(1,22))
# This checks coverage of the human-viewed pages; it does not itself read pixels.
for page in [2,3,5,6,7,8,9,21,22,23,25,26,27,28,29,31,39,40,41,43,44,45,46,47,48,49,50,51,54]:assert pages[page-1]['png_actually_viewed']
f=read(O/'published-facts.json');cfg=f['training_configuration']
assert cfg['nodes']*cfg['gpus_per_node']==cfg['tensor_parallel']*cfg['pipeline_parallel']*cfg['data_parallel']==768
assert cfg['micro_batch_size']*cfg['micro_batches_per_replica']*cfg['data_parallel']==cfg['global_batch_size']==4224
assert sum(cfg['layers_per_pipeline_stage'])==cfg['num_layers']==70
assert cfg['ffn_hidden_size']==8*cfg['hidden_size']//3==32768
assert cfg['short_sequence_length']*cfg['aggregated_short_samples']==cfg['sequence_length']==2048
for name,tp in [('model_glm_130b.sh',8),('model_glm_130b_int4.sh',4)]:
 s=(C/'repo/configs'/name).read_text(encoding='utf-8');assert f'MP_SIZE={tp}' in s
 for key,val in [('num-layers',70),('hidden-size',12288),('inner-hidden-size',32768),('vocab-size',150528),('num-attention-heads',96),('max-sequence-length',2048)]:assert f'--{key} {val}' in s
case=read(R/'labs/127-glm130b-gradient-shrink/case-v1.json');result=read(R/'labs/127-glm130b-gradient-shrink/results/cpu-v2/report.json');assert result['case']==case
d=128;parameters=2*262*d+256*d+64*d+4*(12*d*d+13*d)+2*d;assert parameters==901376
design=(R/'labs/127-glm130b-gradient-shrink/RESEARCH-DESIGN-V1.md').read_text(encoding='utf-8');assert str(parameters) in design and str(parameters*16) in design
lock=read(R/'labs/121-small-lm-project/source-lock-v1.json')
assert 'f54c09fd23315a6f9c86f9dc80f725de7d8f9c64' in json.dumps(lock)
assert not subprocess.check_output(['git','ls-files','--','.references/'],cwd=R)
assert subprocess.run(['git','check-ignore','-q','--','.references/glm130b-primary-v1/paper-v2/paper.pdf'],cwd=R).returncode==0
visual=[]
for row in pages:
 for name in row.get('viewed_images',[]):
  b=(R/name).read_bytes();visual.append({'page':row['page'],'path':name,'bytes':len(b),'sha256':sha(b),'actually_viewed':True})
assert len(visual)==32
(O/'visual-reading.json').write_bytes((json.dumps(visual,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
report={'passed':True,'scope':'source identities, declared actual reading coverage and selected arithmetic, not trained-model reproduction or independent review',
 'http_sources':len(m['sources']),'paper_pages':56,'numbered_figures':21,'numbered_tables':21,'visually_read_distinct_pages':31,'viewed_png_files':32,
 'full_repository_text_files':15,'selected_code_files':2,'selected_API_sections':2,'unviewed_linked_images':15,'tensorboard_events_read':False,
 'pipeline_bubble_fraction':{'numerator':7,'denominator':183,'percent':700/183},
 'DRCD_score_ratio':77.1/29.5,'DRCD_relative_increase_percent':(77.1-29.5)/29.5*100,
 'CMRC_score_ratio':55.7/16.6,'CMRC_relative_increase_percent':(55.7-16.6)/16.6*100,
 'planned_model_parameters':parameters,'planned_16P_bytes':16*parameters,'planned_primary_runs':9,'planned_optional_fp16_runs':9,
 'source_cache_ignored_and_untracked':True,'upstream_code_executed':False,'pretrained_weights_downloaded':0,'gpu_runs':0}
(O/'primary-check.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
# Preserve the initial acquisition states and add explicit current reading state.
(O/'manifest-before-reading-status.json').write_bytes(M.read_bytes())
byfile={('repo/'+x['path'] if 'path' in x else x['cache'].split('glm130b-primary-v1/',1)[1]):x['status'] for x in files}
for row in m['sources']:
 row['state_when_recorded']=row.pop('reading_state')
 short=row['path'].split('glm130b-primary-v1/',1)[1]
 row['current_reading_scope']=byfile.get(short,{'paper-v2/paper.pdf':'full_56_pages_and_all_numbered_figures_tables','paper-v2/abstract.html':'title_authors_abstract_version_license_fields','repository-head.json':'sha_and_commit_date_only','repository-tree.json':'selected_path_size_inventory_only'}[short] if short not in byfile else byfile[short])
for row in m['pages']:
 row['state_when_acquired']=row.pop('reading_state');row['current_reading_status']='full_text_read';row['png_actually_viewed']=pages[row['page']-1]['png_actually_viewed']
m['reading_ledgers']=['research/reading/glm130b-v2-pages.jsonl','research/reading/glm130b-primary-files-v1.jsonl']
m['cache_inventory']=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in sorted(C.rglob('*')) if p.is_file()]
M.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps(report,ensure_ascii=False))
