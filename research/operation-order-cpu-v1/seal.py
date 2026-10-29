from pathlib import Path
import copy,datetime,hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1];N=D.name
def read(p):return json.loads(p.read_bytes())
def rec(p):
    b=p.read_bytes();return dict(path=p.relative_to(R).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,obj):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
start=read(D/'start.json');M=start['before_files']
assert git('rev-parse','HEAD').decode().strip()==start['parent_commit']
assert not git('diff','HEAD','--name-only').strip() and not git('diff','--cached','--name-only').strip()
assert read(D/'preservation-check.json')['passed']
qa=read(D/'package-check-v2.json');assert qa['passed'] and qa['isolated_tests']==10 and qa['negative_controls']==4
assert qa['all_eight_reference_artifacts_byte_equal'] and qa['negative_copy_restored_exactly']
assert rec(R/qa['archive']['path'])==qa['archive']
lab=read(D/'lab-lock-v2.json')['files'];assert len(lab)==23
for x in lab:assert rec(R/x['path'])==x
for p in D.glob('*.status.json'):
    status=read(p);assert status['exit_code']==status.get('expected_exit',0),p.name
for rel in M:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes()
next_step='按operation-order-cpu-v1/adoption-next.md制作Magistral家族、原文带读、工序卡实验三正式页与聚焦交互/真实ZIP下载验收；复用已读报告/版本及Lab163最终package-v2，继续其余家族、17方向、Datawhale和全书终验。'
summary=dict(date='2026-10-29',sealed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),parent_commit=start['parent_commit'],
    goal_status='active',status='lab163_CPU_A_and_complete_BCD_design_accepted_formal_pages_pending',
    lab='labs/163-operation-order',lab_files=23,source_and_document_files=14,reference_artifacts=8,frozen_expected=1,
    full_configuration_space=1568,permutation_crosschecks=37632,reachable_worlds=5917,eligible_configurations=866,
    selected_configurations=256,configuration_split=[192,32,32],targets_per_configuration=4,worlds=1024,prompts=2048,
    constructed_candidates=24576,groups=8192,group_member_references=36864,filtered_zero_advantage_groups=2048,
    candidate_metric_rows=48,group_metric_rows=16,mechanism_sections=7,clip_cases=28,normalization_sequences=15,
    final_tests=10,explicit_invalid_output_subcases=18,CLI_negative_controls=4,final_package=qa['archive'],package_members=24,
    isolated_reference_artifacts_byte_equal=8,split_refinement_applied=True,prior_package_v1_superseded=True,
    new_full_report_credit=0,new_upstream_code_reading_credit=0,new_Datawhale_credit=0,new_upstream_snapshots=0,
    prior_upstream_snapshots_preserved=749,prior_formal_files_preserved=33,old_Lab_index=67218,new_Lab_index_after_staging=67241,
    articles=419,navigation=7,new_formal_pages=0,new_site_builds=0,full_model_forwards=0,training_steps=0,GPU_calls=0,
    dependency_installs=0,new_agents=0,cloud_cost=0,BCD_training_implemented=False,whole_family_complete=False,
    whole_goal_complete=False,public_release=False,old_hydration_cause_resolved=False,whole_book_performance_gate_complete=False,next=next_step)
save(D/'summary.json',summary)
save(R/f'research/manifests/{N}.json',dict(original_lab_files=lab,final_package=qa['archive'],final_package_qa=rec(D/'package-check-v2.json'),
    expected_identity=rec(R/'labs/163-operation-order/expected.json'),final_reference_identity=rec(D/'reference-identity-v2.json'),
    design=rec(R/'labs/163-operation-order/DESIGN.md'),actual_preservation=rec(D/'preservation-check.json'),
    sources_reused=[rec(R/'research/reading/magistral-primary-v1.md'),rec(R/'research/reading/magistral-adopted-v1.md')],
    new_reading_credit=0,new_upstream_snapshots=0,split_refinement=rec(D/'split-refinement.json'),
    superseded_draft_package=dict(path='research/operation-order-cpu-v1/package-v1/operation-order-v1.zip',accepted_as_final=False),
    scope='Original stdlib CPU artifact and complete training designs; not neural training or full service reproduction.'))
