from pathlib import Path
import hashlib,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/121-small-lm-project'
OUT=ROOT/'research/small-lm-project-public-intake-v1'
CACHE=ROOT/'.references/research-methods'
SOURCE=CACHE/'small-lm-public-data-v1'
IMPORTED=CACHE/'small-lm-public-import-v1'
PREPARED=CACHE/'small-lm-public-prepared-v1'
assert json.loads((OUT/'acquire.json').read_bytes())['exit_code']==0
assert not IMPORTED.exists() and not PREPARED.exists() and not (OUT/'conversion-run.json').exists()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def write(name,value):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
files=['public_data_v1.py','prepare_v1.py','verify_prepared_v1.py','source-lock-v1.json']
inputs=[{'path':(LAB/n).relative_to(ROOT).as_posix(),'bytes':(LAB/n).stat().st_size,'sha256':sha((LAB/n).read_bytes())} for n in files]
write('conversion-inputs.json',inputs)
commands=[]
def execute(name,args):
    argv=[sys.executable,'-X','utf8',*map(str,args)];started=time.perf_counter()
    with (OUT/(name+'.stdout')).open('xb') as out,(OUT/(name+'.stderr')).open('xb') as err:
        r=subprocess.run(argv,cwd=OUT,stdout=out,stderr=err)
    row={'name':name,'argv':argv,'cwd':str(OUT),'exit_code':r.returncode,'process_seconds':time.perf_counter()-started}
    commands.append(row)
    with (OUT/'conversion-commands.json').open('w',encoding='utf-8') as f:json.dump(commands,f,indent=2);f.write('\n')
    print(json.dumps(row),flush=True)
    if r.returncode:raise SystemExit(r.returncode)
execute('convert',[LAB/'public_data_v1.py','convert','--lock',LAB/'source-lock-v1.json','--source-dir',SOURCE,'--output',IMPORTED])
execute('prepare-public',[LAB/'prepare_v1.py','--index',IMPORTED/'records.jsonl','--output',PREPARED])
execute('independent-public',['-I',LAB/'verify_prepared_v1.py','--index',IMPORTED/'records.jsonl','--prepared',PREPARED,'--output',OUT/'independent-public.json'])
converted=json.loads((IMPORTED/'conversion.json').read_bytes())
prepared=json.loads((PREPARED/'report.json').read_bytes())
independent=json.loads((OUT/'independent-public.json').read_bytes())
assert independent['passed'] and prepared['statistics']==independent['statistics']
write('conversion-receipt.json',converted)
write('prepared-manifest.json',json.loads((PREPARED/'manifest.json').read_bytes()))
write('prepared-summary.json',{k:prepared[k] for k in ['schema','normalization','unicode_version','raw_records','raw_index_sha256','statistics','audit','model_executed','heldout_scores_observed','script_sha256']})
# Selection identity without upstream story text.
selected=[]
for line in (IMPORTED/'records.jsonl').read_bytes().splitlines():
    row=json.loads(line)
    selected.append({k:row[k] for k in ['id','split','raw_sha256','normalized_sha256_at_import','source_story_ordinal','source_start_byte','source_stop_byte','source_delimiter_stop_byte','train_development_bucket']})
write('selection-identities.json',selected)
stats=prepared['statistics']
delta=stats['train-retain']['documents']-stats['train-dedup']['documents']
degenerate=(PREPARED/'train-retain.u16').read_bytes()==(PREPARED/'train-dedup.u16').read_bytes()
assert degenerate==(delta==0)
study={'schema':'small-lm-public-study-material-v1','scope':'frozen public prefix; engineering preparation, no model scores',
       'source_lock_sha256':sha((LAB/'source-lock-v1.json').read_bytes()),
       'importer_sha256':sha((LAB/'public_data_v1.py').read_bytes()),
       'prepared_manifest_sha256':sha((PREPARED/'manifest.json').read_bytes()),
       'prepared_cache_directory':PREPARED.relative_to(ROOT).as_posix(),
       'raw_index_sha256':prepared['raw_index_sha256'],'statistics':stats,
       'training_exact_copies_removed':delta,'arms_identical_token_streams':degenerate,
       'effect_comparison_enabled':not degenerate,
       'decision':'stop this deduplication effect study because the frozen training arms are identical' if degenerate else 'comparison has distinct frozen training streams; effects remain unmeasured',
       'selection_bias':'first complete stories in original file order, not a random population sample',
       'generation_lineage_known':False,'near_duplicate_audit_completed':False,
       'research_seeds':[17,29,43],'research_scores_observed':False,'payload_redistributed':False}
write('study-material.json',study)
assert all(sha((ROOT/r['path']).read_bytes())==r['sha256'] for r in inputs)
write('conversion-run.json',{'passed':True,'commands':commands,'sources_unchanged':True,
                           'public_payloads_ignored':True,'model_scored':False,'scientific_effect_claim':False})
print(json.dumps({'passed':True,'statistics':stats,'copies_removed':delta,'arms_identical':degenerate},ensure_ascii=False),flush=True)
