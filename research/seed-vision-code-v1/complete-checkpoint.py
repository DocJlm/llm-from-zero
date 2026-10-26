"""Seal selected-source evidence; no whole-repository or book completion claim."""
from pathlib import Path
from collections import Counter
import ast,copy,datetime,hashlib,json,re,subprocess

R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
C=R/'.references'/N;BASE='30e9713f6c3e9907f83004d89b7b069011979c4c'
DATE='2026-10-27'
def read(rel):return json.loads((R/rel).read_bytes())
def save(rel,obj):
    with (R/rel).open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def record(p):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def check(rows):
    for x in rows:
        b=(R/x['path']).read_bytes();assert hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
        if 'bytes' in x:assert len(b)==x['bytes']
        if 'git_blob_sha1' in x:assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==x['git_blob_sha1']
    return len(rows)
def git(*args):return subprocess.check_output(['git',*args],cwd=R,text=True).strip()
assert git('rev-parse','HEAD')==BASE
assert not git('diff','--name-only') and not git('diff','--cached','--name-only')
assert not git('ls-files','.references')
assert len(list((R/'docs/zh-cn').rglob('*.md')))==393
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes()

acquisition=read(f'research/{N}/acquisition.json');support=read(f'research/{N}/acquisition-support.json')
sources=acquisition['files']+support['files'];derived=acquisition['derived_files']
assert check(sources)==13 and check(derived)==1
assert sum(x['bytes'] for x in sources)==241486
assert {p.relative_to(R).as_posix() for p in C.rglob('*') if p.is_file()}=={x['path'] for x in sources+derived}
journal=[json.loads(x) for x in (D/'reading-progress.jsonl').read_text('utf-8').splitlines()]
batches=[]
for p in sorted(D.glob('reading-batch-*.json')):batches+=json.loads(p.read_bytes())
assert journal==batches and len(journal)==len({x['id'] for x in journal})==26
assert all(x['observation'].strip() for x in journal)
coverage=[];licenses=[]
for row in sources:
    source=row['upstream_path'];text=(R/row['path']).read_text('utf-8')
    if source=='inference.ipynb':
        nb=json.loads(text);idx=read(f'research/{N}/notebook-index.json')
        record_nb=next(x for x in journal if x['source']==source and x['status']=='full_notebook_source_read')
        assert record_nb['cells']==[0,34] and len(nb['cells'])==len(idx['cells'])==35
        assert sum(len(x.get('outputs',[])) for x in nb['cells'])==0
        nblines=sum(len(''.join(x['source']).splitlines()) for x in nb['cells']);assert nblines==268
        coverage.append({'source':source,'status':'full_notebook_source_read','cells':35,'source_lines':268,'executed_notebook':False,'saved_outputs':0})
        license_text=''.join(nb['cells'][0]['source'])
    else:
        covered=set()
        for x in journal:
            if x['source']==source and x['status'] in ['full_source_read','source_range_read']:
                a,b=x['lines'];covered.update(range(a,b+1))
        assert covered==set(range(1,row['lines']+1)),source
        coverage.append({'source':source,'status':'full_source_read','lines':row['lines']})
        license_text='\n'.join(text.splitlines()[:12])
        if source.endswith('.py'):ast.parse(text,filename=source)
    match=re.search(r'SPDX-License-Identifier:\s*([^\r\n]+)',license_text)
    licenses.append({'source':source,'file_header_declaration':match.group(1).strip() if match else None,
                     'source_copied_to_published_package':False})
assert sum(x.get('lines',0) for x in coverage)==5228
assert next(x for x in licenses if x['source']=='modeling/bagel/modeling_utils.py')['file_header_declaration']=='CC BY-NC 4.0'
for p in D.glob('*.py'):ast.parse(p.read_text('utf-8'),filename=str(p))

result=read(f'research/{N}/source-checks-v2.json')
assert result['status']=='passed' and result['groups']==9 and len(result['source_functions_executed'])==18
assert result['neural_model_forwards']==result['training_runs']==result['GPU_runs']==0
assert read(f'research/{N}/source-checks-v1.status.json')['exit_code']==1
assert read(f'research/{N}/source-checks-v2.status.json')['exit_code']==0
assert read(f'research/{N}/support-v1.status.json')['exit_code']==0
assert all(x['source']!='modeling/bagel/modeling_utils.py' for x in result['source_functions_executed'])
for x in result['source_functions_executed']:
    text=(C/'code'/x['source']).read_text('utf-8');body=ast.parse(text).body
    for name in x['symbol'].split('.'):
        node=next(n for n in body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name==name);body=node.body
    assert hashlib.sha256(ast.get_source_segment(text,node).encode()).hexdigest()==x['source_segment_sha256']
old=read('research/manifests/seed-vision-primary-v1.json')
assert check(old['primary_sources']+old['derived_files'])==273
math_count=0
for name in ['seed-prover-primary-v1','seed-prover-search-v1']:
    m=read(f'research/manifests/{name}.json');math_count+=check(m['primary_sources']+m['derived_files'])
