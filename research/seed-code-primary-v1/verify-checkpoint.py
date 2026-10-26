"""Read-only verification of evidence, maintenance scope and manuscript links."""
from pathlib import Path
from fractions import Fraction as F
import ast,copy,hashlib,json,re,subprocess
from urllib.parse import unquote
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name;BASE='4ae336472243752fa0a4ebec79c8d7a1808e9835'
def read(p):return json.loads((R/p).read_bytes())
m=read(f'research/manifests/{N}.json');records=m['primary_sources']+m['derived_files'];assert len(records)==207
for x in records:
    b=(R/x['path']).read_bytes();assert len(b)==x['bytes'];assert hashlib.sha256(b).hexdigest()==x['sha256']
s=m['reading'];assert s['unique_full_research_papers_added']==2 and s['new_Datawhale_credit']==0
assert s['papers']['seed-coder-v2']['text_pages']==list(range(1,47))
assert s['papers']['seed-diffusion-v1']['text_pages']==list(range(1,12))
assert s['papers']['seed-coder-v2']['original_pages']==[1,5,7,8,9,10,12,13,16,*range(19,32),33,44,45,46]
assert s['papers']['seed-diffusion-v1']['original_pages']==[1,3,4,5,6,7]
assert s['model_calls']==s['training_runs']==s['weight_downloads']==0
assert not s['whole_goal_complete'] and not s['public_release']
assert (D/'reading-progress.jsonl').read_bytes()==(R/f'research/reading/{N}.jsonl').read_bytes()
journal=[json.loads(x) for x in (D/'reading-progress.jsonl').read_text('utf8').splitlines()];assert len(journal)==77
a=read(f'research/{N}/mechanism-results.json');c=a['authored_counterexamples'];assert a['status']=='passed' and len(c)==10
assert c['sample_vs_class_mae']['micro']==float(F(2,5)) and c['sample_vs_class_mae']['macro_observed_two_classes']==2
assert c['same_mae_different_filter']['mistakes']==[1,0]
assert c['teacher_score_is_not_correctness']['selected_correct']==0
assert c['character_fim']['split_pairs_checked']==506
assert c['edits_can_cancel']['distance_pairs_checked']==961 and c['edits_can_cancel']['endpoint_distance']==0
assert c['absorbing_mask_transition']['three_position_target_cases']==80
assert c['trajectory_reciprocal_undefined']['zero_distance_ordered_pairs']==5
assert c['trajectory_reciprocal_undefined']['finite_reciprocal_expectation'] is None
cost=c['parallel_is_not_free']['synthetic_cost_assumptions_not_measurements'];assert [x['total_diffusion_ms'] for x in cost]==[50,178]
assert [x['predicted_positions'] for x in cost]==[512,1024]
assert c['config_and_index']['public_config_parameters']==8250462208
assert c['config_and_index']['counterfactual_36_layer_parameters']==9122910208
assert c['fixed_template_rendering']['successful_renders']==6 and len(c['fixed_template_rendering']['expected_errors'])==8
assert a['source_arithmetic']['canitedit_gain_percentage_points']==3.8
assert a['source_arithmetic']['table17_files']==222066
assert a['script_sha256']==hashlib.sha256((D/'mechanism-checks.py').read_bytes()).hexdigest()
old=read(f'research/{N}/mechanism-results-v1.json');old['script_sha256']=a['script_sha256'];old['authored_counterexamples']['fixed_template_rendering']['successful_renders']=6;assert old==a
allowed={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json'}
changed=set(subprocess.check_output(['git','diff','--name-only',BASE],cwd=R,text=True).splitlines());assert changed==allowed,changed
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();new=(R/rel).read_bytes();at=old.index(b'\n')+1
    assert new.startswith(old[:at]) and new.endswith(old[at:])
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
old=read(f'research/{N}/before/research/model-source-inbox.json');new=read('research/model-source-inbox.json')
for obj in [old,new]:obj['families']=[x for x in obj['families'] if x['family']!='Seed']
assert old==new
links=[]
for p in [R/f'research/reading/{N}.md',D/'teaching-brief.md',D/'experiment-design.md',D/'adoption-next.md',D/'THIRD_PARTY_NOTICES.md']:
    txt=p.read_text('utf8');assert '\ufffd' not in txt
    for target in re.findall(r'\]\(([^)]+)\)',txt):
        if target.startswith(('http:','https:','#')):continue
        assert (p.parent/unquote(target.split('#')[0])).is_file(),(p,target)
        links.append({'source':str(p.relative_to(R)),'target':target})
for p in D.glob('*.py'):ast.parse(p.read_text('utf8'),filename=str(p))
assert len(list((R/'docs/zh-cn').rglob('*.md')))==384
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
pres=read(f'research/{N}/preservation-check.json');assert [pres[x]['files_checked'] for x in ['Lab159','Lab158','Lab157']]==[128,287,228]
assert pres['research/manifests/seed-2x-primary-v1.json']==320 and pres['research/manifests/seed-21-primary-v1.json']==163
# Validate planned semantic groups without claiming that a dataset or trainer has been built.
groups=[(a,b) for a in range(-4,5) if a for b in range(-10,11,2)]
assert len(groups)==88 and set(groups).isdisjoint({(a,b+1) for a,b in groups})
split={'train':[],'validation':[],'test':[]}
for i,g in enumerate(groups):split['train' if i%11<8 else 'validation' if i%11==8 else 'test'].append(g)
assert [len(split[k]) for k in ['train','validation','test']]==[64,8,16]
out={'status':'passed','source_and_derived_hashes':207,'journal_records':77,'text_pages':57,'original_pages':32,'new_unique_full_papers':2,'mechanism_groups':10,'current_template_renders':6,'current_expected_template_errors':8,'local_links':len(links),'old_tracked_changes_only':sorted(changed),'old_maintenance_bytes_preserved':True,'non_Seed_inbox_preserved':True,'planned_semantic_group_counts':{k:len(v) for k,v in split.items()},'new_training_dataset_implemented':False,'formal_markdown_files':384,'site_rebuild':False,'public_release':False}
with (D/'verification-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False,indent=2))
