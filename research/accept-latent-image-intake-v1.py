"""Receive actual primary reading and finite arithmetic, not a finished chapter.

Only records observations already written by the reader. File acquisition and
hash checking do not confer reading credit. Does not run model/old tests/builds.
"""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'research/latent-image-intake-acceptance-v1.json'
LEDGER = 'research/reading/multimodal-latent-image-ldm-v1-ledger.json'
PARENT = 'ff5cf679500ff14726ecd368a3e4d87be428a8f9'
MARKER = '下方保留历史迁移记录。'.encode('utf-8')
TAIL_SHA = '1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'


def read(p):
    return json.loads((ROOT / p).read_text(encoding='utf-8'))


def ident(p):
    b = (ROOT / p).read_bytes()
    return dict(path=p, bytes=len(b), sha256=hashlib.sha256(b).hexdigest())


def verify(r):
    assert ident(r['path']) == {k: r[k] for k in ('path', 'bytes', 'sha256')}, r['path']


def dump(p, obj):
    (ROOT / p).write_bytes((json.dumps(obj, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


def append(p, text):
    f = ROOT / p
    f.write_bytes(f.read_bytes() + ('\n\n' + text.strip() + '\n').encode('utf-8'))


assert not (ROOT / OUTPUT).exists() and not (ROOT / LEDGER).exists()
assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip() == PARENT
assert not any((ROOT / 'labs').glob('109-*'))
manifest_path = 'research/manifests/multimodal-latent-image-primary-v1.json'
m = read(manifest_path)
assert m['complete'] and not m['failures'] and sum(m['page_counts'].values()) == 75
for row in m['files'] + m['derived']:
    verify(row)
assert all(r['reading_state'] == 'acquired_not_read' for r in m['files'])
index = {r['path']: r for r in m['files'] + m['derived']}
note_path = 'research/reading/multimodal-latent-image-ldm-v1.md'
note = (ROOT / note_path).read_text(encoding='utf-8')
main_text = note.split('## 正式12页逐页观察', 1)[1].split('## 补充35页逐页观察', 1)[0]
supp_text = note.split('## 补充35页逐页观察', 1)[1].split('## 采用、纠正与尚未解决的边界', 1)[0]


def page_observations(block, stem, count):
    rows = re.findall(r'^\| (\d+) \| (.+) \|$', block, re.M)
    assert [int(n) for n, _ in rows] == list(range(1, count + 1))
    result = []
    for n, observation in rows:
        assert len(observation) > 40
        prefix = '.references/multimodal-latent-image/primary-v1/' + stem + f'/page-{int(n):02}'
        result.append(dict(page=int(n), text=index[prefix + '.txt'], rendered_image=index[prefix + '.png'],
                           status='text_and_page_image_actually_read', observation=observation))
    return result


sources = []
for stem, count, block in [('ldm-cvpr2022', 12, main_text), ('ldm-cvpr2022-supp', 35, supp_text)]:
    pdf = index['.references/multimodal-latent-image/primary-v1/' + stem + '.pdf']
    sources.append(dict(source=pdf, status='full_text_and_all_page_images_read', pages=page_observations(block, stem, count)))
for stem in ['vae-v11', 'cfg-v1']:
    sources.append(dict(source=index['.references/multimodal-latent-image/primary-v1/' + stem + '.pdf'],
                        status='acquired_not_read', pages_read=[], total_pages=m['page_counts'][stem]))
dump(LEDGER, dict(created_at=datetime.now(timezone.utc).isoformat(), reader='root',
    scope='LDM one work: formal12 plus supplemental35, including repeated reference lists; no author code',
    acquisition_manifest=ident(manifest_path), human_observations=ident(note_path),
    acquired_pdf_pages=75, actually_read_text_pages=47, actually_viewed_page_images=47,
    unread_pdf_pages=28, source_code_read_or_executed=False, sources=sources,
    reading_evidence='See human observations for text tool chunks and actual view_image batches; earlier truncated output excluded until re-read.',
    old_datawhale_credit_added=False, cited_papers_counted_as_read=False))

finite_path = 'research/latent-image-foundations-check-v1.json'
finite = read(finite_path)
verify(finite['source'])
assert finite['passed'] and finite['check_count'] == 24 and len(finite['checks']) == 24
assert all(x['passed'] for x in finite['checks'])

mutable = {'HANDOFF.md', 'research/curriculum-multimodal.md', 'research/implementation-log.md'}
previous_path = 'research/image-diffusion-formal-acceptance-v1.json'
previous = read(previous_path)
preserved = {r['path']: r for r in previous['files'] + previous['prior_bound_files_preserved'] + [ident(previous_path)] if r['path'] not in mutable}
for row in preserved.values():
    verify(row)
assert not subprocess.check_output(['git', 'diff', '--name-only', 'HEAD', '--', 'docs', 'labs'], cwd=ROOT)
for letter, count in [('b', 60), ('c', 28), ('d', 102)]:
    jobs = read(f'labs/108-image-diffusion/{letter}-plan-v1.json')['jobs']
    assert len(jobs) == count and all(j['status'] == 'not_started' and j['actual_results'] is None for j in jobs)
assert read('labs/108-image-diffusion/d-bindings-v1.json')['runtime_satisfied'] is False

summary = '''## 2026-10-18：1613潜表示起步、LDM逐页阅读与24项有限核对

父ff5cf679500ff14726ecd368a3e4d87be428a8f9，199f73初始洁净，上轮1612正式整合为progress。按完整多模态方案进入潜表示与条件生成，不把旧curriculum一行的负载挤成概述；DiT/flow、图像视频生成、统一多模态及后续全书范围均保留。

取得固定LDM正式12+补充35、VAE14、CFG14共75页，仅LDM47页现已全部实际读文字和页图。47条逐页观察、PDF/逐页文本/PNG身份与真实未读范围见reading/multimodal-latent-image-ldm-v1.md及ledger；VAE/CFG28页仍取得未读，LDM作者代码未读未运行。引用清单不扩增所引论文信用，旧Datawhale仅读回相关观察，不新增全文信用。先前一批图片/文本返回截断，未按该批算已读，已分批补看。

主要教学发现：重建质量不同于生成先验；VQ-LDM在量化前连续z扩散；原始文本条件编码器不是后续SD CLIP；尺度改变有效SNR。原文Q/K/V尺寸、t=1高斯KL边界、Eq16引导符号、88×8形状与表18数值不一致分别记录，数学采用点独立推导，其余待源码核实，不把印刷问题当已发现代码缺陷。

8b4f54首次24项确定性检查通过：空间/标量/字节比64/48/12，重建碰撞与坏先验反例，非零均值缩放/SNR，内点后验与终端KL，交叉注意力形状/数值及观测梯度引导方向。完整推导见reading/multimodal-latent-image-foundations-v1.md，结果latent-image-foundations-check-v1.json；无模型前向/训练/实际硬件测量。

reading/multimodal-latent-image-intake-v1.md写明八节正文合同、六题范围与Lab109 A/B/C/D起步设计。尚无1613候选/正式页、交互或Lab109目录/冻结规格，不增加正式目录数。正式1612与Lab108全部文件保持，无新构建/浏览器，也不重跑旧实验。Lab108 B60/C28/D102全未启动、C实际门槛false不变。

接收latent-image-intake-acceptance-v1.json。下一步实际读VAE/CFG并核采用VQ/表示损失原文与LDM最小代码路径，再完整正文、答案、实验设计、交互与本地验收。无新代理、权重/数据集/GPU/云费/公开，持续私有commit/push。第17编、家族、精读、相关Datawhale及完整首版公开不缩，Goal active。
'''
append('research/implementation-log.md', summary)
curr = ROOT / 'research/curriculum-multimodal.md'
old = curr.read_bytes()
anchor = '> 2026-10-17 1612正式接入：'.encode('utf-8')
assert old.count(anchor) == 1
entry = '> 2026-10-18 1613起步：LDM正式12+补充35共47页文字/图全部读完，24项独立有限算术通过；VAE/CFG28页已取得但未读，作者代码未读。八节/六题/Lab109起步合同见reading/multimodal-latent-image-intake-v1.md，接收latent-image-intake-acceptance-v1.json。正式1613、Lab109完整规格与交互尚无，站点保持237内容+7导航；接着读采用原文/源码，DiT/flow/视频/统一多模态和全书公开范围保留。\n>\n'.encode('utf-8')
curr.write_bytes(old.replace(anchor, entry + anchor, 1))
handoff = ROOT / 'HANDOFF.md'
suffix = handoff.read_bytes().split(MARKER, 1)[1]
assert len(suffix) == 12558 and hashlib.sha256(suffix).hexdigest() == TAIL_SHA
top = '''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，1613潜表示起步）**：Goal active。父ff5cf679500ff14726ecd368a3e4d87be428a8f9，199f73初始洁净，上轮1612正式整合为progress。最新接收research/latent-image-intake-acceptance-v1.json。本轮只是新章研究起步，正式目录保持237内容+7导航，整书未完成/未公开。
>
> **下一步**先读research/reading/multimodal-latent-image-intake-v1.md、multimodal-latent-image-ldm-v1.md及ledger、multimodal-latent-image-foundations-v1.md。固定来源见research/manifests/multimodal-latent-image-primary-v1.json，缓存.references/multimodal-latent-image/primary-v1/。75页已获取，其中LDM正式12+补充35共47页图文全读；VAE14与CFG14仍正文未读，作者代码未读未运行。不要重取/重渲染或把下载算已读。先实际读VAE/CFG，再核采用VQ/感知-对抗表示原文及LDM最小源码路径。
>
> LDM逐页记录已区分原始学习的文本条件编码器与后来的SD CLIP、VQ量化前连续潜变量、标量尺度与有效SNR、重建/生成/条件遵循和实际成本。Q/K/V尺寸、t=1正方差边界、引导Eq16正负号、88×8潜形状及表18算术疑点如实记录；独立数学结论不冒充已核作者代码。旧Datawhale仅复核相关旧观察，无新增通读信用，引用清单不算所引论文已读。
>
> 8b4f54首次24项有限确定性检查全部通过；research/check-latent-image-foundations-v1.py与结果latent-image-foundations-check-v1.json已冻结，不重跑来增证据。它们核64/48/12比、重建/先验反例、缩放/SNR、内点后验/先验KL、注意力小矩阵和观测引导方向，无模型/训练实测。1613八节、六题和Lab109 A/B/C/D只是起步合同；尚无候选/正式正文、交互、Lab109目录或完整规格。按原文→正文/完整设计→必要检查→交互/整页验收推进。
>
> 正式1612见research/image-diffusion-formal-acceptance-v1.json：docs/zh-cn/course/16-multimodal/image-diffusion.md仍168249B/SHA74ae489a67ee6437e33107b82f35de8794a3ff2fa35fcd7eb9c8a8057fb63e70，八节109主小节/六答案/七交互，609公式/129显示式。上一轮最终构建307.57秒和本地整页/搜索/收藏/恢复/移动验收已通过；手机同页侧栏修补与原失败均保留。浏览器与预览已停止，本轮未改docs/labs或重跑构建。1611只在上一轮加related，当前166405B/SHAe9c72f3635e2348679874c2308fb32f22afb134ea00bcfb25a7f6db292440328。
>
> Lab108 A/B/C/D冻结产物与原失败保持，B60/C28/D102完整作业未启动，C runtime_satisfied=false；C仅既有随机初始化CPU前向，不是公开权重/完整训练。Lab106/107（含原Gloo失败）及旧有限检查不重跑；Lab107 D114未执行。其余阅读缺口如Qwen3-VL20/42页、原diffusion_utils.py未读、2019/2021外部补充未读，保持各自台账边界。
>
> DiT/flow、图像视频生成、统一多模态与综合项目按知识负载从1614起顺延；旧curriculum v1编号仅是历史设计，不删任何范围。第17编、模型家族、论文/博客带读、相关Datawhale真实逐篇阅读及完整首版公开仍全部保留。没有新代理、模型训练、权重/图集/GPU/云费或公开；不要把1503—1514的旧代理授权扩到16xx。持续私有commit/push，完整首版验收后才公开仓库与Pages。HANDOFF历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。

'''
handoff.write_bytes(top.encode('utf-8') + MARKER + suffix)

files = sorted(mutable | {manifest_path, note_path, LEDGER, finite_path,
    'research/acquire-latent-image-primary-v1.py',
    'research/check-latent-image-foundations-v1.py',
    'research/accept-latent-image-intake-v1.py',
    'research/reading/multimodal-latent-image-foundations-v1.md',
    'research/reading/multimodal-latent-image-intake-v1.md'})
receipt = dict(created_at=datetime.now(timezone.utc).isoformat(), parent=PARENT, goal_status='active',
    previous_goal_turn_classification='progress', scope='1613 intake, LDM47-page reading and original finite arithmetic only',
    acquisition=ident(manifest_path), reading=ident(LEDGER), finite_checks=ident(finite_path), first_check_tool='8b4f54',
    counts=dict(acquired_pdf_pages=75, read_text_and_images=47, unread_pdf_pages=28, finite_checks=24),
    pending=['VAE14 and CFG14 actual reading', 'adopted VQ/loss primary sources', 'LDM adopted code reading',
             '1613 eight sections and six answers', 'Lab109 complete specifications', 'interactions and formal integration', 'remaining complete book and publication'],
    formal1613=False, lab109_created=False, new_model_or_author_code_execution=False, new_build_or_browser=False,
    public_release=False, new_agents=False, prior_bound_files_preserved=list(preserved.values()),
    handoff_history=dict(bytes=len(suffix), sha256=hashlib.sha256(suffix).hexdigest()),
    files=[ident(p) for p in files], staged_validation=dict(expected_files_with_receipt=len(files) + 1, require_index_exact_bytes=True))
dump(OUTPUT, receipt)
print(json.dumps(dict(receipt=ident(OUTPUT), preserved=len(preserved), files_with_receipt=len(files) + 1, reading_pages=47, finite_checks=24)))
