from pathlib import Path
import json,hashlib,subprocess,ast
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-audio-code-v1'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*a):return subprocess.check_output(['git',*a],cwd=R).decode('utf8').strip()
start=read(D/'start.json');assert git('rev-parse','HEAD')==start['parent_commit'];checks=[]
def record(name,detail):checks.append({'name':name,'passed':True,'detail':detail})
manifest=read(R/'research/manifests/hunyuan-audio-code-v1.json');files=manifest['files']
assert len(files)==41 and len(list(p for p in C.rglob('*') if p.is_file()))==41
for r in files:
 p=R/r['path'];b=p.read_bytes();assert len(b)==r['bytes'] and sha(p)==r['sha256'];assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==r['git_blob']
record('current source identities and Git blobs',41)
for r in manifest['selected_prior_identity_locks']:assert sha(R/r['path'])==r['sha256']
record('selected prior config/license/tree/report identities',{'files':12,'not_entire_old_cache':True})
ignored=subprocess.run(['git','check-ignore','--stdin'],cwd=R,input='\n'.join(r['path'] for r in files)+'\n',text=True,encoding='utf8',capture_output=True,check=True)
assert len(ignored.stdout.splitlines())==41;record('upstream source cache ignored',41)
ledger=[json.loads(x) for x in (R/'research/reading/hunyuan-audio-code-files-v1.jsonl').read_text(encoding='utf8').splitlines()]
assert len(ledger)==41 and sum(r['status']=='full_text_read' for r in ledger)==37
for r in ledger:
 assert sha(R/r['path'])==r['sha256'] and len(r['observation'])>30
 assert all(1<=a<=b<=r['lines'] for a,b in r['ranges_read'])
 if r['status']=='full_text_read':assert r['ranges_read']==[[1,r['lines']]]
record('manual source reading ranges',{'full':37,'partial':4})
cpu=read(D/'cpu-contracts-v2.json');assert cpu['passed'] and cpu['check_count']==63 and all(x['passed'] for x in cpu['checks']);assert cpu['script_sha256']==sha(D/'check-cpu-contracts.py')
for r in cpu['loaded_source_definitions']:assert sha(R/r['path'])==r['sha256']
assert cpu['actual_small_component_forward_calls']==6 and cpu['autograd_calls']==4 and cpu['optimizer_updates']==0 and cpu['complete_model_forward']==0
record('bounded original CPU source execution',{'checks':63,'v2_small_component_calls':6,'v2_autograd':4,'full_models':0,'updates':0,'drivers_separate':True})
account=read(D/'execution-accounting.json');assert account['v1']['source_sha256']==sha(D/'check-cpu-contracts-v1.py');assert account['total_small_component_forwards']==12 and account['total_autograd_calls']==8
for label,expected in [('cpu-contracts-v1',1),('cpu-contracts-v2',0),('design-check-v1',0)]:assert read(D/f'{label}.status.json')['exit_code']==expected
record('terminal attempts retained, no live handle claimed',{'failed_float_equality_index':53,'v1_plus_v2_small_component_calls':12,'v1_plus_v2_autograd':8})
design=read(D/'design-check-v1.json');assert design['passed'] and design['check_count']==41 and all(x['passed'] for x in design['checks']);assert design['source_sha256']==sha(D/'check-design.py') and design['design_sha256']==sha(D/'experiment-design.md')
plan=read(D/'design-world-plan.json');assert len(plan['worlds'])==768 and plan['request_count']==6144 and not plan['implementations_exist'];assert not (R/'labs/153-beat-preservation').exists()
assert len(design['in_memory_rule_WAV_roundtrips'])==8 and not design['media_saved'] and not design['media_listened']
record('complete original design and bounded signal preflight',{'checks':41,'worlds':768,'requests':6144,'memory_only_rule_WAVs':8,'implementation':False})
candidate=read(D/'candidate-check.json');assert candidate['passed'] and len(candidate['candidates'])==3 and candidate['formula_total']==5
for r in read(D/'candidate-revision.json'):assert sha(R/r['source'])==r['source_sha256'] and sha(R/r['candidate'])==r['sha256']
record('three v2 candidates and unchanged v1 originals',{'sections_each':8,'questions_each':6,'answers_each':6,'formulas':5})
maint=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md'];assert set(git('diff','--name-only').splitlines())==set(maint)
for n in maint:assert (D/'before'/n).read_bytes()==subprocess.check_output(['git','show',start['parent_commit']+':'+n],cwd=R)
for n in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
 old=(D/'before'/n).read_bytes();new=(R/n).read_bytes();i=old.index(b'\n')+1;assert new.startswith(old[:i]) and new.endswith(old[i:])
assert (R/maint[1]).read_bytes().startswith((D/'before'/maint[1]).read_bytes())
old=read(D/'before/research/model-source-inbox.json');new=read(R/'research/model-source-inbox.json')
for a,b in zip(old['families'],new['families']):
 if a['family']!='混元 Hunyuan':assert a==b
 else:
  for ea,eb in zip(a['entries'],b['entries']):
   if ea['name']!='视频与声音':assert ea==eb
  assert b['reading_records'][:len(a['reading_records'])]==a['reading_records']
for k in old:
 if k!='families':assert old[k]==new[k]
record('four reversible maintenance changes; other families retained',{'old_docs_and_labs_git_unchanged':True})
assert len(list((R/'docs/zh-cn').rglob('*.md')))==352;record('formal pages unchanged',{'content':345,'navigation':7})
for p in D.rglob('*.py'):compile(p.read_text(encoding='utf8'),str(p),'exec')
for p in D.rglob('*.json'):read(p)
record('authored Python syntax and JSON artifacts','no execution of upstream install/train scripts')
proc=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--check'],cwd=R,capture_output=True,text=True);assert proc.returncode==0,proc.stdout
record('maintenance diff whitespace','CR-at-EOL preserved')
out={'passed':True,'date':'2026-10-25','parent_commit':start['parent_commit'],'phase':'adopted_code_and_complete_experiment_design; implementation_and_formal_integration_pending','goal':'active','previous_goal_turn':'progress','this_goal_turn':'progress','checks':checks,'source_files':41,'source_full_text':37,'source_partial':4,'CPU_checks':63,'design_checks':41,'candidates':3,'small_component_forwards_all_attempts':12,'autograd_all_attempts':8,'complete_model_forwards':0,'optimizer_updates':0,'planned_Lab153_implemented':False,'formal_content':345,'navigation':7,'new_formal_pages':0,'media_listened':False,'new_agents':0,'new_weights':0,'new_dependencies':0,'inference_API':0,'GPU':0,'fees':0,'public_release':False,'next':'research/hunyuan-audio-code-v1/adoption-next.md','limits':['no complete model quality or end-to-end speed claim','partial PE/attention/DAC files explicitly bounded','no DPO/RL/GPU reproduction','only eight rule WAVs round-tripped in memory','v1 strict float equality failure preserved and corrected with tolerance','no old-cache-wide audit or unrelated site rebuild']}
with (R/'research/hunyuan-audio-code-acceptance-v1.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'groups':len(checks),'source_files':41,'CPU_checks':63,'design_checks':41,'formal':352}))
