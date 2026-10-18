"""Accept a bounded CogVideoX research/writing batch, never whole-goal completion."""
from datetime import datetime, timezone
from pathlib import Path
import ast
import hashlib
import json
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PARENT='c5ca5fe48faf3b39b8fe287e1eb7a7f7033ef074'
PRIOR='research/video-generation-svd-acceptance-v1.json'
OUT='research/video-generation-cog-acceptance-v1.json'
REVIEW='research/reading/multimodal-video-generation-cog-author-review-v1.json'
CANDIDATE='research/reading/multimodal-video-generation-course-candidate.md'
INTAKE='research/reading/multimodal-video-generation-intake-v1.md'
MUTABLE={'HANDOFF.md','research/implementation-log.md','research/curriculum-multimodal.md',CANDIDATE,INTAKE,
         'labs/112-video-generation/README.md','labs/112-video-generation/UPSTREAM_NOTICE.md'}


def raw(p):return (ROOT/p).read_bytes()
def read(p):return json.loads(raw(p))
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT)
def identity(p):
    b=raw(p);return dict(path=p,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def verify(row):assert all(identity(row['path'])[k]==row[k] for k in ['path','bytes','sha256']),row['path']
def save(p,value):
    with (ROOT/p).open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def prepend(p,note):
    b=raw(p);cut=b.index(b'\n')+1;(ROOT/p).write_bytes(b[:cut]+('\n'+note+'\n').encode('utf8')+b[cut:])


def main():
    assert not (ROOT/OUT).exists() and not (ROOT/REVIEW).exists()
    assert git('rev-parse','HEAD').decode().strip()==PARENT and not git('diff','--cached','--name-only')
    changed={p.decode('utf8') for p in git('diff','--name-only','-z').split(b'\0') if p}
    assert changed=={CANDIDATE,'labs/112-video-generation/README.md','labs/112-video-generation/UPSTREAM_NOTICE.md'},changed
    prior=read(PRIOR)
    for row in prior['files']:
        if row['path'] not in MUTABLE:verify(row)
    marker='下方保留历史迁移记录。'.encode('utf8');history=raw('HANDOFF.md').split(marker,1)[1]
    assert dict(bytes=len(history),sha256=hashlib.sha256(history).hexdigest())==prior['handoff_history']
    old_log=raw('research/implementation-log.md');assert old_log==git('show',PARENT+':research/implementation-log.md')
    static=read('research/video-generation-cog-draft-static-v1.json')
    assert static['passed'] and static['candidate']==identity(CANDIDATE)
    assert (static['subsections'],static['math'],static['display_math'],static['tables'],static['prior_body_bytes_preserved'])==(34,154,43,4,32844)
    primary=read('research/manifests/multimodal-video-generation-cog-primary-v1.json')
    assert primary['state']=='complete' and primary['page_count']==30
    for row in primary['files']:verify(row)
    paper=[json.loads(l) for l in raw('research/reading/multimodal-video-generation-cog-paper-v1.jsonl').decode('utf8').splitlines()]
    assert len(paper)==30
    for row,page in zip(paper,primary['pages']):
        assert row['page']==page['page'] and row['state']=='read_text_and_rendered_page' and row['observation']
        for key in ['text','image']:assert row[key]==page[key];verify(row[key])
    code=read('research/reading/multimodal-video-generation-cog-code-v1.json')
    assert len(code['files'])==11 and code['total_selected_lines']==3141 and code['full_files']==6
    for row in code['files']:verify(row['source'])
    first_path='labs/112-video-generation/results/c2-cog-first-v1/report.json'
    retry_path='labs/112-video-generation/results/c2-cog-boundary-recheck-v1/report.json'
    first,retry=read(first_path),read(retry_path)
    assert first['passed'] is False and first['failure'] is None
    assert [c['id'] for c in first['checks']]==[f'C20{i}' for i in range(1,9)]
    assert [c['passed'] for c in first['checks']]==[True]*6+[False,True]
    assert 'ValueError: torch.cat(): expected a non-empty list of Tensors' in first['checks'][6]['error']
    assert retry['passed'] and retry['exception']=='ValueError' and retry['decoder_calls']==0 and not retry['model_feature_success']
    for row in first['inputs']+first['source_files']+retry['inputs']+[retry['source']]:verify(row)
    assert len(first['source_files'])==6
    sources={r['source_path']:r for r in first['source_files']}
    for node in first['nodes']:
        source=raw(sources[node['file']]['path']).decode('utf8');pool=ast.parse(source).body;parts=node['name'].split('.')
        if len(parts)==2:pool=next(n for n in pool if isinstance(n,ast.ClassDef) and n.name==parts[0]).body
        item=next(n for n in pool if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name==parts[-1])
        assert (item.lineno,item.end_lineno)==(node['start'],node['end'])
        assert hashlib.sha256(ast.get_source_segment(source,item).encode()).hexdigest()==node['original_segment_sha256']
    assert raw('labs/112-video-generation/LICENSE-COG-APACHE-2.0.txt')==raw('.references/multimodal-video-generation/cogvideox-v3/code/LICENSE')
    for p in ['labs/112-video-generation/README.md','labs/112-video-generation/UPSTREAM_NOTICE.md']:
        for target in re.findall(r'\]\(([^)]+)\)',raw(p).decode('utf8')):
            if not target.startswith(('http://','https://','#')):assert (ROOT/p).parent.joinpath(target.split('#')[0]).exists()
    save(REVIEW,dict(candidate=identity(CANDIDATE),scope='author review of new3.11-3.16 and changed source/status metadata; not independent or full1616 review',
        text_read_tools=['30187a','fdcd6f'],research_note_and_lab_read_tool='fdcd6f',
        prior_body_bytes_unchanged=32844,static=identity('research/video-generation-cog-draft-static-v1.json'),
        first_results_read_tool='42bf6a',boundary_recheck_read_tool='734323',
        section3_complete_as_candidate=True,full1616_complete=False,formal1616=False))
    progress='''> 2026-10-18续作：CogVideoX2408.06072v3全部30页文字与页图已读；官方7a1af715选定11文件共3141行，其中6文件全文，精确范围见Cog台账。Lab112 C2首轮7通过/1异常类型预判失败，原始脚本/规格/报告保持；仅C207复核正确确认ValueError（非模型功能成功）。候选第1—3节已齐，34小节、154公式/43显示/4表，原32844正文bytes不变。下一步冻结B原创短片输入、C采用合同，并实际读取CogTransformer/条件/采样源码写第4节及后续；完整B/C/D、六答案/交互/正式1616仍未完成。Cog不再仅摘要；Wan仍仅入口。见reading/multimodal-video-generation-cog-v1.md和video-generation-cog-acceptance-v1.json。Goal active，首版未完成，私有制作。
>
'''
    prepend(INTAKE,progress.replace('reading/multimodal-video-generation-cog-v1.md','multimodal-video-generation-cog-v1.md'))
    prepend('research/curriculum-multimodal.md',progress)
    title='最新续作定位（2026-10-18，SVD全文/采用源码/1616第3节前半）'.encode('utf8')
    b=raw('HANDOFF.md');assert b.count(title)==1
    (ROOT/'HANDOFF.md').write_bytes(b.replace(title,'此前续作定位（2026-10-18，SVD全文/采用源码/1616第3节前半）'.encode('utf8'),1))
    handoff=f'''> **最新续作定位（2026-10-18，CogVideoX全文/时间VAE/1616第3节完成候选）**：Goal active。父{PARENT}；上一轮与本轮均progress。接收research/video-generation-cog-acceptance-v1.json；30187a核PRIVATE，首版未完成，不公开。
>
> **下一步**：读reading/multimodal-video-generation-cog-v1.md与intake新前缀；第3节已到3.16，不再从SVD/Cog摘要阶段重启。冻结B原创短片输入和C采用合同，继续实际读CogTransformer/条件/采样源码，写第4节及余4—8；随后完整B/C/D、六题解/交互/正式1616。Wan仍入口元数据，确有采用必要才读对应报告/代码，不能混2.1/2.2。全书17方向、家族、原文、Datawhale、统一多模态/收束、最终公开范围保留。
>
> **阅读**：Cog2408.06072v3 PDF14790587B/SHA699795d3cfdf7acef250e0e28043b001e31ae7ab101f35fd079370c43f6473f3；全30页文字/页图已读，逐页ledger。23页prompt仅参考材料；28页说明总分单独0—5，解决表4非子项求和疑问。表3的5B五最佳/实际四项、表5序列700k/表6max82k口径仍不擅释。源zai-org/CogVideo 7a1af7154511e0ce4e4be8d62faa8c5e5a3532d2，a79edc/b1f9de取得11文；实际3141行/6全文，source ledger清楚，其余未读，快照不提交。未看视频/新增引用论文或Datawhale。
>
> **C2实际**：e6ed8a首轮7过1败（C207预猜RuntimeError，实际ValueError），42bf6a全值/栈读回；734323只复核C207并确认decoder0调用。原first report/脚本/规格不可覆盖。C201首帧池化17→5→17，C202不对齐16→4→13；C203单层因果缓存等价，C204 GN跨时间；C205原小随机Encoder391040/Decoder621987，末帧扰动令首latent变约.198373，不是预训练重建。C206原engine+wrapper+显式记录父类/原无卷积upsampler，13latent去首分六块输出形状48，不是完整视频生成。6源{len(first['nodes'])}AST；CP只size1查询替代，无后端/通信/训练/GPU/权重/数据。
>
> **正文与采用**：候选47205B/SHA4af496d4cff741174c90c8d4e3b9592457306d94540b1f212aa08f2bfc1a2956，07439f严格154公式43显示4表12来源通过，30187a/fdcd6f新段全文作者读回。以前32844正文bytes原样；1—3节共34小节，1616整章未完。3.11首帧形状，3.12C16与C4标量/位置数，3.13缓存先用后清，3.14因果卷积不等于整体因果，3.15采样路径帧数，3.16比较协议。官方1.0/1.5与包装器分开。
>
> **保留**：SVD输入65×64缺陷仍待完整读者入口修复；Cog输入对齐/裁剪/首帧/媒体fps在C设计明确。新代码无需再次跑A/C1/旧模型；C2七通过不重跑。正式仍240内容+7导航、无1616，无build/browser或16xx新代理。HANDOFF历史12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持，日志仅追加。没有活进程待poll。本批早期patch缺Begin Patch被拒、无修改，随后修正；不混为源下载/模型失败。
>
'''
    prepend('HANDOFF.md',handoff)
    assert raw('HANDOFF.md').split(marker,1)[1]==history
    log=f'''

## 2026-10-18：CogVideoX时间压缩与1616第3节候选完成

父{PARENT}，本轮progress。Cog2408.06072v3全部30页文字/页图实际阅读，逐页具教学观察与身份，未播放视频或获得引用论文信用。ea30eb取得固定PDF及main身份后脚本固定7a1af715；a79edc/b1f9de选取11文件，实际3141行、6全文；没有把取得或README当完整源码阅读。28页解释表4总分独立评分，撤销非求和疑问；表3/5/6口径分别保留。

C2规格/输入先于e6ed8a首轮。七有限项通过，C207因异常类型预猜RuntimeError而失败，实际ValueError；原始输入/脚本/规格/report均保留，734323仅复核C207，decoder0调用，边界异常不算模型成功。42bf6a全部原值与栈读回。6源{len(first['nodes'])}AST原语句、size1查询替代，无分布式后端/通信。C205执行随机小原Encoder/Decoder，C206只原控制方法+原wrapper+形状适配器，明确区分。无权重、真实数据、优化器、GPU或旧实验重跑。

候选追加3.11—3.16至47205B；07439f严格154公式/43显示/4表/12来源通过，先前32844正文bytes保持。30187a/fdcd6f新增文本全文作者复读，研究说明/README读回；不是独立代理审阅。1—3节34小节已成候选，4—8/完整B/C/D/六答案/交互仍待续，正式1616无，240+7未变，无build/browser。代码Apache2完整许可保留，模型不下载。30187a核PRIVATE，持续提交备份，整书完成前不公开。

HANDOFF历史不改、日志仅追加，收据video-generation-cog-acceptance-v1.json绑定本批与父收据。下一步B材料/C合同与CogTransformer/条件/采样的实际读源和第4节；全书原范围保持，Goal active。
'''
    with (ROOT/'research/implementation-log.md').open('ab') as f:f.write(log.encode('utf8'))
    assert raw('research/implementation-log.md').startswith(old_log)
    changed={p.decode('utf8') for p in git('diff','--name-only','-z').split(b'\0') if p};assert changed==MUTABLE,changed
    files=sorted(changed|{p.decode('utf8') for p in git('ls-files','--others','--exclude-standard','-z').split(b'\0') if p})
    prefixes=('labs/112-video-generation/','research/acquire-video-generation-cog','research/record-video-generation-cog',
              'research/check-video-generation-cog','research/accept-video-generation-cog','research/video-generation-cog',
              'research/reading/multimodal-video-generation-cog','research/manifests/multimodal-video-generation-cog')
    assert all(p in MUTABLE or p.startswith(prefixes) for p in files),files
    save(OUT,dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',
        previous_goal_turn_classification='progress',current_goal_turn_classification='progress',previous_receipt=identity(PRIOR),
        scope='Cog paper/selected source, C2 finite checks and boundary recheck,1616 section3 candidate',
        tracked_other_files_unchanged_against_parent=True,declared_mutable_paths=sorted(MUTABLE),
        previous_batch_immutable_files_verified=sum(r['path'] not in MUTABLE for r in prior['files']),handoff_history=prior['handoff_history'],
        candidate=identity(CANDIDATE),author_review=identity(REVIEW),static=identity('research/video-generation-cog-draft-static-v1.json'),
        paper_pages_read=30,paper_ledger=identity('research/reading/multimodal-video-generation-cog-paper-v1.jsonl'),
        code_selected_lines=3141,code_files_with_reading=11,code_whole_files=6,
        code_ledger=identity('research/reading/multimodal-video-generation-cog-code-v1.json'),
        C2_first=identity(first_path),C2_boundary_recheck=identity(retry_path),first_passed=7,first_failed=1,
        expected_boundary_exception_recheck_passed=True,source_ast_nodes=len(first['nodes']),finite_checks=7,
        expected_boundary_observations=1,pretrained_models_loaded=0,optimizer_updates=0,GPU_used=False,
        old_model_checks_rerun=False,new_Datawhale_credit=False,new_independent_review=False,
        complete_candidate_sections=[1,2,3],full1616_complete=False,formal1616=False,
        site_content_pages=240,site_navigation_pages=7,build_run=False,browser_run=False,
        full_B_C_D_designs_complete=False,whole_book_complete=False,public_release=False,private_repo_check_tool='30187a',
        pending=['B original clips and C selected-model input/output contracts',
                 'actual Cog transformer/conditioning/sampler source reading and sections4-8',
                 'full B/C/D designs, reader entry input fixes/frame semantics, six answers/widgets/formal1616',
                 'unified/capstone/direction17/families/primary/Datawhale/full book validation/public release'],
        files=[identity(p) for p in files],expected_files_with_receipt=len(files)+1))
    print(json.dumps(dict(receipt=OUT,files_with_receipt=len(files)+1,source_nodes=len(first['nodes']),candidate=identity(CANDIDATE),
        first_checks='7 pass / 1 exception-type mismatch retained',boundary_recheck='expected ValueError confirmed'),ensure_ascii=False))


if __name__=='__main__':main()