assert math_count==349
assert check(read('research/seed-prover-formal-v1/formal-lock.json')['files'])==14
labs=read('research/seed-prover-formal-v1/lab-preservation.json')
assert check(labs)==105
lab_counts=Counter('/'.join(x['path'].split('/')[:2]) for x in labs)
assert lab_counts=={'labs/63-answer-verifiers':45,'labs/64-test-time-selection':60}
lab113=read('research/seed-vision-reports-v1/preservation-check.json')['Lab113_README_hash_preserved'];check([lab113])
head=read('.references/seed-vision-primary-v1/code/bagel/head.json')
assert head['sha']=='a2fa77dd8caeefc41e6607ae0ec17408d3f4ee9f'
assert head['commit']['committer']['date']=='2026-05-04T17:01:02Z'

summary={'date':DATE,'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':BASE,
 'previous_goal_turn':'progress','goal_status':'active','status':'selected_source_read_and_finite_checked_formal_authoring_ready',
 'git_revision':head['sha'],'git_commit_date':head['commit']['committer']['date'],
 'paper_version_comparison':'2025 reports and2026 code revision are distinct evidence; current code behavior does not establish the2025 training implementation.',
 'full_sources_read':coverage,'full_ordinary_files_read':12,'ordinary_source_lines_read':5228,
 'full_notebooks_source_read':1,'notebook_cells_read':35,'notebook_source_lines_read':268,'notebook_executions':0,
 'journal_records':26,'new_full_paper_credit':0,'inherited_full_papers':2,'inherited_report_pages':114,'new_Datawhale_credit':0,
 'new_primary_sources':13,'new_derived_files':1,'source_bytes':241486,'mechanism_groups':9,'mask_configurations':324,
 'actual_upstream_AST_definitions_executed':18,'execution_scope':'CPU selected functions and classes; neural forward/tokenizer/transform/resize spies explicitly bounded',
 'whole_upstream_module_imports':0,'neural_model_forwards':0,'model_or_API_calls':0,'weight_downloads':0,'training_runs':0,
 'optimizer_steps':0,'GPU_runs':0,'distributed_runs':0,'upstream_checkpoint_runs':0,'dependency_installs':0,'paid_cloud_usage':0,
 'new_agents':0,'new_audio_listening':0,'new_images_or_video_viewed':0,
 'root_and_file_license_differ':True,'CC_BY_NC_helper_source_read_only':True,'source_snapshots_committed':False,
 'whole_repository_audit':False,'selected_implementation_checked':True,
 'formal_content':386,'navigation':7,'new_formal_pages':0,'formal_integration':False,
 'docs_and_labs_changed':False,'Lab113_new_execution_credit':0,
 'old_vision_source_records_rehashed':273,'old_math_source_records_rehashed':349,'old_formal_files_rehashed':14,
 'old_lab_files_rehashed':105,'old_lab_file_distribution':dict(lab_counts),'Lab113_README_preserved':True,
 'site_rebuild':False,'new_browser_or_preview':False,'public_release':False,'family_complete':False,'whole_goal_complete':False,
 'next':'Author Seed vision family and two report pages, add original bounded interactions and Lab113 incremental companion; no unrelated whole-repository audit prerequisite.',
 'limits':['Mask tests do not exercise GPU FlexAttention/FlashAttention kernels.',
           'Resize dimensions use a pixel-operation spy; no resampling quality measurement.',
           'Analytic velocities and logits are supplied fixtures, not neural model outputs.',
           'Notebook weights/device dispatch, FSDP/checkpoints, datasets and judges are not executed.',
           'SigLIP/SigLIP2 initialization provenance remains unresolved by the read structural code.',
           'IntelligentBench parser and TaylorSeer implementation are outside the adopted scope.',
           'First failed checker assumption about Python ties-to-even is retained and repaired without changing upstream.']}
save(f'research/{N}/reading-summary.json',summary)
save(f'research/{N}/source-license-record.json',{'scope':'Observed file headers and existing root Apache declaration; no whole-asset legal conclusion','files':licenses,'upstream_snapshots_committed':False})
save(f'research/manifests/{N}.json',{'date':DATE,'parent_commit':BASE,'primary_sources':sources,'derived_files':derived,
 'reused_vision_manifest':record(R/'research/manifests/seed-vision-primary-v1.json'),
 'reading':summary,'journal':f'research/reading/{N}.jsonl','source_snapshots_committed':False})
with (R/f'research/reading/{N}.jsonl').open('xb') as f:f.write((D/'reading-progress.jsonl').read_bytes())
save(f'research/{N}/check-lock.json',{'script':record(D/'check-source-mechanisms.py'),'results':record(D/'source-checks-v2.json'),
 'success_logs':[record(D/'source-checks-v2.log'),record(D/'source-checks-v2.status.json')],
 'failed_logs':[record(D/'source-checks-v1.log'),record(D/'source-checks-v1.status.json')],
 'repair':record(D/'check-repair.json'),'executed_definition_identity':result['source_functions_executed']})
