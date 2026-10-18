"""Accept section6, official SAT release selection and bounded C4 evidence."""
from datetime import datetime, timezone
from pathlib import Path
import ast
import hashlib
import json
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PARENT='45672f7f6b812c807c881b15f92d5d38f5db1982'
PRIOR='research/video-generation-continuation-acceptance-v1.json'
OUT='research/video-generation-release-acceptance-v1.json'
REVIEW='research/reading/multimodal-video-generation-release-author-review-v1.json'
CANDIDATE='research/reading/multimodal-video-generation-course-candidate.md'
INTAKE='research/reading/multimodal-video-generation-intake-v1.md'
STATIC='research/video-generation-release-draft-static-v1.json'
NOTE='research/reading/multimodal-video-generation-release-v1.md'
FIRST='labs/112-video-generation/results/c4-release-first-v1/report.json'
RECHECK='labs/112-video-generation/results/c4-sampler-recheck-v1/report.json'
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
def changed():return {p.decode('utf8') for p in git('diff','--name-only','-z').split(b'\0') if p}


def verify_execution(report):
    for r in report['inputs']+report['source_files']:verify(r)
    sources={r['source_path']:r for r in report['source_files']}
    for n in report['nodes']:
        source=raw(sources[n['file']]['path']).decode('utf8');tree=ast.parse(source)
        if n['kind']=='statement':
            item=next(a for a in ast.walk(tree) if isinstance(a,ast.stmt) and a.lineno==n['start'] and a.end_lineno==n['end'])
        else:
            parts=n['name'].split('.');pool=tree.body
            if len(parts)==2:pool=next(a for a in pool if isinstance(a,ast.ClassDef) and a.name==parts[0]).body
            item=next(a for a in pool if isinstance(a,(ast.ClassDef,ast.FunctionDef)) and a.name==parts[-1])
        assert (item.lineno,item.end_lineno)==(n['start'],n['end'])
        assert hashlib.sha256(ast.get_source_segment(source,item).encode()).hexdigest()==n['sha256']
    assert report['failure'] is None and not report['full_model_run'] and not report['checkpoint_weights_loaded']
    assert not report['GPU_used'] and report['optimizer_updates']==0


