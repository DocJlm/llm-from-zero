"""Accept bounded section4/source/B-data progress while preserving the full active goal."""
from datetime import datetime,timezone
from pathlib import Path
import ast,hashlib,json,re,subprocess

ROOT=Path(__file__).resolve().parents[1]
PARENT='4664b706323085c1d473470d63bc6f001e041701'
PRIOR='research/video-generation-cog-acceptance-v1.json'
OUT='research/video-generation-conditioning-acceptance-v1.json'
REVIEW='research/reading/multimodal-video-generation-conditioning-author-review-v1.json'
CANDIDATE='research/reading/multimodal-video-generation-course-candidate.md'
INTAKE='research/reading/multimodal-video-generation-intake-v1.md'
MUTABLE={'HANDOFF.md','research/implementation-log.md','research/curriculum-multimodal.md',CANDIDATE,INTAKE,
         'labs/112-video-generation/README.md','labs/112-video-generation/UPSTREAM_NOTICE.md'}


def raw(p):return (ROOT/p).read_bytes()
def read(p):return json.loads(raw(p))
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT)
def identity(p):
    b=raw(p);return dict(path=p,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def verify(r):assert all(identity(r['path'])[k]==r[k] for k in ['path','bytes','sha256']),r['path']
def save(p,v):
    with (ROOT/p).open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def prepend(p,note):
    b=raw(p);i=b.index(b'\n')+1;(ROOT/p).write_bytes(b[:i]+('\n'+note+'\n').encode('utf8')+b[i:])


def main():
    assert not (ROOT/OUT).exists() and not (ROOT/REVIEW).exists()
    assert git('rev-parse','HEAD').decode().strip()==PARENT and not git('diff','--cached','--name-only')
    changed={p.decode('utf8') for p in git('diff','--name-only','-z').split(b'\0') if p}
    assert changed=={CANDIDATE,'labs/112-video-generation/README.md','labs/112-video-generation/UPSTREAM_NOTICE.md'}
    prior=read(PRIOR)
    for r in prior['files']:
        if r['path'] not in MUTABLE:verify(r)
    marker='下方保留历史迁移记录。'.encode('utf8');history=raw('HANDOFF.md').split(marker,1)[1]
    assert dict(bytes=len(history),sha256=hashlib.sha256(history).hexdigest())==prior['handoff_history']
    old_log=raw('research/implementation-log.md');assert old_log==git('show',PARENT+':research/implementation-log.md')
    static=read('research/video-generation-conditioning-draft-static-v1.json')
    assert static['passed'] and static['candidate']==identity(CANDIDATE)
    assert (static['subsections'],static['math'],static['display_math'],static['tables'],static['prior_body_bytes_preserved'])==(48,234,62,5,43077)
    ledger=read('research/reading/multimodal-video-generation-conditioning-code-v1.json')
    assert len(ledger['files'])==18 and ledger['selected_lines']==3071 and ledger['whole_files']==14
    for r in ledger['files']:verify(r['source'])
    cpath='labs/112-video-generation/results/c3-conditioning-first-v1/report.json';c=read(cpath)
    assert c['passed'] and c['failure'] is None and len(c['checks'])==8 and all(r['passed'] for r in c['checks'])
    assert c['checks'][5]['detail']['decreases']==24
    assert c['checks'][-1]['detail']['expected_exception']=='TypeError' and not c['checks'][-1]['detail']['model_feature_success']
    for r in c['inputs']+c['source_files']+[c['checks'][-1]['detail']['configuration']]:verify(r)
    assert len(c['source_files'])==12 and len(c['nodes'])==25
    sources={r['source_path']:r for r in c['source_files']}
    for n in c['nodes']:
        source=raw(sources[n['file']]['path']).decode('utf8');pool=ast.parse(source).body;parts=n['name'].split('.')
        if len(parts)==2:pool=next(a for a in pool if isinstance(a,ast.ClassDef) and a.name==parts[0]).body
        item=next(a for a in pool if isinstance(a,(ast.ClassDef,ast.FunctionDef)) and a.name==parts[-1])
        assert (item.lineno,item.end_lineno)==(n['start'],n['end']) and hashlib.sha256(ast.get_source_segment(source,item).encode()).hexdigest()==n['sha256']
    for directory in ['b-data-first-v1','b-data-family-v2']:
        b=read('labs/112-video-generation/results/'+directory+'/report.json');assert b['passed'] and b['failure'] is None
        for r in b['inputs']+b['outputs']:verify(r)
        assert b['clips']==260 and b['trained_model_runs']==0
    audit_path='labs/112-video-generation/results/b-data-independent-audit-v1.json';audit=read(audit_path)
    assert audit['passed'] and audit['failure'] is None;verify(audit['script'])
    for version in audit['versions']:verify(version['index']);assert version['frame_occurrences_verified']==2340 and version['all_pixel_hashes_verified']
    assert not audit['versions'][0]['all_frame_split_gate_passed'] and audit['versions'][1]['all_frame_split_gate_passed']
    assert list(audit['versions'][0]['all_frame_overlap'].values())==[215,173,113,80,52]
    assert all(v==0 for v in audit['versions'][1]['all_frame_overlap'].values())
    for p in ['labs/112-video-generation/README.md','labs/112-video-generation/UPSTREAM_NOTICE.md']:
        for target in re.findall(r'\]\(([^)]+)\)',raw(p).decode('utf8')):
            if not target.startswith(('http://','https://','#')):assert (ROOT/p).parent.joinpath(target.split('#')[0]).exists()
    save(REVIEW,dict(candidate=identity(CANDIDATE),scope='author review of all new section4 and changed metadata; not independent or full1616 review',
        text_read_tools=['945c97','e87c6e'],research_note_and_C_contract_read_tool='e87c6e',
        B_v2_contract_read_tool='64167c',montage_viewed_tools=['4d19b9','64167c'],
        prior_body_bytes_unchanged=43077,static=identity('research/video-generation-conditioning-draft-static-v1.json'),
        C3_all_results_read_tool='83e4cd',B_all_frame_audit_read_tool='487691',
        pre_static_clarification='4.14 fixes data before EUS expectation and states joint data/time sampling assumptions',
        full1616_complete=False,formal1616=False))
    note='''> 2026-10-18续作：候选第1—4节已齐，48小节/234公式/62显示/5表，新增4.1—4.14作者全文复读，前43077正文bytes原样。Cog条件/Transformer/训练/采样选读18文件3071行（14全文），C3七有限检查+一预期旧配置TypeError达到预期；CFG真实50次调用24次下降，未修复或测画质。B原创材料采用family-v2：160/40/40/20段；首版首帧去重仍有全帧交叉，原件保留，独立重构两版各2340帧确认v2隔离集合零重叠。C采用合同已写，完整B/C/D、模型入口修复、5—8节/六答案/交互仍待续。下一步第5节片段续接及重建引导，从已有VDM全文/ A06出发；需要新长视频材料时再实际阅读。见reading/multimodal-video-generation-conditioning-v1.md及video-generation-conditioning-acceptance-v1.json。Goal active，私有制作，整书范围不缩减。
>
'''
    prepend(INTAKE,note.replace('reading/multimodal-video-generation-conditioning-v1.md','multimodal-video-generation-conditioning-v1.md'))
    prepend('research/curriculum-multimodal.md',note)
    title='最新续作定位（2026-10-18，CogVideoX全文/时间VAE/1616第3节完成候选）'.encode('utf8')
    b=raw('HANDOFF.md');assert b.count(title)==1
    (ROOT/'HANDOFF.md').write_bytes(b.replace(title,'此前续作定位（2026-10-18，CogVideoX全文/时间VAE/1616第3节完成候选）'.encode('utf8'),1))
    handoff=f'''> **最新续作定位（2026-10-18，1616第4节/条件源码/B素材family-v2）**：Goal active。父{PARENT}，e73ef4确认开始洁净；上一轮与本轮均progress。接收research/video-generation-conditioning-acceptance-v1.json。cb773e核PRIVATE，首版未完成不公开。
>
> **下一步第5节**：读reading/multimodal-video-generation-conditioning-v1.md和intake新前缀。第1—4节候选已齐，接片段续接/replacement/重建引导完整推导与近似界，从已读VDM2204.03458v2及A06解析例出发；不重复通读VDM/SVD/Cog，不把尚未采用新长视频文献算已读。然后第6—8节、完整B/C/D训练/采样/恢复/资源设计、六答案/交互/正式1616。统一理解生成/收束/17方向/家族/原文/Datawhale/最终公开全范围保留。
>
> **本批代码**：a6b399/213d2d下载固定7a1af715的16新文，仅.references；另补旧diffusion_video266—316和sgm/util6函数。实际18文件3071行、14全文，conditioning-code ledger精确范围；T5主体/SAT框架/采样器全964行未通读。无新论文/视频/Datawhale/16xx代理信用。文本视觉联合注意力、expert AdaLN非MoE、VP v与clean权重、CFG真实索引、EUS整除/启用边界进入正文。
>
> **C3首轮33512c**七有限检查+一预期接口异常达到预期，83e4cd全部值/50CFG/栈读回；12执行源25AST。C301/302两样本v误差与加权clean loss .0625/.25；C303嵌入替身，C304恒等patch，C305Identity注意力依赖；不是T5/完整Transformer。C306原VideoDDIM.denoise传50−训练timestep，首−949末31、24次下降，未执行solver状态更新。C307模拟rank10档4组丢8/9、5组完整；非多卡。C308原5B标量patch2在构造器695行TypeError，未来[1,2,2]适配/权重匹配尚未执行。无预训练权重/真实数据/GPU/训练。
>
> **B数据采用v2，v1保留**：ffd1a9首版60首帧组/260段，首帧检查过；6cde2c全帧查出train-val215/train-test173/val-test113重叠。66da16 family-v2按颜色+y12家族，每色4/1/1分组，所有x起点同split；分母160/40/40/20，方向/颜色均衡，OOD与test共场景。487691独立NumPy重构两版各2340帧/全部SHA，v1与OOD还重叠80/52，v2五项隔离均0。两张拼图4d19b9/64167c已看，材料是程序图像非模型生成。当前clips331964B/SHA66f163d446726dda044903e12d61cea4da68f770c05a6252c9f1ea1a9101e1bd；旧输入/脚本/report不可覆盖。完整B模型/超参/作业设计仍待续。
>
> **正文**70427B/SHA67aa11456e1719fbdc4546bf1ae78eb9c7f5d1ae38bfad74354d0f618c363103；440894严格234公式62显示5表21来源通过，945c97/e87c6e第4节全文作者读回。先前43077正文bytes保持。4.14固定数据再证分层时间期望、补各rank数据分布要求。正式仍240内容+7导航，无1616，无build/browser；全章尚未完成。
>
> **C合同与未完成**：C_ADOPTION_CONTRACT_V1.md固定SVD/Cog教学结构但未完成读者推理：SVD65×64修复、Cog首位/输出帧数、旧patch、CFG采样进度、I2V训练/推理scale差异、5B模型许可及权重身份均需采用阶段明确。不要把当前不运行完整模型等同阻塞或完成；用户要求完整实验设计，不默认下载权重/跑全训/云GPU。旧A/C1/C2不重跑，Guide23/83与其余旧边界保持。HANDOFF历史12558B原样、日志仅追加；无活会话待poll。
>
'''
    prepend('HANDOFF.md',handoff);assert raw('HANDOFF.md').split(marker,1)[1]==history
    log=f'''

## 2026-10-18：1616条件训练段、C3与B素材划分修正

父{PARENT}，e73ef4洁净，上一轮/本轮progress。固定7a1af715采用代码新增选读18文3071行/14全文，范围在conditioning-code ledger；没有新论文或Datawhale信用。33512c执行C3七有限检查+一预期配置接口TypeError，83e4cd全部结果读回。原denoise的CFG索引混用产生50项24次下降；EUS整数分组不整除时尾档缺失；明确替代T5/SAT/注意力/size1通信等依赖，无完整模型/优化器/GPU。

B初版ffd1a9通过首帧范围检查，6cde2c全帧审计发现跨split215/173/113重叠；原件保留。66da16按颜色+y家族修正v2，160训练/40验证/40测试/20速度外推，方向颜色均衡；487691不同NumPy算法重构两版各2340帧与完整SHA，v2五组隔离比较零重叠，v1与OOD还重叠80/52。4d19b9和64167c两拼图已看，非模型结果。完整B训练/模型/资源设计尚未完成，C采用合同明确后续接口修复。

候选第4节14小节已完整作者复读945c97/e87c6e，440894严格234公式62显示5表21来源通过；70427B，旧43077正文bytes原样。正式1616未建，240+7不变，无build/browser/新代理。下一步第5节续接重建引导，随后6—8/完整B/C/D/六题解交互/正式页。cb773e核PRIVATE，Goal active，全书原范围不缩减，持续私有备份。HANDOFF历史保持、日志仅追加，接收video-generation-conditioning-acceptance-v1.json。
'''
    with (ROOT/'research/implementation-log.md').open('ab') as f:f.write(log.encode('utf8'))
    assert raw('research/implementation-log.md').startswith(old_log)
    changed={p.decode('utf8') for p in git('diff','--name-only','-z').split(b'\0') if p};assert changed==MUTABLE
    files=sorted(changed|{p.decode('utf8') for p in git('ls-files','--others','--exclude-standard','-z').split(b'\0') if p})
    prefixes=('labs/112-video-generation/','research/acquire-video-generation-conditioning','research/record-video-generation-conditioning',
              'research/check-video-generation-conditioning','research/accept-video-generation-conditioning','research/video-generation-conditioning',
              'research/reading/multimodal-video-generation-conditioning','research/manifests/multimodal-video-generation-conditioning')
    assert all(p in MUTABLE or p.startswith(prefixes) for p in files)
    save(OUT,dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',
        previous_goal_turn_classification='progress',current_goal_turn_classification='progress',previous_receipt=identity(PRIOR),
        scope='section4 candidate, selected conditioning sources/C3, original B dataset v2, C adoption contract',
        declared_mutable_paths=sorted(MUTABLE),tracked_other_files_unchanged_against_parent=True,
        previous_batch_immutable_files_verified=sum(r['path'] not in MUTABLE for r in prior['files']),handoff_history=prior['handoff_history'],
        candidate=identity(CANDIDATE),static=identity('research/video-generation-conditioning-draft-static-v1.json'),author_review=identity(REVIEW),
        code_ledger=identity('research/reading/multimodal-video-generation-conditioning-code-v1.json'),code_selected_lines=3071,
        code_files_with_reading=18,code_whole_files=14,C3_runtime=identity(cpath),C3_finite_checks=7,C3_expected_interface_exceptions=1,
        B_current_index=identity('labs/112-video-generation/results/b-data-family-v2/clips.jsonl'),B_current_clips=260,
        B_independent_audit=identity(audit_path),B_first_version_overlap_retained=True,B_current_all_frame_split_gate_passed=True,
        pretrained_models_loaded=0,optimizer_updates=0,GPU_used=False,new_Datawhale_credit=False,new_independent_agent_review=False,
        complete_candidate_sections=[1,2,3,4],full1616_complete=False,formal1616=False,site_content_pages=240,site_navigation_pages=7,
        build_run=False,browser_run=False,full_B_C_D_designs_complete=False,whole_book_complete=False,public_release=False,
        private_repo_check_tool='cb773e',
        pending=['section5 continuation and reconstruction guidance from already read VDM/A06',
                 'sections6-8 and complete B/C/D model/training/inference/resource designs, adopted entry fixes',
                 'six answers/widgets/formal1616, unified/capstone/direction17/families/primary/Datawhale/final validation/public release'],
        files=[identity(p) for p in files],expected_files_with_receipt=len(files)+1))
    print(json.dumps(dict(receipt=OUT,files_with_receipt=len(files)+1,candidate=identity(CANDIDATE),C3='7 finite + 1 expected interface exception',B='family-v2,260 clips,0 required split overlap'),ensure_ascii=False))


if __name__=='__main__':main()