save(f'research/{N}/preservation-check.json',{'baseline':BASE,'tracked_changes_before_maintenance':[],
 'docs_and_labs_unchanged_from_baseline':True,'old_vision_sources':273,'old_math_sources':349,'old_formal_files':14,
 'old_lab_files':105,'lab_distribution':dict(lab_counts),'Lab113_README_hash_preserved':lab113,'source_snapshots_not_tracked':True})
save('research/seed-vision-code-acceptance-v1.json',{'status':'adopted_source_read_and_finite_verified_formal_pending','summary':summary,
 'reading':f'reading/{N}.md','checks':f'{N}/source-checks-v2.json','design':f'{N}/experiment-adoption.md',
 'next':f'{N}/adoption-next.md','selected_implementation_checked':True,'whole_repository_audit':False,
 'formal_integration':False,'family_complete':False,'public_release':False,'whole_goal_complete':False})

paragraphs=[
 '**最新续作定位（Seed视觉采用源码已核）**：2026-10-27，Goal active，父30e9713f。BAGEL固定2026-05-04提交13文件已全读：12普通文件5228行、Notebook35cell/268行，无保存输出；26观察，论文/Datawhale新增0信用（继承两报告114页）。采用机制来源已够，直接接正式家族专题/两篇带读与原创附件，详reading/seed-vision-code-v1.md、seed-vision-code-acceptance-v1.json。正式386正文+7导航保持。',
 '**实际检查**：9组CPU核查、18个原AST定义执行；324掩码配置与builder/packer、49次积分、shift1/3的30/41次CFG、7引导组合及文本预算通过。首轮round半偶舍入的本项目错误预期已改并保留日志。神经模型forward/训练/optimizer/GPU/分布式/上游checkpoint均0；不能写0上游代码执行。273旧视觉源、349数学源、14正式文件、105个Lab63/64文件及Lab113 README摘要保持。',
 '**直接下一与边界**：按seed-vision-code-v1/adoption-next.md正式写作，复用1617/Lab113而不重做旧实验。报告2025与代码2026版本分开；config覆盖、图像双resize、CFG/恢复限制已核，SigLIP初始化来源仍未知。根Apache与modeling_utils文件CC BY-NC声明分别记录，上游源码不入发布包。0权重/安装/云费/新代理/试听/预览；其余Seed/家族17方向/Datawhale和全书性能/公开终验继续，私有备份，未complete。']
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    b=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==b
    at=b.index(b'\n')+1;block=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode('utf-8')
    (R/rel).write_bytes(b[:at]+block+b[at:])
rel='research/implementation-log.md';b=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==b
(R/rel).write_bytes(b+('\n\n## 2026-10-27：BAGEL采用源码全读与有限CPU核查\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode('utf-8'))
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
text=raw.decode('utf-8');obj=json.loads(text);seed=next(x for x in obj['families'] if x['family']=='Seed');before=copy.deepcopy(seed)
seed['state']='prior_formal_groups_checked_Seed_vision_reports_and_selected_code_read_finite_verified_formal_authoring_ready'
seed['next']='接seed-vision-code-v1/adoption-next.md：两报告及BAGEL13采用文件已全读并有限核查，直接正式家族专题/两带读及Lab113原创增量；不扩全仓库审计。其余Seed/家族17方向/Datawhale及全书终验继续。'
entry=next(x for x in seed['entries'] if x['name']=='Seed1.5-VL与统一多模态BAGEL')
entry['state']='reports_and_13_selected_source_files_read_9_finite_groups_verified_formal_pending'
entry['next']=seed['next'];seed['reading_records'] += [f'reading/{N}.md',f'reading/{N}.jsonl']
seed['seed_vision_selected_code_checkpoint']={'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json',
 'acceptance':'seed-vision-code-acceptance-v1.json','full_files':13,'ordinary_lines':5228,'notebook_cells':35,'observations':26,
 'mechanism_groups':9,'original_AST_definitions_executed':18,'neural_model_forwards':0,'new_paper_or_Datawhale_credit':0,
 'selected_implementation_checked':True,'whole_repository_audit':False,'formal_integration':False,'family_complete':False,'public_release':False}
pos=text.index('"family": "Seed"');start=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[start:]);assert decoded==before
block=text[start:start+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,start)+1:start];assert not prefix.strip()
lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
(R/rel).write_bytes((text[:start]+replacement+text[start+length:]).encode('utf-8'));assert json.loads((R/rel).read_bytes())==obj
print(json.dumps({'status':'selected_source_checkpoint_sealed','sources_read':13,'ordinary_lines':5228,'notebook_cells':35,
 'observations':26,'check_groups':9,'actual_upstream_definitions_executed':18,'neural_model_forwards':0,'public_release':False}))