save(R/'research/operation-order-cpu-acceptance-v1.json',dict(CPU_A_acceptance=True,complete_BCD_design_present=True,
    summary=summary,manifest=f'manifests/{N}.json',report=f'reading/{N}.md',neural_training_or_formal_web_acceptance=False))

paragraphs=[
    '**最新续作（工序卡Lab163）**：2026-10-29，父ff32149f，Goal active。完整CPU A包23文件与B/C/D完整设计落地；256配置×4目标、1024世界/2048输入、24576构造候选/8192组，非模型采样。实际复用已有Magistral阅读，新论文/源码/Datawhale信用0。',
    '**实际检查与修正**：最终10测试含37632排列/18非法输出，七机制28裁剪格、48/16统计行及四CLI负控通过。已改整配置分组，所有目标和语言不跨分割；早期草稿保留但被替代。最终package-v2为24成员，隔离重跑八产物逐字节相同；伪造指标并同步改manifest/anchor仍被语义重算拒绝。旧749源/33正式文件/426MD及67218旧Lab索引保全，新增23后67241。',
    '**直接下一步**：'+next_step+' 本批0完整模型/训练/GPU/安装/新代理/云费/构建；419正文+7导航不变，B/C/D训练入口未实现。旧hydration/大chunk性能及全书公开门继续，私有push不等于首版验收。详reading/operation-order-cpu-v1.md与operation-order-cpu-acceptance-v1.json。',
]
records=[]
for rel in M:
    old=(R/rel).read_bytes()
    if rel.endswith('.md'):
        if rel.endswith('implementation-log.md'):
            new=old+('\n\n## 2026-10-29：工序卡CPU包与完整训练设计\n\n'+'\n'.join('- '+p for p in paragraphs)+'\n').encode();assert new.startswith(old)
        else:
            at=old.index(b'\n')+1;addition=('\n'+'\n\n'.join('> '+p for p in paragraphs)+'\n\n').encode()
            new=old[:at]+addition+old[at:];assert new[:at]+new[at+len(addition):]==old
    else:
        text=old.decode();obj=json.loads(text);family=next(x for x in obj['families'] if x['family']=='Mistral/Ministral');before=copy.deepcopy(family)
        family['next']=next_step;entry=next(x for x in family['entries'] if x['name']=='Magistral推理')
        entry['state']='lab163_CPU_and_full_training_design_complete_formal_pages_pending';entry['next']=next_step
        family['reading_records']+=[f'reading/{N}.md'];key='operation_order_cpu_checkpoint';assert key not in family
        family[key]=dict(manifest=f'manifests/{N}.json',acceptance='operation-order-cpu-acceptance-v1.json',lab='labs/163-operation-order',
            worlds=1024,configuration_groups=256,candidates=24576,tests=10,negative_controls=4,package_members=24,
            final_package='operation-order-cpu-v1/package-v2/operation-order-v1.zip',BCD_training_implemented=False,
            formal_integration=False,family_complete=False)
        pos=text.index('"family": "Mistral/Ministral"');a=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[a:]);assert decoded==before
        block=text[a:a+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,a)+1:a]
        lines=json.dumps(family,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
        out=text[:a]+replacement+text[a+length:];assert json.loads(out)==obj
        restored=copy.deepcopy(family)
        for k in ['next','reading_records']:restored[k]=before[k]
        del restored[key];e=next(x for x in restored['entries'] if x['name']==entry['name']);previous=next(x for x in before['entries'] if x['name']==entry['name'])
        for k in ['state','next']:e[k]=previous[k]
        assert restored==before and out[:a]==text[:a] and out[a+len(replacement):]==text[a+length:];new=out.encode()
    (R/rel).write_bytes(new);records.append(rec(R/rel))
save(D/'maintenance-check.json',dict(passed=True,files=records,prior_entries_preserved=True))
files=[p for p in sorted(D.rglob('*')) if p.is_file()]+[R/f'research/reading/{N}.md',R/f'research/manifests/{N}.json',R/'research/operation-order-cpu-acceptance-v1.json']
save(D/'check-lock.json',dict(files=[rec(p) for p in files]+records,lab_files=lab,upstream_source_files_added=0,
    final_package_version='package-v2',whole_goal_complete=False))
print(json.dumps(dict(passed=True,lab_files=23,tests=10,negative_controls=4,goal_status='active')))
