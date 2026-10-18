"""Accept bounded SVD research progress; full1616 and full book remain incomplete."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PARENT = 'c7b133a49e3d2940602c0dc7878426be36cd5ecc'
PRIOR = 'research/video-generation-intake-acceptance-v1.json'
OUT = 'research/video-generation-svd-acceptance-v1.json'
REVIEW = 'research/reading/multimodal-video-generation-svd-author-review-v1.json'
CANDIDATE = 'research/reading/multimodal-video-generation-course-candidate.md'
INTAKE = 'research/reading/multimodal-video-generation-intake-v1.md'
MUTABLE = {'HANDOFF.md', 'research/implementation-log.md', 'research/curriculum-multimodal.md',
           CANDIDATE, INTAKE, 'labs/112-video-generation/README.md'}


def raw(path): return (ROOT/path).read_bytes()
def read(path): return json.loads(raw(path))
def git(*args): return subprocess.check_output(['git', *args], cwd=ROOT)
def identity(path):
    data=raw(path)
    return dict(path=path, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
def new_json(path, payload):
    with (ROOT/path).open('x', encoding='utf8', newline='\n') as stream:
        stream.write(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False)+'\n')
def prepend(path, note):
    data=raw(path); cut=data.index(b'\n')+1
    (ROOT/path).write_bytes(data[:cut]+('\n'+note+'\n').encode('utf8')+data[cut:])


def main():
    assert not (ROOT/OUT).exists() and not (ROOT/REVIEW).exists()
    assert git('rev-parse','HEAD').decode().strip()==PARENT
    assert not git('diff','--cached','--name-only')
    changed={p.decode('utf8') for p in git('diff','--name-only','-z').split(b'\0') if p}
    assert changed=={CANDIDATE,'labs/112-video-generation/README.md'}
    prior=read(PRIOR)
    for row in prior['files']:
        if row['path'] not in MUTABLE: assert identity(row['path'])==row,row['path']
    marker='下方保留历史迁移记录。'.encode('utf8')
    history=raw('HANDOFF.md').split(marker,1)[1]
    assert dict(bytes=len(history),sha256=hashlib.sha256(history).hexdigest())==prior['handoff_history']
    old_log=raw('research/implementation-log.md')
    assert old_log==git('show',PARENT+':research/implementation-log.md')
    static=read('research/video-generation-svd-draft-static-v1.json')
    assert static['passed'] and static['candidate']==identity(CANDIDATE)
    assert (static['subsections'],static['math'],static['display_math'],static['prior_body_bytes_preserved'])==(28,118,34,20641)
    primary=read('research/manifests/multimodal-video-generation-svd-primary-v1.json')
    paper_rows=[json.loads(line) for line in raw('research/reading/multimodal-video-generation-svd-paper-v1.jsonl').decode('utf8').splitlines()]
    assert len(paper_rows)==primary['page_count']==30
    for row,page in zip(paper_rows,primary['pages']):
        assert row['page']==page['page'] and row['state']=='text_and_page_image_read' and row['observation']
        for key in ('text','image'): assert row[key]==page[key]==identity(page[key]['path'])
    for row in primary['files']:
        assert all(identity(row['path'])[key]==row[key] for key in ('path','bytes','sha256'))
    source_rows=read('research/reading/multimodal-video-generation-svd-code-v1.json')
    assert source_rows['read_lines']==2997 and len(source_rows['files'])==18
    assert sum(row['full_file_read'] for row in source_rows['files'])==10
    for row in source_rows['files']: assert identity(row['identity']['path'])==row['identity']
    runtime_path='labs/112-video-generation/results/c1-svd-first-v1/report.json'
    runtime=read(runtime_path)
    assert runtime['passed'] and runtime['failure'] is None and runtime['warnings']==[]
    assert [r['id'] for r in runtime['checks']]==[f'C{i:02d}' for i in range(1,8)]
    assert all(row['passed'] for row in runtime['checks'])
    assert runtime['checks'][-1]['detail']['exception']=='UnboundLocalError'
    assert not runtime['checks'][-1]['detail']['preprocessing_passed']
    for row in runtime['inputs']+runtime['source_files']: assert identity(row['path'])==row
    assert identity(runtime['checks'][-1]['detail']['input']['path'])==runtime['checks'][-1]['detail']['input']
    assert len(runtime['nodes'])==22 and len(runtime['source_files'])==9
    for node in runtime['nodes']:
        source=raw('.references/multimodal-video-generation/svd-v1/code/'+node['file']).decode('utf8')
        import ast
        pool=ast.parse(source).body
        parts=node['name'].split('.')
        if len(parts)==2: pool=next(n for n in pool if isinstance(n,ast.ClassDef) and n.name==parts[0]).body
        item=next(n for n in pool if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name==parts[-1])
        assert (item.lineno,item.end_lineno)==(node['start'],node['end'])
        assert hashlib.sha256(ast.get_source_segment(source,item).encode()).hexdigest()==node['original_segment_sha256']
    for name in ['labs/112-video-generation/README.md','labs/112-video-generation/UPSTREAM_NOTICE.md']:
        for target in re.findall(r'\]\(([^)]+)\)',raw(name).decode('utf8')):
            if not target.startswith(('http://','https://','#')): assert (ROOT/name).parent.joinpath(target.split('#')[0]).exists()
    new_json(REVIEW,dict(candidate=identity(CANDIDATE),scope='author review of newly written3.1-3.10, not full1616/independent review',
                        text_read_tools=['81e8bb','a95186'], prior_body_bytes_unchanged=20641,
                        pre_static_clarifications=['3.3 distinguishes true-frame encoding from noise generation',
                                                   '3.10 equality of repeated-frame output alone does not prove structural independence'],
                        static=identity('research/video-generation-svd-draft-static-v1.json'),
                        C1_spec_and_all_results_read_tool='5cb27b', research_note_and_README_read_tool='a95186',
                        section3_complete=False, formal1616=False))
    progress='''> 2026-10-18续作：SVD2311.15127v1全部30页图文已读；固定官方e8cd6576的18文件选读2997行，其中10文件全文，其余严格列范围。Lab112 C1六项有限源码/接口检查及一项输入缺陷复现首轮达到预期；无预训练模型或GPU。候选已有1—2节及3.1—3.10，118公式/34显示通过，前两节20641正文bytes保持。第3节仍不完整，下一步CogVideoX2408.06072v3全文与时间压缩/因果VAE采用源码，随后B材料/C边界与余正文。详见reading/multimodal-video-generation-svd-v1.md及video-generation-svd-acceptance-v1.json；旧起步段为历史记录，当前SVD已不再仅摘要。Goal active，首版未完成，私有制作。
>
'''
    prepend(INTAKE,progress.replace('reading/multimodal-video-generation-svd-v1.md','multimodal-video-generation-svd-v1.md'))
    prepend('research/curriculum-multimodal.md',progress)
    old_title='最新续作定位（2026-10-18，1616前两节与Lab112 A）'.encode('utf8')
    data=raw('HANDOFF.md');assert data.count(old_title)==1
    (ROOT/'HANDOFF.md').write_bytes(data.replace(old_title,'此前续作定位（2026-10-18，1616前两节与Lab112 A）'.encode('utf8'),1))
    handoff=f'''> **最新续作定位（2026-10-18，SVD全文/采用源码/1616第3节前半）**：Goal active。父{PARENT}，e5525e核开始洁净；上一轮与本轮均progress。接收research/video-generation-svd-acceptance-v1.json。558478核PRIVATE，首版未完成未公开。
>
> **下一步直接CogVideoX v3与时间压缩VAE**：读reading/multimodal-video-generation-svd-v1.md及intake最新前缀。固定2408.06072v3实际阅读全文和采用官方VAE/缓存/首帧边界/Transformer源码，写第3节后半，再冻结B原创短片材料与C采用边界；然后4—8节、完整B/C/D、六答案/交互/正式页。CogVideoX/Wan当前仍仅入口摘要；不能混搜索v1、Wan2.1报告/2.2实现。SVD当前30页已读，不再从摘要阶段重启。
>
> **本批证据**：SVD2311.15127v1固定PDF15373867B/SHA654ef597e183c0544cd753494cb442125bc42b17dd2477481b6799114482a92e；4af4c7/a9db89/2e7465/66069c/ba54ed/4f72ea/585a51读全30页文字与页图，未看补充视频。代码e8cd657656fa5d61688191730d0e03242bf4ed44共18文选读2997行、10文全文，剩余明确未读。6f2756先定位main后固定获取脚本引用；fb2fed LICENSE路径断言在下载前失败，9af69e定位LICENSE-CODE及模型许可，ce7703/6c6b93取得原字节，只.references保存。代码MIT不等于权重许可。
>
> **C1首次**64ab8a七组预期成立，5cb27b全部值/栈和规格读回：6有限源码/接口，1输入缺陷复现。原小随机Encoder147048参数/Decoder220387，空间8倍、mode4通道；真实AE3DConv分块不同，原GroupNorm32 eval统计跨时间，原CFG沿帧、VScaling负c_out。原decode方法配记录适配器/VideoDecoder标记类型，不是完整时间VAE。C07原sample第171行65×64首图UnboundLocalError，load_model为无模型记录器，必须在今后读者推理入口修复并验证。原件与栈保留，不能把此项叫功能成功。9源22AST，不重跑A7/旧Lab，无权重/训练/GPU。
>
> **正文**候选35789B/SHA9f576622c6e10f89c9a17a9f9564ddb4c61a2e4d89826fc19092ce10dd6409cb，1—2节及3.1—3.10共28小节，81e8bb严格118公式/34显示/3表通过；81e8bb/a95186新段全文作者复读。前两节20641正文bytes原样。正式1616仍不存在，240内容+7导航不变，无build/browser/新代理。第3节未完整，不能称整章完成。
>
> **采用边界**：SVD主latent0.18215，条件包装默认scale1且mode；时间解码conv-only仍跨帧，分块不仅有卷积边界还有GroupNorm统计。论文式8 argmin缺距离、插帧h52与576/8关系未解释，保留疑点；读者内容采用已核路径。数据消融离散日程与大模型EDM分开。Guide仍23/83、Multisample摘要、新Datawhale0。B/C/D完整设计/真实结果仍未完成，全书17方向/家族/原文/统一多模态/最终公开范围不缩减。HANDOFF历史12558B保持，实施日志仅追加。本批无活进程会话待poll。
>
'''
    prepend('HANDOFF.md',handoff)
    assert raw('HANDOFF.md').split(marker,1)[1]==history
    entry=f'''

## 2026-10-18：SVD全文、有限源码检查与1616潜表示段

父{PARENT}，e5525e洁净，上一轮/本轮均progress。6f2756固定SVD2311.15127v1的30页，4af4c7、a9db89、2e7465、66069c、ba54ed、4f72ea、585a51全部文字与页图读完；补充视频/引用论文不加信用。官方e8cd6576所选18文2997行、10文全文，范围ledger明确；取得不等于阅读。fb2fed LICENSE路径断言前置失败无下载，9af69e定位正确许可，ce7703/6c6b93成功，原快照不提交。

C1规格输入先固定，64ab8a首次6有限检查+1预期输入缺陷达到预期，5cb27b全部读回。小随机二维Encoder/Decoder、AE3DConv、原decode方法与显式适配器、GroupNorm32、逐帧CFG、VScaling及原sample局部输入路径实际执行；9文件22AST定义。未运行完整时间VAE/预训练模型/优化器/反向/GPU。C07原第171行65×64输入UnboundLocalError保留，不误报输入功能通过，今后读者入口应修复。旧A及Lab不重跑。

候选新增3.1—3.10，当前28小节35789B，81e8bb严格118公式/34显示/3表通过，前两节20641正文bytes保持。静态前澄清3.3编码不是生成前提、3.10一次重复帧相等不证明结构独立，81e8bb/a95186全文作者复读新增段；不是全章或独立代理。正式页仍无，240+7，无build/browser。SVD空间编码与时间解码区分、主/条件缩放、分块统计和因果边界已进入正文；CogVideoX v3时间压缩VAE尚待阅读全文/源码，下一步直接接读，不重做SVD/A/C1。

558478核PRIVATE，持续备份；全首版及17方向/家族/原文/Datawhale等原范围保持，Goal active。HANDOFF历史12558B不改，日志仅追加；本批收据video-generation-svd-acceptance-v1.json绑定当前源/报告/草稿并用Git基线核其他已跟踪文件未变，无需再复制全历史文件列表。
'''
    with (ROOT/'research/implementation-log.md').open('ab') as stream:stream.write(entry.encode('utf8'))
    assert raw('research/implementation-log.md').startswith(old_log)
    changed={p.decode('utf8') for p in git('diff','--name-only','-z').split(b'\0') if p}
    assert changed==MUTABLE
    files=sorted(changed|{p.decode('utf8') for p in git('ls-files','--others','--exclude-standard','-z').split(b'\0') if p})
    prefixes=('labs/112-video-generation/','research/acquire-video-generation-svd','research/record-video-generation-svd',
              'research/check-video-generation-svd','research/accept-video-generation-svd','research/video-generation-svd',
              'research/reading/multimodal-video-generation-svd','research/manifests/multimodal-video-generation-svd')
    assert all(p in MUTABLE or p.startswith(prefixes) for p in files),files
    new_json(OUT,dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',
        previous_goal_turn_classification='progress',current_goal_turn_classification='progress',
        previous_receipt=identity(PRIOR),scope='SVD paper/selected-source reading, C1 finite checks, partial1616 section3',
        tracked_other_files_unchanged_against_parent=True,declared_mutable_paths=sorted(MUTABLE),
        previous_batch_immutable_files_verified=sum(row['path'] not in MUTABLE for row in prior['files']),
        handoff_history=prior['handoff_history'],candidate=identity(CANDIDATE),author_review=identity(REVIEW),
        static=identity('research/video-generation-svd-draft-static-v1.json'),
        paper_ledger=identity('research/reading/multimodal-video-generation-svd-paper-v1.jsonl'),
        code_ledger=identity('research/reading/multimodal-video-generation-svd-code-v1.json'),
        paper_pages_read=30,code_lines_read=2997,code_files_with_reading=18,code_whole_files=10,
        C1_runtime=identity(runtime_path),finite_checks=6,expected_defect_observations=1,
        first_stage_replaced_in_wrapper_probe=True,pretrained_models_loaded=0,optimizer_updates=0,GPU_used=False,
        old_numeric_or_model_checks_rerun=False,new_Datawhale_credit=False,new_independent_review=False,
        complete_sections=[1,2],partial_section=dict(section=3,subsections=10),full1616_complete=False,
        formal1616=False,site_content_pages=240,site_navigation_pages=7,build_run=False,browser_run=False,
        full_B_C_D_designs_complete=False,whole_book_complete=False,public_release=False,private_repo_check_tool='558478',
        pending=['CogVideoX v3 paper and selected temporal-compression VAE implementation',
                 'remaining section3; B materials/C model contracts; remaining1616 teaching and full B/C/D',
                 'repair and verify reader inference preprocessing before complete SVD entry',
                 'exercises/widgets/formal1616; unified/capstone/direction17/families/primary/Datawhale/final public release'],
        files=[identity(p) for p in files],expected_files_with_receipt=len(files)+1))
    print(json.dumps(dict(receipt=OUT,files_with_receipt=len(files)+1,paper_pages=30,code_lines=2997,
                          finite_checks=6,expected_defect_observations=1,candidate=identity(CANDIDATE)),ensure_ascii=False))


if __name__=='__main__':main()
