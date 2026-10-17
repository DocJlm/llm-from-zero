"""Bind actual GenEval reading and finite evidence; keep the chapter incomplete."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PARENT = '55caef06a84dde7075e3e97796c1342aa55dc942'
BASE = '.references/multimodal-latent-image/evaluation-v1/'
NOTE = 'research/reading/multimodal-latent-image-evaluation-v1.md'
LEDGER = 'research/reading/multimodal-latent-image-evaluation-v1-ledger.json'
OUT = 'research/latent-image-section7-acceptance-v1.json'


def read(p):
    return json.loads((ROOT / p).read_bytes())


def ident(p):
    b = (ROOT / p).read_bytes()
    return dict(path=p, bytes=len(b), sha256=hashlib.sha256(b).hexdigest())


def verify(r):
    assert ident(r['path']) == {k: r[k] for k in ('path', 'bytes', 'sha256')}, r['path']


def dump(p, data):
    assert not (ROOT / p).exists(), p
    (ROOT / p).write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


assert not (ROOT / OUT).exists() and not (ROOT / LEDGER).exists()
assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip() == PARENT
assert not subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=ROOT)
assert not subprocess.check_output(['git', 'diff', '--name-only', '--', 'docs', 'labs'], cwd=ROOT)
assert not list((ROOT / 'labs').glob('109-*'))
manifest = 'research/manifests/multimodal-latent-image-evaluation-v1.json'
m = read(manifest)
assert m['complete'] and not m['failures'] and len(m['files']) == 11 and len(m['derived']) == 43
assert m['page_counts'] == {'geneval': 21} and m['prompt_metadata_downloaded']
assert not m['model_weights_or_image_datasets_downloaded']
for r in m['files'] + m['derived']:
    verify(r)
index = {r['path']: r for r in m['files'] + m['derived']}
note = (ROOT / NOTE).read_text(encoding='utf-8')
page_rows = re.findall(r'^\| (\d+) \| (.+) \|$', note, re.M)
assert [int(n) for n, _ in page_rows] == list(range(1, 22))
page_tools = ['9cb8e0', 'fb79dd', 'a67579', '72cc2c', '8e331e', '5a094b', '69b264']
pages = [dict(page=int(n), text=index[BASE + f'geneval/page-{int(n):02d}.txt'],
              image=index[BASE + f'geneval/page-{int(n):02d}.png'], observation=obs,
              actual_text_and_render_read=True, tool=page_tools[(int(n)-1)//3]) for n, obs in page_rows]
code_rows = re.findall(r'^\| ([^ |]+) \| 1—(\d+) \| (.+) \|$', note, re.M)
assert len(code_rows) == 7 and sum(int(n) for _, n, _ in code_rows) == 888
records = []
for rel, n, obs in code_rows:
    p = BASE + 'repo/' + rel
    assert len((ROOT / p).read_text(encoding='utf-8').splitlines()) == int(n)
    records.append(dict(source=index[p], ranges=[[1, int(n)]], status='full_text_actually_read', observation=obs))
metadata = BASE + 'repo/prompts/evaluation_metadata.jsonl'
prompts = [json.loads(s) for s in (ROOT / metadata).read_text(encoding='utf-8').splitlines()]
assert len(prompts) == 553
tag_counts = {tag: sum(r['tag'] == tag for r in prompts) for tag in sorted({r['tag'] for r in prompts})}
assert tag_counts == dict(single_object=80, two_object=99, counting=80, colors=94, position=100, color_attr=100)
finite_path = 'research/latent-image-evaluation-check-v1.json'
finite = read(finite_path)
verify(finite['source']); verify(finite['original_definitions']['source'])
assert len(finite['checks']) == 5 and all(c['passed'] for c in finite['checks'])
assert ident(finite_path)['sha256'] == '2491764941037f5b0838f592a551a1ef1b1bb9d016c910fd18cc184208446f90'
static_path = 'research/latent-image-section7-static-v2.json'
static = read(static_path); verify(static['candidate'])
assert (static['math'], static['display_math'], static['completed_sections'], static['subsections'], static['sources']) == (593, 130, 7, 123, 38)
assert static['sections1_6_body_preserved'] and not static['warnings']
candidate = static['candidate']['path']
mutable = {'HANDOFF.md', 'research/curriculum-multimodal.md', 'research/implementation-log.md',
           'research/reading/multimodal-latent-image-intake-v1.md', candidate}
prior_path = 'research/latent-image-section6-acceptance-v1.json'
prior = read(prior_path)
preserved = {r['path']: r for r in prior['files'] + prior['prior_bound_files_preserved'] + [ident(prior_path)] if r['path'] not in mutable}
assert len(preserved) == 514
for r in preserved.values():
    verify(r)
for letter, count in [('b', 60), ('c', 28), ('d', 102)]:
    jobs = read(f'labs/108-image-diffusion/{letter}-plan-v1.json')['jobs']
    assert len(jobs) == count and all(j['status'] == 'not_started' and j['actual_results'] is None for j in jobs)
assert read('labs/108-image-diffusion/d-bindings-v1.json')['runtime_satisfied'] is False
marker = '下方保留历史迁移记录。'.encode('utf-8')
suffix = (ROOT / 'HANDOFF.md').read_bytes().split(marker, 1)[1]
assert len(suffix) == 12558 and hashlib.sha256(suffix).hexdigest() == '1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'

dump(LEDGER, dict(created_at=datetime.now(timezone.utc).isoformat(), reader='root', observations=ident(NOTE),
    acquisition=ident(manifest), repository=m['repositories'][0], paper=dict(source=index[BASE+'geneval.pdf'], pages=pages,
    full_21_pages_text_and_images_actually_read=True, cited_papers_not_counted_as_read=True),
    new_files_read=records, code_read_tools=['bdb20e', '8799bc'],
    prompt_metadata=dict(source=index[metadata], machine_parsed_records=553, tag_counts=tag_counts,
        actual_human_read_lines=[1,81,180,260,354,454], human_unread_lines=547, tool='18bfa2',
        observations=['bench presence', 'bench and sports ball', 'two clocks with exclude three', 'blue fire hydrant',
                      'dog right of teddy bear reference group0', 'purple wine glass and black apple']),
    acquired_not_full_read=[index[BASE+'geneval.html'], index[BASE+'repo/tree.json']],
    external_readme_media_read=False, counts=dict(new_full_pdf_pages=21, new_full_text_files=7, new_full_text_lines=888,
        new_full_python_files=4, new_full_python_lines=689, new_datawhale_credit=0),
    previous_records_retained_in=ident('research/reading/multimodal-latent-image-execution-v1-ledger.json'),
    previous_fid_reading_scope='TTUR pp5-7 only; CleanFID v3 all15 pages; no new reading credit',
    finite_checks=ident(finite_path), first_check_tool='8876c2', original_generator_detector_clip_run=False,
    original_summary_script_run=False, image_fid_measured=False, whole_repository_read=False))

f = ROOT / 'research/reading/multimodal-latent-image-intake-v1.md'
s = f.read_bytes().decode('utf-8')
current = '最新状态（2026-10-18，父55caef06）：GenEval正式21页文字/页图、7文件888行全文已读，553提示机器解析而仅6条人工阅读。5项有限检查通过；第7节18小节完成，前七节123小节、593公式/130显示式/38来源严格静态，前六节正文保持。接收`../latent-image-section7-acceptance-v1.json`。Lab109具体输入/完整A/B/C/D设计、第8节、六答案、交互与正式1613仍待；所有模型未运行，Goal active。'
s, n = re.subn(r'^最新状态[^\n]+', current, s, count=1, flags=re.M); assert n == 1
s = s.replace('`multimodal-latent-image-execution-v1.md`及各自ledger为准。', '`multimodal-latent-image-execution-v1.md`、`multimodal-latent-image-evaluation-v1.md`及各自ledger为准。', 1)
s = s.replace('当前第1—6节已形成候选', '当前第1—7节已形成候选', 1)
s = s.replace('1. 第7节评价继续沿用已核重建/生成、条件遵循和覆盖来源；只补实际需要的证据，不把未采用深度/边缘或DDP启动段自动扩成全面审计。main/setup、ImagePaths与采用更新时钟已读，按execution ledger去重；空条件训练来源仍保留未知。', '1. 第7节评价已完成，按evaluation ledger采用GenEval历史方法及原代码几何/汇总边界；不重复评价研究。立即冻结Lab109原创输入、独立评分与完整A/B/C/D设计；空条件训练来源、特定模型权重和依赖运行门槛仍如实处理。', 1)
s = s.replace('2. 前6节候选已完成。', '2. 前7节候选已完成。', 1)
f.write_bytes(s.encode('utf-8'))
summary = '''## 2026-10-18：条件评价与1613第七节

父55caef06a84dde7075e3e97796c1342aa55dc942；上一阶段第六节progress。GenEval正式21页全部文字/图版与作者7文件888行实际阅读，4个Python共689行。作者提交af4902f24d3ca90ebbb446dd9891a59e0f82725f；553提示全部机器解析、仅第1/81/180/260/354/454行人工读，其余547不记人工通读。README外链图未取。实际逐页/逐文件观察及工具身份在evaluation-v1笔记与ledger，获取清单不是阅读证明。

8876c2首次5项有限CPU检查冻结：条件交换保边缘统计、原evaluate计数、原relative_position额外归一化门槛、微/宏/any-success和缺失分母、条件均值与分布采样的MSE。没有检测器/CLIP/生成模型/真实FID/原summary脚本运行。论文above不等号和22点计数基线差异已记录，不能把评分器agreement当生成质量。

第七节18小节完成，fa1480/93fc62全文作者自审。5f7a42原静态保留；修正“评分器判对”含混后c574bf最终v2通过593公式/130显示式/10表/38来源且前六节保持，候选前七节123小节151804B/SHA4aef497e88df67e3807592083ddd3daec27e34e62613f0698f6a0d30d5b4133f。接收latent-image-section7-acceptance-v1.json，514旧绑定保持。

c28ecc核PRIVATE；未改docs/labs，无新build/browser/代理/Datawhale全文信用；无模型权重/图像集下载、无云费。Lab108 B60/C28/D102未启动、C runtime_satisfied=false。下一步Lab109原创具体输入及完整A/B/C/D，再第8节/六答案/交互/正式1613。正式237内容+7导航及全书剩余范围保持，Goal active，持续私有备份。
'''
f = ROOT / 'research/implementation-log.md'; f.write_bytes(f.read_bytes() + ('\n\n' + summary).encode('utf-8'))
f = ROOT / 'research/curriculum-multimodal.md'; b = f.read_bytes()
anchor = '> 2026-10-18 1613第六节：'.encode('utf-8'); assert b.count(anchor) == 1
prefix = '> 2026-10-18 1613第七节：GenEval正式21页及7文件888行实际读取，5项有限CPU核对；前七节123小节、593公式/130显示式/38来源严格静态。见latent-image-section7-acceptance-v1.json。立即转Lab109具体原创输入和完整A/B/C/D设计，再第8节/六答案/交互/正式验收。\n>\n'.encode('utf-8')
f.write_bytes(b.replace(anchor, prefix+anchor, 1))
top = '''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，1613第七节）**：Goal active。父55caef06a84dde7075e3e97796c1342aa55dc942；上轮第六节progress。接收research/latent-image-section7-acceptance-v1.json。前七节123小节，正式237内容+7导航，整书未完成/未公开。
>
> **下一步**直接冻结Lab109原创具体输入与独立评价、完整A/B/C/D设计，再第8节、六答案、交互和正式1613。读course-candidate、intake-v1与evaluation-v1笔记/ledger，不重复开评价大范围研究。Lab109目录尚无；模型/权重/运行依赖和空条件训练来源须如实设置门槛。
>
> 本批GenEval NeurIPS2023正式21页全部文字及页图实际阅读；7文件888行全文，其中Python4文件689行。作者快照af4902f24d3ca90ebbb446dd9891a59e0f82725f。553提示metadata全部机器解析、只有1/81/180/260/354/454行人工读；README外链图未取，引用工作不扩信用。论文above不等号、计数22点的基线版本、代码位置归一化与宏微/缺失分母均记具体观察。
>
> 8876c2首次5项CPU检查已冻结：交换条件边缘统计不变、原evaluate计数、原relative_position几何、微宏/any-success与缺失样本、条件采样期望MSE。仅手工数组和AST纯函数，没有检测器/CLIP/生成模型、图像FID或原summary脚本执行；不重跑旧检查。
>
> 第七节18小节经fa1480/93fc62全文作者自审，非独立审阅。首次静态5f7a42保留；修正评分器预测阳性率表述后，c574bf v2通过593公式/130显示式/10表/38来源零warning，前六节正文保持。候选151804B/SHA4aef497e88df67e3807592083ddd3daec27e34e62613f0698f6a0d30d5b4133f。第8节、六答案、Lab109、交互与正式接入仍待。
>
> 历次证据按各ledger保留：LDM47、VAE/CFG各14、VQ47、LPIPS14、ADM45页实际图文阅读；TTUR只5—7页、CleanFID15页旧范围不扩。原implementation34/34文字已读，execution-v1新增13全文3679行/2部分589行；未采用依赖段不扩大审计。Lightning1.4.2固定b845c449a89f72c78570462aa1a0d05d2f91a6b4；原main/预处理/EMA/恢复缺口保留，历史框架未安装。
>
> 正式1612仍168249B/SHA74ae489a67ee6437e33107b82f35de8794a3ff2fa35fcd7eb9c8a8057fb63e70，旧构建307.57秒/整页验收及原失败保留。本批未改docs/labs，无新build/browser；Lab108 B60/C28/D102未启动、C runtime_satisfied=false。旧随机CPU前向不当训练/权重验证，Lab106/107 Gloo失败与Lab107 D114未执行保持。
>
> 1503—1514独立审阅已完成、11发现关闭，旧授权不扩到16xx。本批无代理、无新增Datawhale阅读信用、无云费/模型权重/图集。c28ecc核PRIVATE，持续commit/push；完整首版后才公开/Pages。第17编、家族/带读、真实Datawhale阅读和全部后续范围保留。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。

'''
(ROOT / 'HANDOFF.md').write_bytes(top.encode('utf-8') + marker + suffix)
files = sorted(mutable | {manifest, NOTE, LEDGER, finite_path, static_path,
    'research/latent-image-section7-static-v1.json', 'research/acquire-latent-image-evaluation-v1.py',
    'research/check-latent-image-evaluation-v1.py', 'research/check-latent-image-section7-v1.mjs',
    'research/accept-latent-image-section7-v1.py'})
dump(OUT, dict(created_at=datetime.now(timezone.utc).isoformat(), parent=PARENT, goal_status='active',
    previous_goal_turn_classification='progress', scope='GenEval actual reading, five finite checks, candidate section7',
    acquisition=ident(manifest), reading=ident(LEDGER), finite=ident(finite_path), static=ident(static_path), candidate=ident(candidate),
    first_check_tool='8876c2', final_static_tool='c574bf', full_author_review_tools=['fa1480','93fc62'], final_wording_review='4a7c1e',
    counts=dict(new_pdf_pages=21, new_full_files=7, new_full_lines=888, new_checks=5, sections=7, subsections=123,
                math=593, display_math=130, sources=38), sections1_6_body_preserved=True,
    full_chapter_accepted=False, formal1613=False, lab109_created=False, new_datawhale_credit=False,
    whole_repositories_read=False, original_model_or_detector_run=False, new_build_or_browser=False, new_agents=False,
    public_release=False, private_repo_tool='c28ecc', prompt_metadata_downloaded=True, image_datasets_or_weights_downloaded=False,
    pending=['Lab109 original inputs and complete A/B/C/D design','runtime/weights and empty-condition provenance',
             'section8 and six answers','interactions and formal acceptance','remaining book and public launch'],
    handoff_history=dict(bytes=len(suffix), sha256=hashlib.sha256(suffix).hexdigest()),
    prior_bound_files_preserved=list(preserved.values()), files=[ident(p) for p in files],
    staged_validation=dict(expected_files_with_receipt=len(files)+1, require_index_exact_bytes=True)))
print(json.dumps(dict(receipt=ident(OUT), preserved=len(preserved), files_with_receipt=len(files)+1)))
