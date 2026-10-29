from pathlib import Path
import copy, datetime, hashlib, json, subprocess

D=Path(__file__).resolve().parent
R=D.parents[1]
S=R/'.references'/D.name
N=D.name
M=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
def read(p): return json.loads(p.read_bytes())
def rec(p):
    b=p.read_bytes()
    return dict(path=p.relative_to(R).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,obj):
    with p.open('x',encoding='utf8',newline='\n') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def git(*args): return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*args],cwd=R)

start=read(D/'start.json')
assert git('rev-parse','HEAD').decode().strip()==start['parent_commit']
assert not git('diff','HEAD','--name-only').strip()
assert not git('diff','--cached','--name-only').strip()
assert read(D/'preservation-check.json')['passed']
counts=read(D/'reading-counts.json')
finite=read(D/'finite-checks-v1.json')
assert finite['passed'] and finite['groups']==11
for rel,sha in finite['source_sha256'].items():
    assert rec(R/rel)['sha256']==sha
journal=R/f'research/reading/{N}.jsonl'
rows=[json.loads(x) for x in journal.read_text('utf8').splitlines()]
assert len(rows)==54 and len({x['id'] for x in rows})==54
for x in rows:
    assert all(rec(R/x['path'])[k]==x[k] for k in ['path','bytes','sha256'])
for rel in M: assert (D/'before'/rel).read_bytes()==(R/rel).read_bytes()
save(D/'finite-run-v1.json',dict(command='.venv-resolution/Scripts/python.exe -B -X utf8 research/magistral-adopted-v1/finite-checks.py',
    observed_tool_chunk='a46683',observed_exit_code=0,script=rec(D/'finite-checks.py'),result=rec(D/'finite-checks-v1.json'),
    scope='Actual standard-library execution with explicit lightweight fixtures; no model/tokenizer/serving runtime.'))

next_step='按magistral-adopted-v1/adoption-next.md，制作原创Lab163完整A/B/C/D设计与独立可核CPU部分，再接Magistral家族/原文带读/实验正式页；复用已核版本和实现，保留论文与后续版本、原生与GGUF、专用token与普通文字及生命周期差异。'
summary=dict(date='2026-10-29',sealed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),parent_commit=start['parent_commit'],
    goal_status='active',status='version_cards_and_bounded_adoption_checks_accepted_lab_design_pending',
    **counts, fixed_HF_repositories=6, official_model_detail_pages=6, finite_groups=11,
    benchmark_cells=24, synthetic_card_loop_cases=6, prior_source_snapshots=685,cumulative_Mistral_source_snapshots=749,
    current_general_formal_files=33,articles=419,navigation=7,lab_index_unchanged=67218,
    new_formal_pages=0,new_site_builds=0,weight_downloads=0,full_models=0,full_tokenizers=0,full_parser_engines=0,
    training_steps=0,GPU_calls=0,dependency_installs=0,new_agents=0,cloud_cost=0,
    whole_family_complete=False,whole_goal_complete=False,public_release=False,
    old_hydration_cause_resolved=False,whole_book_performance_gate_complete=False,next=next_step)
save(D/'summary.json',summary)

sources=[rec(p) for p in sorted(S.rglob('*')) if p.is_file()]
assert len(sources)==64
save(R/f'research/manifests/{N}.json',dict(sources=sources,
    HF_repositories=read(D/'hf-inventory.json'),
    HF_acquisition=[json.loads(x) for x in (D/'acquired.jsonl').read_text('utf8').splitlines()],
    docs_acquisition=[json.loads(x) for x in (D/'docs-acquired.jsonl').read_text('utf8').splitlines()],
    tokenizer_and_initial_code=read(D/'details-acquired.json'),
    further_code=[json.loads(x) for x in (D/'code-acquired.jsonl').read_text('utf8').splitlines()],
    checkpoint_index_scope=read(D/'checkpoint-indices.json'),reading_counts=counts,journal=rec(journal),
    license_scope='Six Small cards declare Apache-2.0; no separate license file in those inventories. Medium is not assigned that license. Upstream snapshots are excluded from Git.',
    parser_scope='Current registered adapters and scoped configuration only; generic engine and complete service not executed.',
    context7='Discovery response only, fixed source files take precedence.'))
