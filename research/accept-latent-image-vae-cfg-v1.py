"""Receive VAE/CFG actual reading, finite derivations and candidate section1."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PARENT = '725c082b1d788d45e3f5aa9b8ade1164d084c00c'
OUT = 'research/latent-image-vae-cfg-acceptance-v1.json'
LEDGER = 'research/reading/multimodal-latent-image-vae-cfg-v1-ledger.json'


def read(p):
    return json.loads((ROOT / p).read_text(encoding='utf-8'))


def ident(p):
    b = (ROOT / p).read_bytes()
    return dict(path=p, bytes=len(b), sha256=hashlib.sha256(b).hexdigest())


def verify(r):
    assert ident(r['path']) == {k: r[k] for k in ('path', 'bytes', 'sha256')}, r['path']


def dump(p, r):
    (ROOT / p).write_bytes((json.dumps(r, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


assert not (ROOT / OUT).exists() and not (ROOT / LEDGER).exists()
assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip() == PARENT
assert not any((ROOT / 'labs').glob('109-*'))
assert not subprocess.check_output(['git', 'diff', '--name-only', 'HEAD', '--', 'docs', 'labs'], cwd=ROOT)
manifest_path = 'research/manifests/multimodal-latent-image-primary-v1.json'
m = read(manifest_path)
index = {r['path']: r for r in m['files'] + m['derived']}
note_path = 'research/reading/multimodal-latent-image-vae-cfg-v1.md'
note = (ROOT / note_path).read_text(encoding='utf-8')
sources = []
for title, next_title, stem in [('VAE 14页逐页观察', 'CFG 14页逐页观察', 'vae-v11'), ('CFG 14页逐页观察', '本章采用路径', 'cfg-v1')]:
    block = note.split('## ' + title, 1)[1].split('## ' + next_title, 1)[0]
    observations = re.findall(r'^\| (\d+) \| (.+) \|$', block, re.M)
    assert [int(n) for n, _ in observations] == list(range(1, 15))
    base = '.references/multimodal-latent-image/primary-v1/' + stem
    verify(index[base + '.pdf'])
    pages = []
    for n, observation in observations:
        assert len(observation) > 40
        txt, png = index[base + f'/page-{int(n):02}.txt'], index[base + f'/page-{int(n):02}.png']
        verify(txt); verify(png)
        pages.append(dict(page=int(n), text=txt, rendered_image=png, status='text_and_page_image_actually_read', observation=observation))
    sources.append(dict(source=index[base + '.pdf'], status='full_text_and_all_page_images_read', pages=pages))
old_ledger = 'research/reading/multimodal-latent-image-ldm-v1-ledger.json'
dump(LEDGER, dict(created_at=datetime.now(timezone.utc).isoformat(), reader='root', sources=sources,
    human_observations=ident(note_path), acquisition_manifest=ident(manifest_path),
    text_pages_read_this_batch=28, page_images_viewed_this_batch=28,
    previous_LDM_reading=ident(old_ledger), cumulative_batch_pdf_pages_read=75,
    previous_LDM_pages_recredited=False, supersedes_previous_unread_status_for=['vae-v11', 'cfg-v1'],
    cited_papers_counted_as_read=False, new_datawhale_reading=False, author_code_read_or_executed=False))

finite_path = 'research/latent-image-vae-cfg-check-v1.json'
finite = read(finite_path); verify(finite['source'])
assert finite['passed'] and finite['check_count'] == 27 and len(finite['checks']) == 27
assert all(x['passed'] for x in finite['checks'])
static_path = 'research/latent-image-candidate-static-v2.json'
static = read(static_path); verify(static['candidate'])
assert static['math'] == 73 and static['display_math'] == 17 and static['subsections'] == 12
assert static['completed_sections'] == 1 and not static['warnings'] and static['formal_page_absent']
candidate = static['candidate']['path']
mutable = {'HANDOFF.md', 'research/curriculum-multimodal.md', 'research/implementation-log.md', 'research/reading/multimodal-latent-image-intake-v1.md'}
prior_path = 'research/latent-image-intake-acceptance-v1.json'
prior = read(prior_path)
preserved = {r['path']: r for r in prior['files'] + prior['prior_bound_files_preserved'] + [ident(prior_path)] if r['path'] not in mutable}
for row in preserved.values():
    verify(row)
for letter, count in [('b', 60), ('c', 28), ('d', 102)]:
    jobs = read(f'labs/108-image-diffusion/{letter}-plan-v1.json')['jobs']
    assert len(jobs) == count and all(j['status'] == 'not_started' and j['actual_results'] is None for j in jobs)
assert read('labs/108-image-diffusion/d-bindings-v1.json')['runtime_satisfied'] is False

intake_path = 'research/reading/multimodal-latent-image-intake-v1.md'
f = ROOT / intake_path
s = f.read_bytes().decode('utf-8')
start = '状态：2026-10-17开始，2026-10-18续接；研究起步，尚无1613候选/正式正文、交互或完整实验规格。父提交ff5cf679500ff14726ecd368a3e4d87be428a8f9；1612正式整合已完成，整书Goal仍active。'
assert s.count(start) == 1
s = s.replace(start, '最新状态（2026-10-18，父725c082b）：VAE/CFG两篇28页文字和图全读，获取批次75页现均有实际阅读记录；27项新有限核对通过。1613候选第1节12小节已写，73公式/17显示式严格静态通过，作者全文复读。第2—8节、六答案、Lab109完整规格、交互与正式页仍待完成。接收见`../latent-image-vae-cfg-acceptance-v1.json`，Goal active。\n\n下文保留父ff5cf679起步时的结构与输入合同；旧表中“已取得但未读”对应当时状态，最新阅读以`multimodal-latent-image-vae-cfg-v1.md`及ledger为准。', 1)
s = s.replace('## 已有证据与缺口', '## 起步时的证据与缺口（历史）', 1)
s = s.replace('这是待写结构，不计入已完成正文或全书覆盖数。', '八节结构保留；当前第1节已形成候选，其余待写，不计正式全书覆盖数。', 1)
s = s.replace('1. 实际读完已固定的VAE与CFG全部正文/附录/图表，记录版本差异和条件，不重新获取或把下载当阅读。', '1. 先核采用的VQ/感知-对抗表示原文，并写第2节完整VAE/VQ解释；VAE/CFG固定全文已读，不重复计阅读信用。', 1)
s = s.replace('2. 核采用的VQ/感知-对抗表示原文与LDM最小源码路径；记录论文与实现的区别，尤其缩放、量化、cross-attention与guidance。', '2. 固定LDM最小源码路径，记录许可与论文/实现的区别，尤其缩放、量化、cross-attention、空条件和guidance；后续配置以源码证据冻结。', 1)
f.write_bytes(s.encode('utf-8'))

summary = '''## 2026-10-18：VAE/CFG全文、27项解析核对与1613第一节

父725c082b1d788d45e3f5aa9b8ade1164d084c00c，24d4d2洁净，上轮1613起步为progress。本轮直接读已有固定缓存：VAE arXiv1312.6114v11与CFG2207.12598v1各14页全部文字/图表/附录，28条逐页观察。加上旧LDM47页，本获取批次75页均实际图文阅读，旧ledger的VAE/CFG未读状态只保留历史，新ledger明确覆盖。不重新下载/渲染，不重计LDM或旧Datawhale，作者代码仍未读未运行。

VAE核两种KL、解析正则/采样重建、log variance参数化、归约和聚合后验；原文编码器名称/互信息方向等笔误按概率定义处理，附录全局VB/HMC不直接进入实现。CFG核w与s=1+w、丢条件/共享参数/两路计算，FID下降文字与表格相反、T512/1024标注冲突如实保留。逐时刻幂密度不自动证明精确终点采样，网络场不保证保守。

a1996c首次27项确定性解析检查通过：线性高斯ELBO/gap/梯度、单个估计不是逐点界、两点二次求积、归约、KL信息分解、CFG混合、条件丢弃偏差、后验权重的边缘score以及有效联合分布的前向族反例（方差差9/56）。不是模型运行/训练，不重跑上轮24项。推导与范围见reading/multimodal-latent-image-vae-cfg-v1.md，结果latent-image-vae-cfg-check-v1.json。

1613候选第一节12小节已写。cb7eb8全文复读候选、d08fff全文复读研究笔记；澄清恒等解码例的高斯输入后果、三问题标题以及“失去信息不要求等于先验”的研究句子。最终候选17435B/SHA375236a1a65f571961db930cd1a9c478652e8fbbe0b850f3cabff3d390e9cf29。09eaba初静态通过，275ba6文字审校后最终静态73公式/17显示式/2表/4来源零warning；只检查第一节，不是完整章节/网站验收。

接收latent-image-vae-cfg-acceptance-v1.json。正式1613/Lab109/交互尚无，docs/labs未改，237内容+7导航保持，无新build/browser/代理/权重/图集/GPU/云费/公开。Lab108 B60/C28/D102作业未启动、C runtime_satisfied=false保持，旧实验不重跑。

下一步VQ/表示损失一手依赖与LDM采用源码，再完成第2—8节、六答案、Lab109 CPU至多GPU完整设计和交互/正式整页验收。DiT/flow/视频/统一多模态、第17编、家族、精读、相关Datawhale和完整首版公开均保留；Goal active，持续私有commit/push。
'''
f = ROOT / 'research/implementation-log.md'
f.write_bytes(f.read_bytes() + ('\n\n' + summary.strip() + '\n').encode('utf-8'))
f = ROOT / 'research/curriculum-multimodal.md'; b = f.read_bytes()
anchor = '> 2026-10-18 1613起步：'.encode('utf-8'); assert b.count(anchor) == 1
prefix = '> 2026-10-18 1613第一节：VAE/CFG28页全文图文已读，获取批次累计75页；27项解析核对通过。第一节12小节候选、73公式/17显示式严格静态和作者全文复读完成，见latent-image-vae-cfg-acceptance-v1.json。第2—8节/六答案/Lab109/交互与正式页仍待完成；接读采用VQ/表示损失与LDM源码，正式目录及完整后续范围保持。\n>\n'.encode('utf-8')
f.write_bytes(b.replace(anchor, prefix + anchor, 1))
f = ROOT / 'HANDOFF.md'; marker = '下方保留历史迁移记录。'.encode('utf-8')
suffix = f.read_bytes().split(marker, 1)[1]
assert len(suffix) == 12558 and hashlib.sha256(suffix).hexdigest() == '1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
top = '''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，VAE/CFG与1613第一节）**：Goal active。父725c082b1d788d45e3f5aa9b8ade1164d084c00c，24d4d2洁净，上轮起步为progress。最新接收research/latent-image-vae-cfg-acceptance-v1.json。1613候选仅第1节12小节，正式目录保持237内容+7导航，整书未完成/未公开。
>
> **下一步**读research/reading/multimodal-latent-image-vae-cfg-v1.md及ledger、multimodal-latent-image-course-candidate.md、multimodal-latent-image-intake-v1.md。VAE v11/CFG v1各14页图文现已全读；连同上轮LDM12+35，本获取批次75页全读，固定身份在research/manifests/multimodal-latent-image-primary-v1.json，缓存.references/multimodal-latent-image/primary-v1/。旧LDM ledger的VAE/CFG未读是历史，不回写旧证据。接着核采用VQ/感知-对抗表示原文与LDM最小源码/许可，再写第2节及余下章节。作者代码仍未读未运行，无需重取/重渲染已读PDF。
>
> a1996c首次27项解析核对通过，research/check-latent-image-vae-cfg-v1.py与latent-image-vae-cfg-check-v1.json冻结；覆盖ELBO两KL/重参数化/归约/信息分解、s=1+w、空条件偏差、后验权重边缘score及幂密度前向族不一致（方差差9/56）。不是模型实测。VAE正文名称/符号与CFG FID文字、T512/1024等疑点记录在逐页笔记，不把印刷问题变成未经检查的代码缺陷。旧24项/旧Lab不重跑。
>
> 候选17435B/SHA375236a1a65f571961db930cd1a9c478652e8fbbe0b850f3cabff3d390e9cf29，第一节12小节已写：数组/字节、潜坐标/信息损失、重建与生成/聚合后验、两阶段/尺度、条件/评价成本。cb7eb8全文复读，随后两处文字澄清；d08fff复读研究记录并澄清信息独立性。最终275ba6严格静态73公式/17显示式/2表/4来源零warning，旧初版静态保留。第2—8节、六答案、Lab109完整规格/目录、交互及正式1613均未完成；不要把第一节静态当整章验收。
>
> 正式1612见research/image-diffusion-formal-acceptance-v1.json，正文仍168249B/SHA74ae489a67ee6437e33107b82f35de8794a3ff2fa35fcd7eb9c8a8057fb63e70，八节109主小节/六答案/七交互。既有609公式/129显示式/最终构建307.57秒及完整本地整页验证有效；手机同页侧栏修补与原失败保留。浏览器/预览已停止，本轮docs/labs未改，无新build/browser。
>
> Lab108 A/B/C/D冻结产物/原失败保持，B60/C28/D102完整作业未启动，C runtime_satisfied=false；C既有一次随机初始化CPU前向不是权重/训练验收。Lab106/107含原Gloo失败不重跑；Lab107 D114未执行。Qwen3-VL20/42页、原diffusion_utils.py未读、2019/2021外部补充未读等缺口保留各台账范围。旧Datawhale没有新增阅读信用。
>
> DiT/flow、图像视频生成、统一多模态及综合项目从1614起按依赖顺延，旧curriculum编号仅历史，不删范围。第17编、模型家族、论文/博客带读、相关Datawhale逐篇阅读及完整首版公开全部保留。无新代理、模型训练、权重/图集/GPU/云费或公开；1503—1514旧代理授权不扩到16xx。持续私有commit/push，完整首版验收后才公开仓库/Pages。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。

'''
f.write_bytes(top.encode('utf-8') + marker + suffix)

files = sorted(mutable | {LEDGER, note_path, finite_path, static_path, candidate,
    'research/latent-image-candidate-static-v1.json', 'research/check-latent-image-candidate-v1.mjs',
    'research/check-latent-image-vae-cfg-v1.py', 'research/accept-latent-image-vae-cfg-v1.py'})
receipt = dict(created_at=datetime.now(timezone.utc).isoformat(), parent=PARENT, goal_status='active', previous_goal_turn_classification='progress',
    scope='VAE/CFG full fixed-paper reading and 1613 candidate section1 only', reading=ident(LEDGER), finite=ident(finite_path), static=ident(static_path), candidate=ident(candidate),
    actual_checks=dict(first_finite_tool='a1996c', count=27, static_tool='275ba6', math=73, display_math=17),
    author_review=dict(candidate_full='cb7eb8', research_note_full='d08fff', corrections='Clarify identity decoder outside two supported points; simplify evaluation heading; independence of input need not imply matching prior'),
    counts=dict(new_read_pages=28, prior_LDM_pages=47, cumulative_primary_batch_pages=75, completed_candidate_sections=1, planned_sections=8, exercises_completed=0),
    full_chapter_accepted=False, formal1613=False, lab109_created=False, new_model_execution=False, new_build_or_browser=False, public_release=False, new_agents=False,
    pending=['adopted VQ and representation-loss primary sources', 'adopted LDM code and license', 'sections2-8 and six answers', 'Lab109 complete design', 'interactions and formal local acceptance', 'complete book and publication'],
    handoff_history=dict(bytes=len(suffix), sha256=hashlib.sha256(suffix).hexdigest()),
    prior_bound_files_preserved=list(preserved.values()), files=[ident(p) for p in files], staged_validation=dict(expected_files_with_receipt=len(files)+1, require_index_exact_bytes=True))
dump(OUT, receipt)
print(json.dumps(dict(receipt=ident(OUT), preserved=len(preserved), files_with_receipt=len(files)+1, reading_pages=28, checks=27)))
