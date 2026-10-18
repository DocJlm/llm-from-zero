"""Bind1616 intake progress and preserve prior evidence without copying its full file list."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PARENT = 'b3e431da24f3c222a139230310d7ffe975c88c42'
PRIOR = 'research/flow-formal-acceptance-v1.json'
RECEIPT = 'research/video-generation-intake-acceptance-v1.json'
CANDIDATE = 'research/reading/multimodal-video-generation-course-candidate.md'
REVIEW = 'research/reading/multimodal-video-generation-author-review-v1.json'
MUTABLE = {'HANDOFF.md', 'research/curriculum-multimodal.md', 'research/implementation-log.md'}


def raw(path):
    return (ROOT/path).read_bytes()


def read(path):
    return json.loads(raw(path))


def identity(path):
    data = raw(path)
    return dict(path=path, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def write_new(path, value):
    with (ROOT/path).open('x', encoding='utf8', newline='\n') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


def prepend(path, note):
    data = raw(path)
    split = data.index(b'\n')+1
    (ROOT/path).write_bytes(data[:split]+('\n'+note+'\n').encode('utf8')+data[split:])


def main():
    assert not (ROOT/RECEIPT).exists() and not (ROOT/REVIEW).exists()
    assert git('rev-parse', 'HEAD').decode().strip() == PARENT
    assert not git('diff', '--cached', '--name-only')
    assert not git('diff', '--name-only')
    prior = read(PRIOR)
    preserved = {r['path']: r for r in prior['prior_bound_files_preserved']+prior['files']+[identity(PRIOR)]
                 if r['path'] not in MUTABLE}
    for path, row in preserved.items():
        assert identity(path) == row, path
    marker = '下方保留历史迁移记录。'.encode('utf8')
    history = raw('HANDOFF.md').split(marker, 1)[1]
    assert dict(bytes=len(history), sha256=hashlib.sha256(history).hexdigest()) == prior['handoff_history']
    old_log = raw('research/implementation-log.md')
    static = read('research/video-generation-candidate-static-v2.json')
    assert static['passed'] and static['candidate'] == identity(CANDIDATE)
    assert (static['sections'], static['subsections'], static['math'], static['display_math']) == (2, 18, 78, 20)
    assert (static['site_content_pages'], static['site_navigation_pages']) == (240, 7)
    report_path = 'labs/112-video-generation/results/a-first-v1/report.json'
    report = read(report_path)
    assert report['passed'] and len(report['checks']) == 7 and report['failure'] is None
    assert [r['id'] for r in report['checks']] == [f'A{i:02d}' for i in range(1, 8)]
    for row in report['checks']:
        assert row['passed'] and row['actual'] == row['expected']
    for row in report['sources']:
        actual = identity('labs/112-video-generation/'+row['path'])
        assert {**actual, 'path': row['path']} == row
    assert not report['GPU_used'] and report['learned_model_runs'] == report['optimizer_updates'] == 0
    manifest_path = 'research/manifests/multimodal-video-generation-vdm-v1.json'
    manifest = read(manifest_path)
    ledger_path = 'research/reading/multimodal-video-generation-vdm-v1.jsonl'
    ledger = [json.loads(line) for line in raw(ledger_path).decode('utf8').splitlines()]
    assert manifest['page_count'] == len(ledger) == 15
    for number, (entry, assets) in enumerate(zip(ledger, manifest['pages']), 1):
        assert entry['page'] == number and entry['status'] == 'text_and_page_image_read'
        assert entry['observation'] and entry['tool_evidence']
        for kind in ('text', 'image'):
            assert entry[kind] == assets[kind] == identity(assets[kind]['path'])
    for source in manifest['files']:
        assert all(identity(source['path'])[k] == source[k] for k in ('path', 'bytes', 'sha256'))
    assert git('check-ignore', manifest['files'][0]['path']).strip()
    for name in ('labs/112-video-generation/README.md', 'research/reading/multimodal-video-generation-intake-v1.md'):
        for target in re.findall(r'\]\(([^)]+)\)', raw(name).decode('utf8')):
            if not target.startswith(('https://', 'http://', '#')):
                assert (ROOT/name).parent.joinpath(target.split('#')[0]).exists(), (name, target)
    write_new(REVIEW, dict(scope='author review of current sections1-2 and A specification, not independent or full1616 review',
                          final_candidate=identity(CANDIDATE), initial_static=identity('research/video-generation-candidate-static-v1.json'),
                          final_static=identity('research/video-generation-candidate-static-v2.json'),
                          full_candidate_read_tools=['a71976', '9b8888'], corrections_read_tools=['0e3763', '76e8ec'],
                          A_spec_full_read_tool='76e8ec', A_all_results_read_tool='b190fd',
                          corrections=[dict(section='2.1', action='name B and F axes explicitly and reorder before merging'),
                                       dict(section='2.4', action='limit permutation-equivariance argument to full attention without frame-order mask')],
                          unchanged_A_report=identity(report_path), remaining_sections=[3, 4, 5, 6, 7, 8]))
    handoff = f'''> **最新续作定位（2026-10-18，1616前两节与Lab112 A）**：Goal active。父{PARENT}；上一轮与本轮均progress。1615正式验收86文件已逐字节提交，ee3916推送、05b455核HEAD/origin/远端一致且PRIVATE；本批76e8ec再核PRIVATE。接收research/video-generation-intake-acceptance-v1.json，首版未完成未公开。
>
> **下一步直接视频潜表示原文与采用实现**：读research/reading/multimodal-video-generation-intake-v1.md及其discovery清单。SVD2311.15127v1、CogVideoX2408.06072v3、Wan2503.20314v2目前仅入口/摘要，正文和代码0；Wan2.2仅定位。按教学依赖接读SVD全文与CogVideoX v3/选用VAE、Transformer和采样源码，固定版本后写第3节及B原创材料、C采用边界；然后余正文、B/C/D完整CPU至多GPU设计、六答案/交互/正式页。不要混CogVideoX搜索v1与v3，或将Wan2.1报告当Wan2.2。
>
> **已完成1616范围**：候选reading/multimodal-video-generation-course-candidate.md22071B/SHA4bda5452367376597f31d994560ab1858ba878a3713830cee75ac1314a1cdfe9，2节18小节，0e3763严格78公式/20显示/2表通过；a71976、9b8888全文作者复读，修正2.1轴合并/2.4掩码条件，0e3763、76e8ec看最终句。仅候选，正式docs不存在，240内容+7导航未变，无新build/browser/16xx代理。
>
> **来源与实验**：VDM2204.03458v2的15页文字/页图全部读，含附录，24fba8/d94ea3/95edf6/6248a7；cbbd88取得固定PDF8008990B/SHA564428dc63dfe59725377fbcf0b108e1fcc3378b82f32c5b042ce861679da96f。逐页ledger在reading，快照仅.references。式6后解释与前文alpha不一致留记录，未看演示视频/代码/模型，不增加引用论文或Datawhale信用。Lab112 A规格/输入/预期先写，5ca432首次七组通过，b190fd全部读回，76e8ec规格全文读；精确有理数/有限枚举/解析高斯，非训练或autograd。B/C/D完整设计未冻结，禁止写已完成或运行。
>
> **保持与范围**：1615及旧实验/失败均不重跑；Flow Guide仍23/83页、Multisample摘要。未下载新模型/数据集、无GPU/费用。HANDOFF历史12558B保持，implementation-log仅追加；接收收据以父收据身份和核对总数承接旧证据，不再重复复制千余行身份表。所有17方向、家族/原文/Datawhale/统一多模态和最终公开验收均保留。无活会话：97882/f5f5d2提交核对结束，93528/9e0c68检索无命中exit1；其余本批命令同步完成。
>
'''
    old_handoff = raw('HANDOFF.md')
    old_title = '最新续作定位（2026-10-18，1615正式页完成）'.encode('utf8')
    assert old_handoff.count(old_title) == 1
    (ROOT/'HANDOFF.md').write_bytes(old_handoff.replace(old_title, '此前续作定位（2026-10-18，1615正式页完成）'.encode('utf8'), 1))
    prepend('HANDOFF.md', handoff)
    assert raw('HANDOFF.md').split(marker, 1)[1] == history
    prepend('research/curriculum-multimodal.md', '> 2026-10-18：1616视频生成已有前两节18小节候选，严格78公式/20显示通过；VDM v2全部15页图文已读，Lab112 A首次七组精确算术检查通过。正式页未接入，B/C/D完整设计待续；下一步SVD/CogVideoX固定全文及视频VAE采用实现。见reading/multimodal-video-generation-intake-v1.md与video-generation-intake-acceptance-v1.json。1615正式版保持，240内容+7导航，Goal active、私有制作。\n>\n')
    entry = f'''

## 2026-10-18：1615私有同步及1616视频生成前两节

f5f5d2确认1615正式批86文件6685214B逐字节提交到{PARENT}，ee3916成功push，05b455确认HEAD/origin/main/实际远端一致和PRIVATE。继续进展，未将Goal标记完成。

本批1616定位视频联合关系、双时间轴、时空结构、视频潜表示、条件训练/续接、公开实现、评测和完整实验八节。cbbd88固定获取VDM2204.03458v2的15页，24fba8/d94ea3/95edf6/6248a7全文文字与全部页图实际阅读；页图纠正抽取公式/表错位，原式6后alpha不一致如实记录。没有补充视频/代码/模型、引用论文或新Datawhale信用。SVD/CogVideoXv3/Wanv2仅入口摘要，Wan2.2仅定位，未以下载/索引代通读。

Lab112 A规格、输入及独立预期先写，5ca432首次七组通过，b190fd读回全部结果；联合轨迹与逐帧独立的运动概率1与1/8，噪声协方差/双时间/11项mask/注意力槽数，二维高斯精确135/481与近似2160/13321明确区分，参数化和CFG从定义核对。都是标准库精确计算，没有autograd、反向采样、训练或真实视频，旧Lab不重跑。

候选第1—2节18小节落盘；a71976初静态76公式/20显示通过，a71976与9b8888全文作者复读，修正2.1轴合并和2.4排列等变掩码条件；0e3763最终严格78公式/20显示通过，76e8ec补读2.1与完整A规格。无正式页、构建、浏览器或新代理。B/C/D完整设计尚待，当前站点240+7不变。首版与后续17方向/家族/原文/Datawhale范围不缩减，76e8ec核PRIVATE，继续私有备份。

本批收据video-generation-intake-acceptance-v1.json以父收据身份、保留核对总数和摘要承接已绑定旧文件，避免重复千余项清单；所有被列旧文件仍逐一核身份。HANDOFF历史后缀12558B保持，实施日志只追加。下一步固定SVD/CogVideoX原文与采用源码，写视频潜表示并冻结B材料/C边界。
'''
    with (ROOT/'research/implementation-log.md').open('ab') as stream:
        stream.write(entry.encode('utf8'))
    assert raw('research/implementation-log.md').startswith(old_log)
    files = sorted({p.decode('utf8') for p in git('diff', '--name-only', '-z').split(b'\0')
                    +git('ls-files', '--others', '--exclude-standard', '-z').split(b'\0') if p})
    allowed = ('labs/112-video-generation/', 'research/acquire-video-generation-', 'research/check-video-generation-',
               'research/record-video-generation-', 'research/accept-video-generation-', 'research/manifests/multimodal-video-generation-',
               'research/reading/multimodal-video-generation-', 'research/video-generation-')
    assert all(p in MUTABLE or p.startswith(allowed) for p in files), files
    assert not git('diff', '--name-only', '--', 'docs', 'labs/111-flow-matching')
    ordered = [preserved[p] for p in sorted(preserved)]
    write_new(RECEIPT, dict(created_at=datetime.now(timezone.utc).isoformat(), parent=PARENT, goal_status='active',
        previous_goal_turn_classification='progress', current_goal_turn_classification='progress',
        scope='1616 source reading, first2 draft sections, A7 finite checks; not complete unit or book',
        previous_receipt=identity(PRIOR), prior_bound_files_preserved_count=len(preserved),
        prior_preserved_rows_sha256=hashlib.sha256(json.dumps(ordered, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf8')).hexdigest(),
        prior_preservation_resolution='resolve previous_receipt.files plus previous_receipt.prior_bound_files_preserved and previous_receipt itself, exclude declared_mutable_paths',
        declared_mutable_paths=sorted(MUTABLE), handoff_history=prior['handoff_history'],
        candidate=identity(CANDIDATE), author_review=identity(REVIEW), static=identity('research/video-generation-candidate-static-v2.json'),
        lab_A=identity(report_path), lab_A_passed=7, new_paper_pages_read=15, paper_manifest=identity(manifest_path),
        reading_ledger=identity(ledger_path), discovery=identity('research/manifests/multimodal-video-generation-discovery-v1.json'),
        source_reading_excludes=['moving supplementary videos', 'linked papers', 'VDM source code or models', 'other candidate paper bodies'],
        new_Datawhale_credit=False, learned_model_runs=0, optimizer_updates=0, GPU_used=False, weights_or_datasets_downloaded=False,
        old_model_or_numeric_checks_rerun=False, formal1616=False, site_content_pages=240, site_navigation_pages=7,
        full_B_C_D_designs_complete=False, full1616_complete=False, whole_book_complete=False, public_release=False,
        private_repo_check_tool='76e8ec', build_run=False, browser_run=False, new_independent_review=False,
        pending=['SVD v1 full paper and CogVideoX v3 full paper/selected implementation', 'video VAE section3 and B materials/C adopted interfaces',
                 'remaining1616 sections, complete B/C/D designs, exercises, widgets and formal acceptance',
                 'unified multimodal/capstone, direction17, families, primary readings, Datawhale, final public release'],
        files=[identity(p) for p in files], expected_files_with_receipt=len(files)+1))
    print(json.dumps(dict(receipt=RECEIPT, files_with_receipt=len(files)+1, prior_preserved=len(preserved),
                          paper_pages_read=15, A_passed=7, candidate=identity(CANDIDATE)), ensure_ascii=False))


if __name__ == '__main__':
    main()