def main():
    assert not (ROOT/OUT).exists() and not (ROOT/REVIEW).exists()
    assert git('rev-parse','HEAD').decode().strip()==PARENT and not git('diff','--cached','--name-only')
    assert changed()=={CANDIDATE,'labs/112-video-generation/README.md','labs/112-video-generation/UPSTREAM_NOTICE.md'}
    prior=read(PRIOR)
    for r in prior['files']:
        if r['path'] not in MUTABLE:verify(r)
    marker='下方保留历史迁移记录。'.encode('utf8');history=raw('HANDOFF.md').split(marker,1)[1]
    assert dict(bytes=len(history),sha256=hashlib.sha256(history).hexdigest())==prior['handoff_history']
    old_log=raw('research/implementation-log.md');assert old_log==git('show',PARENT+':research/implementation-log.md')
    static=read(STATIC);assert static['passed'] and static['candidate']==identity(CANDIDATE)
    assert (static['subsections'],static['math'],static['display_math'],static['tables'],static['prior_body_bytes_preserved'])==(78,370,97,6,84337)
    ledger=read('research/reading/multimodal-video-generation-release-code-v1.json')
    assert len(ledger['files'])==19 and ledger['read_lines']==2682 and ledger['whole_files']==11
    for r in ledger['files']:verify(r['source']);assert r['observation'] and r['tool']
    for k in ['source','previous']:verify(ledger['reused_license'][k])
    first=read(FIRST);again=read(RECHECK)
    verify_execution(first);verify_execution(again)
    assert [r['id'] for r in first['checks'] if r['passed']]==['C401','C402','C403','C407']
    assert not first['passed'] and all('DEFAULT_GUIDER' in r['error'] for r in first['checks'] if not r['passed'])
    assert again['passed'] and [r['id'] for r in again['checks']]==['C404','C405','C406'] and all(r['passed'] for r in again['checks'])
    assert (len(first['source_files']),len(first['nodes']),len(again['source_files']),len(again['nodes']))==(12,23,11,18)
    for r in again['checks'][:2]:
        d=r['detail'];assert (d['solver_steps'],d['denoiser_batch_calls'],d['logical_branch_evaluations'],d['randn_like_calls'])==(50,50,100,97)
    assert again['checks'][1]['detail']['output']==7 and again['checks'][2]['detail']['bitwise_restored']
    images=first['checks'][-1]['detail'];verify(images['input'])
    for r in images['outputs']:verify(r['file'])
    for p in [NOTE,'labs/112-video-generation/README.md','labs/112-video-generation/UPSTREAM_NOTICE.md','labs/112-video-generation/C_RELEASE_CONTRACT_V2.md']:
        for target in re.findall(r'\]\(([^)]+)\)',raw(p).decode('utf8')):
            if not target.startswith(('http://','https://','#')):assert (ROOT/p).parent.joinpath(target.split('#')[0]).exists(),(p,target)
    save(REVIEW,dict(candidate=identity(CANDIDATE),scope='new6.1-6.14 author review; not independent/full1616 review',
        text_read_tools=['0b4b71','1dc1e3'],static=identity(STATIC),prior_body_bytes_unchanged=84337,
        C_contract_read_tool='7045d5',C_contract_sentence_correction_read_tool='04bfea',research_note_read_tool='04bfea',
        first_C4_all_results_read_tool='33525d',recheck_all_results_read_tool='5ca7ac',three_preprocessing_png_view_tool='5ca7ac',
        C4_first_status='4 passed, 3 harness construction failures; unchanged',C4_recheck_status='only failed 3, all passed',
        actual_checkpoint_restore_scope='same-process memory CPU solver/oracle; not disk/full model/cross-device',
        full1616_complete=False,formal1616=False))
    note='''> 2026-10-18续作：候选1—6节已齐，78小节/370公式/97显示/6表/33来源。第6节14小节作者全文复读，前84337正文bytes保持。官方说明将原5B导向SAT v1.0，已固定4aebdb4b661d351f35c329d8433dfce3b3929907，实际选读19文2682行/11全文；停止把后期1.5构造器强配旧配置。C4首轮四过三脚手架NameError，原件保留，限定复核三项通过；reader预处理/形状计划/进度CFG与C采用合同v2已写。无权重/完整模型/GPU，内存恢复不是磁盘检查点。下一步第7节FVD/VBench等实际采用原文与必要代码，后第8节/完整B/C/D/六答案交互正式1616。见reading/multimodal-video-generation-release-v1.md与video-generation-release-acceptance-v1.json。Goal active、私有制作，正式240+7，整书17方向/家族/原文/Datawhale/最终公开范围不缩减。
>
'''
    prepend(INTAKE,note.replace('reading/multimodal-video-generation-release-v1.md','multimodal-video-generation-release-v1.md'))
    prepend('research/curriculum-multimodal.md',note)
    title='最新续作定位（2026-10-18，1616第5节/重建引导/Self Forcing）'
    b=raw('HANDOFF.md');assert b.count(title.encode('utf8'))==1
    (ROOT/'HANDOFF.md').write_bytes(b.replace(title.encode('utf8'),title.replace('最新','此前').encode('utf8'),1))
    handoff=f'''> **最新续作定位（2026-10-18，1616第6节/官方SAT v1.0/C4）**：Goal active。父{PARENT}，4c682b开始洁净；上一轮与本轮均progress。接收research/video-generation-release-acceptance-v1.json。3188fc核PRIVATE，完整首版前不公开。
>
> **下一步直接第7节**：读reading/multimodal-video-generation-release-v1.md、C_RELEASE_CONTRACT_V2.md与intake最新前缀。候选1—6节已齐；采用FVD/VBench等评价来源时实际阅读全文与必要实现，不能把引用列表计通读；接第8节、完整B/C/D模型/训练/采样/启动恢复/输出与资源设计，六答案/交互/全章作者复读/正式1616。统一理解生成/收束/17方向/家族/论文博客/Datawhale/最终公开全范围保留。用户要完整实验设计，不默认下载权重/全训/云GPU。
>
> **采用路线改变**：turn857view1的SAT README说明后期main只支持1.5；turn858view0官方v1.0用于原2B/5B/I2V，11d57b解析固定4aebdb4b661d351f35c329d8433dfce3b3929907。不再把后期7a1af715构造器改tuple去强配旧5B。ab1ae5取得18文本、ace448补3工具，快照仅.references；实际19文件2682行/11全文，release-code台账逐项范围；LICENSE与此前Apache完全相同复用，不新增阅读。vae_modules/utils仅下载未读，其他部分文件不计全文。无新论文/Datawhale/视频/16xx代理。ffaf3e只读查ledger字段/猜路径失败，beec30/2c0ef7按实际格式修正，非阻塞。
>
> **C4首轮56262e**：C401/402/403/407通过，C404—406因作者AST环境漏原DEFAULT_GUIDER常量而NameError、未进入solver，33525d全值/栈已读。原规格/输入/脚本/report保持。864d9b只补常量并复核三失败项通过，5ca7ac全系数/值已读；没有重跑四过项。首轮12源23AST（含5原采样语句），复核11源18定义。原Conv2d patch2、13→49/11→41/9→33、单帧多帧scale.7/逆scale、原50步SDE solver的50batch/100分支/97随机调用已有限检查；非完整模型/VAE/T5/GPU。
>
> **显式适配与结果**：c_release_interfaces_v1.py保留原文件身份，提供cover-center PNG、形状计划及派生progress CFG；原CFG仍N−训练t、24次下降、末1.123397946，reader i/(N−1)首1末7，不称质量改善。C406同进程内存恢复47+3步与不中断8.553137779逐位同，丢历史8.511298180/错RNG8.504354477；没有磁盘/跨进程/全模型恢复。C407仅实际65×64 RGB几何/写入，非全EXIF/alpha组合；原图+2PNG 5ca7ac逐张看过。原云盘权重未取得、实际bytes/SHA/加载未知；完整C/D须按本地自备权重设计，不能把下载当完成前提或阻塞。
>
> **正文与审读**112424B/SHAf511041c88030eadd994b5a76eb90a53e8d2f746e9c0f93807f044187cef1088，7045d5严格370公式97显示6表33来源；0b4b71/1dc1e3新14小节全文读，前84337正文bytes原样。C合同7045d5读后改源图误句，04bfea读回合同句与研究记录。正式仍240+7，无1616、build/browser；完整B/C/D尚未完成。
>
> **保留**：B family-v2的260段/全帧隔离证据与v1反例；旧C1/C2/C3/R报告及失败警告，Guide23/83、Multisample摘要等边界原样。读者入口仍需完整权重/依赖/初始化、样本矩阵、媒体读回、持久恢复和评测；不要称本批已整模型运行。HANDOFF历史12558B原样、日志仅追加，无活会话待poll。
>
'''
    prepend('HANDOFF.md',handoff);assert raw('HANDOFF.md').split(marker,1)[1]==history
    log=f'''

## 2026-10-18：1616公开实现段、官方SAT v1.0与C4

父{PARENT}，4c682b洁净；上一轮/本轮progress。官方SAT版本说明turn857view1/turn858view0改变采用方向：原5B固定v1.0 4aebdb4，不强配后期1.5主分支。实际19文2682行/11全文，来源范围见release-code ledger，无新论文/Datawhale，模型权重未取得。MODEL_LICENSE和Apache分对象核对，源码快照不提交。

56262e C4首轮四过三失败，33525d全部读回；三项因为脚手架漏DEFAULT_GUIDER常量而构造NameError，并非模型失败。保留原规格/输入/脚本/report，864d9b只复核失败三项通过；5ca7ac全部50项系数/恢复值与三PNG查看。原Conv2d空间patch、3+2解码49帧、scale.7、50步SDE solver随机97次均有有限证据；reader progress CFG明确改动，内存恢复不是持久检查点。无完整模型/权重/训练/GPU。C采用合同v2和读者接口已保存，完整C仍待作业矩阵/本地权重身份/媒体/恢复/评测设计。

候选第6节14小节0b4b71/1dc1e3全文读，7045d5严格370公式97显示6表33来源通过，112424B，旧84337正文bytes保持。C合同源图误句改后04bfea读回，研究记录同次阅读。正式240+7、无1616、无build/browser/新代理。下一步第7节评价原文，后8节/完整B/C/D/六题解交互正式页以及整书原范围不缩减。3188fc核PRIVATE，接收video-generation-release-acceptance-v1.json，Goal active，继续私有同步；历史后缀保持、日志仅追加。
'''
    with (ROOT/'research/implementation-log.md').open('ab') as f:f.write(log.encode('utf8'))
    assert raw('research/implementation-log.md').startswith(old_log) and changed()==MUTABLE
    files=sorted(changed()|{p.decode('utf8') for p in git('ls-files','--others','--exclude-standard','-z').split(b'\0') if p})
    prefixes=('labs/112-video-generation/','research/acquire-video-generation-release','research/record-video-generation-release',
        'research/check-video-generation-release','research/accept-video-generation-release','research/video-generation-release',
        'research/reading/multimodal-video-generation-release','research/manifests/multimodal-video-generation-release')
    assert all(p in MUTABLE or p.startswith(prefixes) for p in files)
    save(OUT,dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',
        previous_goal_turn_classification='progress',current_goal_turn_classification='progress',previous_receipt=identity(PRIOR),
        scope='section6 candidate, official original SAT release selection, C4 finite checks/reader interfaces/C contract v2',
        declared_mutable_paths=sorted(MUTABLE),tracked_other_files_unchanged_against_parent=True,
        previous_batch_immutable_files_verified=sum(r['path'] not in MUTABLE for r in prior['files']),handoff_history=prior['handoff_history'],
        candidate=identity(CANDIDATE),static=identity(STATIC),author_review=identity(REVIEW),
        code_ledger=identity('research/reading/multimodal-video-generation-release-code-v1.json'),code_selected_lines=2682,
        code_files_with_reading=19,code_whole_files=11,full_repository_read=False,new_paper_credit=False,new_Datawhale_credit=False,
        C4_first=identity(FIRST),C4_first_passed=4,C4_first_failed=3,C4_first_failure_kind='author harness missing module constant',
        C4_recheck=identity(RECHECK),C4_recheck_only_failed_three=True,C4_recheck_passed=3,
        C4_restore_scope='same-process in-memory CPU solver/oracle; disk persistence not tested',
        new_independent_agent_review=False,pretrained_models_loaded=0,optimizer_updates=0,GPU_used=False,full_model_pipeline_run=False,
        complete_candidate_sections=[1,2,3,4,5,6],full1616_complete=False,formal1616=False,site_content_pages=240,site_navigation_pages=7,
        build_run=False,browser_run=False,full_B_C_D_designs_complete=False,whole_book_complete=False,public_release=False,
        private_repo_check_tool='3188fc',pending=['section7 actual adopted evaluation primary sources and necessary code',
            'section8 and complete B/C/D model/training/sampling/startup/recovery/output/resource designs',
            'six answers/widgets/formal1616; unified/capstone/direction17/families/primary/Datawhale/final validation/public release'],
        files=[identity(p) for p in files],expected_files_with_receipt=len(files)+1))
    print(json.dumps(dict(receipt=OUT,files_with_receipt=len(files)+1,candidate=identity(CANDIDATE),C4_first='4 passed / 3 harness failures',
                         C4_recheck='only 3 failed cases passed',code_lines=2682),ensure_ascii=False))


if __name__=='__main__':main()