save(R/'research/magistral-adopted-acceptance-v1.json',dict(bounded_version_and_adoption_acceptance=True,
    summary=summary,manifest=f'manifests/{N}.json',report=f'reading/{N}.md',
    finite_checks=f'{N}/finite-checks-v1.json',full_runtime_or_lab_implementation_acceptance=False))

paragraphs=[
    '**最新版本与采用核查（Magistral）**：2026-10-29，父d39ff14f，Goal active。六HF仓库固定，54条记录；28去重新文本3384行含4源码572行，另新源码局部487行。六卡文字/折叠示例全读，三远程示例原图未看，旧报告与底层实现复用；新论文/Datawhale信用0。',
    '**实际检查与保全**：11组有限核查、24基准格和6合成流循环案例通过。2506/2507纯文本40960、2509视觉131072，官方2509 GGUF不附视觉；专用THINK34/35、133反例与日期/接口字段差异已存。旧685+新64快照累计749；正式33文件、426MD/67218Lab索引保全，419正文+7导航不变。0完整模型/训练/GPU/安装/新代理/云费。',
    '**直接下一步**：'+next_step+' 完整tokenizer/parser服务未运行；旧hydration与大chunk性能、其余家族/17方向/Datawhale和最终公开验收继续。详reading/magistral-adopted-v1.md与magistral-adopted-acceptance-v1.json。',
]
changed=[]
for rel in M:
    old=(R/rel).read_bytes()
    if rel.endswith('.md'):
        if rel.endswith('implementation-log.md'):
            new=old+('\n\n## 2026-10-29：Magistral版本与采用有限核查\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode()
            assert new.startswith(old)
        else:
            at=old.index(b'\n')+1
            addition=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode()
            new=old[:at]+addition+old[at:]
            assert new[:at]+new[at+len(addition):]==old
    else:
        text=old.decode('utf8');obj=json.loads(text)
        family=next(x for x in obj['families'] if x['family']=='Mistral/Ministral');before=copy.deepcopy(family)
        family['next']=next_step
        entry=next(x for x in family['entries'] if x['name']=='Magistral推理')
        entry['state']='versions_and_bounded_adoption_checked_original_lab_design_pending';entry['next']=next_step
        family['reading_records'] += [f'reading/{N}.md',f'reading/{N}.jsonl']
        key='magistral_adopted_checkpoint';assert key not in family
        family[key]=dict(manifest=f'manifests/{N}.json',acceptance='magistral-adopted-acceptance-v1.json',
            journal_rows=54,full_unique_files=28,new_partial_code_lines=487,finite_groups=11,
            full_runtime=False,original_lab_implemented=False,formal_integration=False,family_complete=False)
        pos=text.index('"family": "Mistral/Ministral"');a=text.rfind('{',0,pos)
        decoded,length=json.JSONDecoder().raw_decode(text[a:]);assert decoded==before
        block=text[a:a+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,a)+1:a]
        lines=json.dumps(family,ensure_ascii=False,indent=2).splitlines()
        replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
        out=text[:a]+replacement+text[a+length:];assert json.loads(out)==obj
        restore=copy.deepcopy(family)
        for k in ['next','reading_records']:restore[k]=before[k]
        del restore[key]
        restored_entry=next(x for x in restore['entries'] if x['name']==entry['name'])
        previous=next(x for x in before['entries'] if x['name']==entry['name'])
        for k in ['state','next']:restored_entry[k]=previous[k]
        assert restore==before and out[:a]==text[:a] and out[a+len(replacement):]==text[a+length:]
        new=out.encode('utf8')
    (R/rel).write_bytes(new);changed.append(rec(R/rel))
save(D/'maintenance-check.json',dict(passed=True,files=changed,other_entries_and_prior_checkpoint_preserved=True))
files=[p for p in sorted(D.rglob('*')) if p.is_file()]+[journal,R/f'research/reading/{N}.md',R/f'research/manifests/{N}.json',R/'research/magistral-adopted-acceptance-v1.json']
save(D/'check-lock.json',dict(files=[rec(p) for p in files]+changed,source_files=sources,
    whole_goal_complete=False,full_runtime=False))
print(json.dumps(dict(passed=True,journal_rows=54,sources=64,finite_groups=11,goal_status='active')))
