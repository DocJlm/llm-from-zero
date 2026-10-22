"""Check recorded source identities and explicit reading scopes; not a semantic-read generator."""
from pathlib import Path
from collections import Counter
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];C=R/'.references/glm45-primary-v1';O=R/'research/glm45-primary-v1'
sha=lambda b:hashlib.sha256(b).hexdigest()
read=lambda p:json.loads(p.read_bytes())
write=lambda p,v:p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
mp=R/'research/manifests/glm45-primary-v1.json';m=read(mp)
assert len(m['sources'])==30 and all(s['status']==200 for s in m['sources'])
assert len({s['path'] for s in m['sources']})==30
for row in m['sources']:
    b=(R/row['path']).read_bytes();assert len(b)==row['bytes'] and sha(b)==row['sha256'],row['path']
pages=[json.loads(l) for l in (R/'research/reading/glm45-v1-pages.jsonl').read_text(encoding='utf-8').splitlines()]
assert [p['page'] for p in pages]==list(range(1,27))
for row,source in zip(pages,m['pages']):
    b=(R/source['path']).read_bytes()
    assert row['status']==source['current_reading_status']=='full_text_read'
    assert len(row['note'])>45 and sha(b)==source['sha256']==row['text_sha256'] and len(b)==source['bytes']
images=read(O/'visual-reading.json')
assert [i['page'] for i in images]==[1,3,4,6,7,8,9,10,11,13,14,15,16,17,18,19,20,21]
for row in images:
    b=(R/row['path']).read_bytes();assert row['actually_viewed'] and b.startswith(b'\x89PNG\r\n\x1a\n')
    assert len(b)==row['bytes'] and sha(b)==row['sha256']
assert sum(p['png_actually_viewed'] for p in pages)==18
files=[json.loads(l) for l in (R/'research/reading/glm45-primary-files-v1.jsonl').read_text(encoding='utf-8').splitlines()]
counts=Counter(r['status'] for r in files)
assert counts=={'full_text_read':13,'selected_ranges_read':1,'duplicate':5}
for row in files:
    b=(R/row['cache']).read_bytes();assert len(b)==row['bytes'] and sha(b)==row['sha256']
    assert len(b.decode('utf-8').splitlines())==row['lines'] and len(row['note'])>40
    assert row['upstream_code_executed'] is False
    for a,z in row['line_ranges']:assert 1<=a<=z<=row['lines']
    if row['status']=='duplicate':assert b==(C/row['baseline']).read_bytes() and row['new_full_reading_credit']==0
prior=read(O/'prior-reading-reconciliation.json');assert len(prior['records'])==7 and prior['new_full_reading_credit']==0
for row in prior['records']:assert sha((R/row['ledger']).read_bytes())==row['ledger_sha256']
configs={name:read(C/'hf'/name/'config.json') for name in ['GLM-4.5','GLM-4.5-Air','GLM-4.5-Base','GLM-4.5-Air-Base']}
for name,c in configs.items():
    assert c['num_attention_heads']==96 and c['num_key_value_heads']==8 and c['head_dim']==128
    assert c['partial_rotary_factor']==.5 and c['rope_theta']==1_000_000 and c['max_position_embeddings']==131072
    assert c['num_experts_per_tok']==8 and c['n_shared_experts']==1 and c['num_nextn_predict_layers']==1
    assert c['eos_token_id']==[151329,151336,151338]
    air='Air' in name
    assert (c['num_hidden_layers'],c['first_k_dense_replace'],c['hidden_size'],c['n_routed_experts'],c['moe_intermediate_size'],c['use_qk_norm']) == ((46,1,4096,128,1408,False) if air else (92,3,5120,160,1536,True))
t=read(C/'hf/GLM-4.5/tokenizer_config.json');g=read(C/'hf/GLM-4.5/generation_config.json')
assert t['model_max_length']==128000 and g['eos_token_id']==[151329,151336,151338]
tokenmap={v['content']:(int(k),v['special']) for k,v in t['added_tokens_decoder'].items()}
stop_tokens={str(i):t['added_tokens_decoder'][str(i)]['content'] for i in g['eos_token_id']}
assert stop_tokens=={'151329':'<|endoftext|>','151336':'<|user|>','151338':'<|observation|>'}
assert tokenmap['/nothink']==(151360,True) and tokenmap['<think>'][1] is False and tokenmap['<tool_call>'][1] is False
blog=(C/'glm45-blog.html').read_bytes();assert len(blog)==598 and b'<script type="module"' in blog
assert len(m['not_present_in_inventory'])==4
for absent in m['not_present_in_inventory']:
    matching=[x for x in m['model_entrypoints'] if x['repository']==absent['repository']]
    assert len(matching)==1 and absent['file'] not in matching[0]['files']
inventory=[]
for p in sorted(C.rglob('*')):
    if p.is_file():
        b=p.read_bytes();inventory.append({'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':sha(b)})
assert len(inventory)==79
assert not any(x['path'].endswith(('.safetensors','.pt','/tokenizer.json')) for x in inventory)
if 'cache_inventory' in m:assert m['cache_inventory']==inventory
else:m['cache_inventory']=inventory;write(mp,m)
assert not subprocess.check_output(['git','ls-files','--','.references/'],cwd=R)
subprocess.run(['git','check-ignore','-q',str(C/'paper-v1/paper.pdf')],cwd=R,check=True)
arithmetic={'stage_tokens_T':sum([15,7,.5,.5,.1]),'attention_Q_width':96*128,'KV_width':8*128,
            'agent_table_big':((79.7+60.4)/2+77.8+26.4)/3,'agent_table_air':((77.9+60.8)/2+76.4+21.3)/3,
            'coding_table_big':(64.2+37.5)/2,'coding_table_air':(57.6+30)/2,
            'reasoning_raw_big':sum([84.6,91,98.2,41.7,79.1,14.4,72.9])/7,
            'planned_RL_runs':3*2,'planned_RL_updates':3*2*40,
            'planned_train_samples':3*2*40*8*8,'planned_validation_samples':3*2*5*64*8,
            'planned_final_test_samples':3*2*128*16,'planned_SFT_baseline_test_samples':3*128*16}
arithmetic['planned_four_sampling_parts_total']=sum(arithmetic[k] for k in ['planned_train_samples','planned_validation_samples','planned_final_test_samples','planned_SFT_baseline_test_samples'])
assert arithmetic['planned_four_sampling_parts_total']==49152
report={'passed':True,'scope':'recorded source identities, declared reading scopes and authored arithmetic; not new semantic reading',
        'http_attempts':30,'http_successes':30,'cache_files_verified':79,'paper_pages':26,
        'figures_actually_viewed':13,'tables_actually_viewed':12,'visual_PNGs':18,'file_reading_status_counts':dict(counts),
        'prior_records_reconciled':7,'prior_new_reading_credit':0,'stop_tokens':stop_tokens,'arithmetic':arithmetic,
        'blog_article_read':False,'glm_v_v6_body_read':False,'weights_downloaded':0,'upstream_code_executed':False,
        'upstream_ignored':True}
write(O/'primary-check.json',report);print(json.dumps(report,ensure_ascii=False))
