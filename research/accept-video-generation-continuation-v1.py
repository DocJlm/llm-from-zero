"""Accept section5/read-source/finite-R progress; keep the full book goal active."""
from datetime import datetime, timezone
from pathlib import Path
import ast
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PARENT = 'd92704e78ea8cd46ab0e8b1424aad85d6562f172'
PRIOR = 'research/video-generation-conditioning-acceptance-v1.json'
OUT = 'research/video-generation-continuation-acceptance-v1.json'
REVIEW = 'research/reading/multimodal-video-generation-continuation-author-review-v1.json'
CANDIDATE = 'research/reading/multimodal-video-generation-course-candidate.md'
INTAKE = 'research/reading/multimodal-video-generation-intake-v1.md'
STATIC = 'research/video-generation-continuation-draft-static-v1.json'
NOTE = 'research/reading/multimodal-video-generation-continuation-v1.md'
R_REPORT = 'labs/112-video-generation/results/r-continuation-first-v1/report.json'
MUTABLE = {'HANDOFF.md', 'research/implementation-log.md', 'research/curriculum-multimodal.md',
           CANDIDATE, INTAKE, 'labs/112-video-generation/README.md', 'labs/112-video-generation/UPSTREAM_NOTICE.md'}


def raw(p): return (ROOT / p).read_bytes()
def read(p): return json.loads(raw(p))
def git(*args): return subprocess.check_output(['git', *args], cwd=ROOT)
def identity(p):
    b = raw(p)
    return dict(path=p, bytes=len(b), sha256=hashlib.sha256(b).hexdigest())
def verify(r):
    assert all(identity(r['path'])[k] == r[k] for k in ['path', 'bytes', 'sha256']), r['path']
def save(p, data):
    with (ROOT / p).open('x', encoding='utf8', newline='\n') as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
def prepend(p, note):
    b = raw(p); i = b.index(b'\n') + 1
    (ROOT / p).write_bytes(b[:i] + ('\n' + note + '\n').encode('utf8') + b[i:])
def changed(): return {p.decode('utf8') for p in git('diff', '--name-only', '-z').split(b'\0') if p}


def main():
    assert not (ROOT / OUT).exists() and not (ROOT / REVIEW).exists()
    assert git('rev-parse', 'HEAD').decode().strip() == PARENT
    assert not git('diff', '--cached', '--name-only')
    assert changed() == {CANDIDATE, 'labs/112-video-generation/README.md', 'labs/112-video-generation/UPSTREAM_NOTICE.md'}
    prior = read(PRIOR)
    for r in prior['files']:
        if r['path'] not in MUTABLE: verify(r)
    marker = '下方保留历史迁移记录。'.encode('utf8')
    history = raw('HANDOFF.md').split(marker, 1)[1]
    assert dict(bytes=len(history), sha256=hashlib.sha256(history).hexdigest()) == prior['handoff_history']
    old_log = raw('research/implementation-log.md')
    assert old_log == git('show', PARENT + ':research/implementation-log.md')
    static = read(STATIC)
    assert static['passed'] and static['candidate'] == identity(CANDIDATE)
    assert (static['subsections'], static['math'], static['display_math'], static['tables'], static['prior_body_bytes_preserved']) == (64, 336, 85, 6, 64038)
    primary = read('research/manifests/multimodal-video-generation-self-forcing-primary-v1.json')
    for r in primary['files']: verify(r)
    pages = [json.loads(line) for line in raw('research/reading/multimodal-video-generation-self-forcing-paper-v1.jsonl').decode('utf8').splitlines()]
    assert [r['page'] for r in pages] == list(range(1, 20))
    for r in pages:
        assert r['state'] == 'text_and_rendered_page_read' and r['observation'] and r['tool']
        for k in ['text', 'image']: verify(r[k])
    ledger = read('research/reading/multimodal-video-generation-self-forcing-code-v1.json')
    assert len(ledger['files']) == 9 and ledger['read_lines'] == 1811 and ledger['whole_files'] == 8
    for r in ledger['files']:
        verify(r['source'])
        assert r['read_lines'] == sum(b-a+1 for a,b in r['read_ranges'])
        assert r['observation'] and r['tools']
    assert raw('labs/112-video-generation/LICENSE-SELF-FORCING-APACHE-2.0.txt') == raw('.references/multimodal-video-generation/self-forcing-v2/code/LICENSE')
    run = read(R_REPORT)
    assert run['passed'] and run['failure'] is None and len(run['checks']) == 8
    assert [r['id'] for r in run['checks']] == [f'R{i:02d}' for i in range(1, 9)] and all(r['passed'] for r in run['checks'])
    assert run['optimizer_updates'] == run['trained_model_runs'] == 0
    assert run['autograd_used'] and not run['GPU_used'] and not run['full_pipeline_run'] and not run['old_A06_rerun']
    for r in run['inputs'] + run['source_files']: verify(r)
    assert len(run['source_files']) == 3 and len(run['nodes']) == 4
    sources = {r['source_path']: r for r in run['source_files']}
    for n in run['nodes']:
        source = raw(sources[n['file']]['path']).decode('utf8'); pool = ast.parse(source).body; parts = n['name'].split('.')
        if len(parts) == 2: pool = next(a for a in pool if isinstance(a, ast.ClassDef) and a.name == parts[0]).body
        item = next(a for a in pool if isinstance(a, (ast.ClassDef, ast.FunctionDef)) and a.name == parts[-1])
        assert (item.lineno, item.end_lineno) == (n['start'], n['end'])
        assert hashlib.sha256(ast.get_source_segment(source, item).encode()).hexdigest() == n['sha256']
    for p in [NOTE, 'labs/112-video-generation/README.md', 'labs/112-video-generation/UPSTREAM_NOTICE.md']:
        for target in re.findall(r'\]\(([^)]+)\)', raw(p).decode('utf8')):
            if not target.startswith(('http://', 'https://', '#')):
                assert (ROOT / p).parent.joinpath(target.split('#')[0]).exists(), (p, target)
    warning = dict(tool='820038', category='UserWarning', origin='labs/112-video-generation/r_continuation_probe.py:51',
                   summary='torch.tensor(existing_tensor) copy construction recommendation; nonfatal',
                   stored_in_original_report=False, preserved_in=NOTE, rerun_to_remove_warning=False)
    save(REVIEW, dict(candidate=identity(CANDIDATE), scope='all new section5 and modified metadata author-read; not independent/full1616 review',
                     text_read_tools=['cee76f', '59763f'], final_sentence_read_tool='c2088b',
                     pre_static_change='5.9 general recurrence phrasing applies to any K, not only ten steps',
                     research_note_read_tool='6bf73d', R_spec_read_tool='180bb2', R_all_results_read_tool='f134fc',
                     static=identity(STATIC), prior_body_bytes_unchanged=64038, runtime_warning=warning,
                     full1616_complete=False, formal1616=False))
    note = '''> 2026-10-18续作：1616候选第1—5节已齐，64小节/336公式/85显示/6表/27来源；新增5.1—5.16已作者全文复读，前64038正文bytes保持。Self Forcing v2全19页图文、固定33593df3源码9文件1811行（8全文）实际阅读。R首次八项CPU机制检查通过，原tensor复制建议警告保留；无权重/训练/GPU/完整视频管线，旧A未重跑。下一步第6节已采用源码和C读者接口，第7节评价原文按需实际阅读，第8节与完整B/C/D设计，随后六答案/交互/正式1616。详见reading/multimodal-video-generation-continuation-v1.md及video-generation-continuation-acceptance-v1.json。正式240+7、1616未接入，Goal active、私有制作；整书17方向/家族/原文/Datawhale/最终公开范围不缩减。
>
'''
    prepend(INTAKE, note.replace('reading/multimodal-video-generation-continuation-v1.md', 'multimodal-video-generation-continuation-v1.md'))
    prepend('research/curriculum-multimodal.md', note)
    title = '最新续作定位（2026-10-18，1616第4节/条件源码/B素材family-v2）'
    b = raw('HANDOFF.md'); assert b.count(title.encode('utf8')) == 1
    (ROOT / 'HANDOFF.md').write_bytes(b.replace(title.encode('utf8'), title.replace('最新', '此前').encode('utf8'), 1))
    handoff = f'''> **最新续作定位（2026-10-18，1616第5节/重建引导/Self Forcing）**：Goal active。父{PARENT}，38ca7a本批开始洁净；上一轮与本轮均progress。接收research/video-generation-continuation-acceptance-v1.json。180bb2核PRIVATE，首版未完成不公开。
>
> **下一步第6—8节与完整B/C/D**：读reading/multimodal-video-generation-continuation-v1.md和intake新前缀。第1—5节候选已齐，直接接第6节源码路径与C采用入口（输入、帧数、旧patch、CFG、I2V scale、模型身份许可等未完成），第7节实际采用评价来源时再阅读，第8节/完整B/C/D模型训练采样恢复资源设计，然后六答案/交互/正式1616。统一理解生成/收束/17方向/家族/原文/Datawhale/最终公开全范围保留。用户要求完整实验设计，不默认下载权重、跑全训或云GPU。
>
> **实际新阅读**：Self Forcing2506.08009v2全19页文字与页图，PDF3902279B/SHA4374996e5afedccea389065da9371662f7ba04ec8e635aa4eacb3e1781043169。51ad45/ca89be/cd5e02/f29bba/3f68c8/1d40ec/d9d7e6全部页，逐页ledger；项目文字页已读、视频未播。固定33593df3e81fa3ec10239271dd2c100facac6de1源码9文1811行/8全文，causal_model只1—346行，未读全Wan/T5/VAE/外部kernel。该提交Sep2025早于论文v2Nov2025。DF2407.01392v4仍仅元数据摘要，Wan报告仍未通读；Datawhale新增0，16xx无新代理。VDM仅p4复核e48198，不重复全文信用。
>
> **R首轮820038**：八CPU有限检查通过，f134fc全部结果读回。R01三维精确均值773/2269、RG约.231375；输入autograd/矩阵/差分一致；R02观测转置链；R03跨级条件与边缘重抽不同；R04零接缝误差仍停；R05标量误差非视频曲线；R06原shift5/flow转换，t0最近档sigma约5/1004非0；R07原KV/RoPE配作者CPU attention、恒等投影，两槽最终V[3,4]，非Wan/原GPU核；R08标量完整梯度96与detach32。3来源4AST。Python3.13.7，torch2.9.1+cpu，1线程。脚本51行tensor复制建议UserWarning保留，未重跑消除；无优化器/权重/训练/GPU/完整管线，原输入/脚本/report冻结，旧A不重跑。
>
> **正文**92232B/SHA35732a5d9f5bbf7ec2fa71f413e9474ddb2a56edbbbcba3944793b4e4315e867；2baf21严格336公式85显示6表27来源通过；cee76f/59763f新段全文作者复读，c2088b读回5.9任意K表述。前64038正文bytes原样。第5节区分精确score/各向同性近似、训练前向历史/截断梯度、context0非零sigma、全局RoPE/局部槽、缓存有界/全输出保存。正式仍240+7、无1616、无build/browser；全章与完整B/C/D未完成。
>
> **已有边界保持**：B当前family-v2的260段与独立全帧隔离检查、v1重叠反例不动；C1异常/C2七过一失败与单项复核/C3七有限+一旧patch接口异常均原样。Guide23/83、Multisample摘要等旧边界保持。原许可字节与改动声明已补。HANDOFF历史12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持，日志仅追加；无活会话待poll。
>
'''
    prepend('HANDOFF.md', handoff)
    assert raw('HANDOFF.md').split(marker, 1)[1] == history
    log = f'''

## 2026-10-18：1616续接重建引导、Self Forcing与R有限检查

父{PARENT}，38ca7a开始洁净；上一轮/本轮progress。新增Self Forcing v2全19页文字/页图实际阅读及固定33593df3代码9文1811行/8全文；逐页/逐文件观察和身份单独保存。代码早于论文v2，未扩大到Wan主体、DF原文、视频或Datawhale；VDMp4只复核，旧A不重跑。论文随机退出与推理全步、截断梯度、印刷flow约定、context0最近非零档、有界cache与整段output保存的边界进入正文。

820038首轮执行R八有限检查通过，f134fc全部值读回，规格先于运行。3源4AST，原KV/RoPE配明确替代CPU attention，其他解析/标量例和输入autograd；无预训练权重、优化器、完整训练、GPU或视频质量结果。脚本51行torch.tensor复制建议UserWarning保留于研究记录/接收收据，不修改原脚本/report来重跑消除。

第5节16小节完成作者复读cee76f/59763f，5.9修正一般K措辞并c2088b读回。2baf21严格336公式85显示6表27来源，候选92232B、前64038正文bytes原样。研究记录6bf73d读回，R规格180bb2读回。正式仍240+7、无1616，无build/browser/独立代理审阅。本批接收video-generation-continuation-acceptance-v1.json；后续6—8节/完整B/C/D/六答案交互正式页及整书原范围全部保留，Goal active。180bb2核PRIVATE，持续私有备份；HANDOFF历史保持、日志仅追加。
'''
    with (ROOT / 'research/implementation-log.md').open('ab') as f: f.write(log.encode('utf8'))
    assert raw('research/implementation-log.md').startswith(old_log) and changed() == MUTABLE
    files = sorted(changed() | {p.decode('utf8') for p in git('ls-files', '--others', '--exclude-standard', '-z').split(b'\0') if p})
    prefixes = ('labs/112-video-generation/', 'research/acquire-video-generation-self-forcing',
                'research/record-video-generation-self-forcing', 'research/check-video-generation-continuation',
                'research/accept-video-generation-continuation', 'research/video-generation-continuation',
                'research/reading/multimodal-video-generation-continuation', 'research/reading/multimodal-video-generation-self-forcing',
                'research/manifests/multimodal-video-generation-continuation', 'research/manifests/multimodal-video-generation-self-forcing')
    assert all(p in MUTABLE or p.startswith(prefixes) for p in files)
    save(OUT, dict(created_at=datetime.now(timezone.utc).isoformat(), parent=PARENT, goal_status='active',
                   previous_goal_turn_classification='progress', current_goal_turn_classification='progress',
                   previous_receipt=identity(PRIOR), scope='section5 candidate, Self Forcing primary/selected source reading, R finite checks',
                   declared_mutable_paths=sorted(MUTABLE), tracked_other_files_unchanged_against_parent=True,
                   previous_batch_immutable_files_verified=sum(r['path'] not in MUTABLE for r in prior['files']),
                   handoff_history=prior['handoff_history'], candidate=identity(CANDIDATE), static=identity(STATIC), author_review=identity(REVIEW),
                   paper_ledger=identity('research/reading/multimodal-video-generation-self-forcing-paper-v1.jsonl'), new_paper_pages_read=19,
                   code_ledger=identity('research/reading/multimodal-video-generation-self-forcing-code-v1.json'),
                   code_files_with_reading=9, code_selected_lines=1811, code_whole_files=8, full_repository_read=False,
                   R_runtime=identity(R_REPORT), R_finite_checks_passed=8, R_original_source_files=3, R_original_ast_nodes=4,
                   runtime_warning=warning, autograd_used=True, pretrained_models_loaded=0, optimizer_updates=0,
                   GPU_used=False, full_model_pipeline_run=False, old_A06_rerun=False, new_Datawhale_credit=False,
                   new_independent_agent_review=False, complete_candidate_sections=[1,2,3,4,5], full1616_complete=False,
                   formal1616=False, site_content_pages=240, site_navigation_pages=7, build_run=False, browser_run=False,
                   full_B_C_D_designs_complete=False, whole_book_complete=False, public_release=False, private_repo_check_tool='180bb2',
                   pending=['section6 adopted source walkthrough and C interface/identity/license resolutions',
                            'section7 evaluation primary reading as adopted; section8 and complete B/C/D model/training/sampling/recovery/resource designs',
                            'six answers/widgets/formal1616; unified/capstone/direction17/families/primary/Datawhale/final validation/public release'],
                   files=[identity(p) for p in files], expected_files_with_receipt=len(files)+1))
    print(json.dumps(dict(receipt=OUT, files_with_receipt=len(files)+1, candidate=identity(CANDIDATE),
                          R_passed=8, new_paper_pages=19, code_lines=1811), ensure_ascii=False))


if __name__ == '__main__': main()
