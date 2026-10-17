"""Receive chapter8 and worked answers; retain incomplete interaction/source/site gates."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def read(p):
    return json.loads((ROOT / p).read_text(encoding='utf-8'))


def ident(p):
    b = (ROOT / p).read_bytes()
    return {'path': p, 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}


def verify(r):
    assert ident(r['path']) == {k: r[k] for k in ('path', 'bytes', 'sha256')}, r['path']


def append(p, s):
    f = ROOT / p
    f.write_bytes(f.read_bytes() + ('\n\n' + s.strip() + '\n').encode('utf-8'))


out = ROOT / 'research/image-diffusion-section8-acceptance-v1.json'
assert not out.exists()
parent = subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT, text=True).strip()
assert parent == '4642fcb0809ef0ee341585936d6e3d4695c02900'
candidate = 'research/reading/multimodal-image-diffusion-course-candidate.md'
old = subprocess.check_output(['git','show','HEAD:'+candidate], cwd=ROOT)
new = (ROOT / candidate).read_bytes()
begin = '## 1. 要生成的是一类图片，不是一张藏起来的原图'.encode('utf-8')
end = '## 8. 把公式接成一组完整实验'.encode('utf-8')
old_body = old[old.index(begin):].rstrip(b'\r\n')
new_body = new[new.index(begin):new.index(end)].rstrip(b'\r\n')
assert old_body == new_body
static_path = 'research/image-diffusion-candidate-static-v7.json'
static = read(static_path)
verify(static['candidate'])
assert static['completed_candidate_sections'] == 8 and static['main_subsections'] == 102
assert static['worked_exercises'] == 6 and static['subsections'] == 108
assert static['math'] == 538 and static['display_math'] == 116
assert static['tables'] == 23 and static['sources'] == 34 and not static['warnings']
arithmetic_path = 'research/image-diffusion-answers-arithmetic-v1.json'
arithmetic = read(arithmetic_path)
assert arithmetic['passed'] and arithmetic['checks_count'] == len(arithmetic['checks']) == 40
assert all(c['passed'] for c in arithmetic['checks'])
for r in arithmetic['sources'] + [arithmetic['script']]:
    verify(r)
assert arithmetic['candidate'] == static['candidate']
assert not arithmetic['old_verifiers_reexecuted'] and not arithmetic['random_samples_models_training_GPU']
for name in ['b','c','d']:
    plan = read(f'labs/108-image-diffusion/{name}-plan-v1.json')
    assert all(j['status']=='not_started' and j['actual_results'] is None for j in plan['jobs'])
assert not read('labs/108-image-diffusion/d-bindings-v1.json')['runtime_satisfied']

mutable = {'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md',
           'research/reading/multimodal-image-diffusion-intake-design-v1.md','labs/108-image-diffusion/README.md',candidate}
prior_path = 'research/image-diffusion-d-acceptance-v1.json'
prior = read(prior_path)
preserved = {r['path']:r for r in prior['files']+prior['prior_bound_files_preserved'] if r['path'] not in mutable}
assert len(preserved) == 271
for r in preserved.values():
    verify(r)
assert not (ROOT / 'docs/zh-cn/course/16-multimodal/image-diffusion.md').exists()
assert not subprocess.check_output(['git','diff','--name-only','HEAD','--','docs','labs/106-speech-generation','labs/107-video-time-evidence'],cwd=ROOT)

note = '''## 2026-10-17：1612第8节与六份完整解答

父4642fcb0809ef0ee341585936d6e3d4695c02900，00e3a6洁净，上轮D为progress。本批将A—D设计接入第8节18小节，并完成六份推导答案。候选154365B/SHAb9db9e513b01f66c159cfd9e2ac6448f5bb6087d8c159f77fb6bb8d53974acdc，八节102主小节+六题；正文1—7字节保持，仅前置状态/来源增加。来源34，采用原C/D阅读记录，无新下载/上游全文阅读。

649ab5/2cdac4全文复读新增第8节，2aba8a/632a9b读六题；明确B固定验证矩阵、SGD教学参数与真实B不同、round/floor不同、子矩阵不是全部完成。e2468c v7严格静态通过：538公式116显示、23表、六details、2前置8关联5正文链接、零warning。90a86f答案核对40项通过，旧结果仅读回；新双点后验直接归一高斯似然，给定SGD/EMA用有理数，不是模型训练。见reading/multimodal-image-diffusion-section8-v1.md及image-diffusion-section8-acceptance-v1.json。

旧271绑定文件保持，B60/C28/D102模型作业全未启动、C运行门槛仍false。正式1612/交互尚无，236内容+7导航/正式1611沿用旧验收，无build/browser、新代理、训练/权重/图集/云费用或公开。下一步交互、采用历史来源与旧Datawhale七图视觉缺口，再整章正式接入验收。其他多模态、17编、模型家族/原文精读、真实Datawhale阅读及完整首版公开范围保留，Goal active，持续私有commit/push。
'''
append('research/implementation-log.md', note)
p = ROOT / 'research/reading/multimodal-image-diffusion-intake-design-v1.md'
s = p.read_bytes().decode('utf-8')
s = s.replace('截至本轮（父b2f0f9c6）在research形成七节84小节候选', '截至本轮（父4642fcb0）在research形成八节102主小节和六完整解答候选', 1)
s = s.replace('B完整设计/原创材料、C开放实现设计/有限接口、D资源与恢复完整设计已完成；第8正文、六题、交互仍待完成', 'B/C/D设计保持；第8正文18小节与六完整答案已形成候选，交互及整章审校/采用阅读缺口仍待完成', 1)
s = s.replace('现有七节候选与分层实验设计属于阶段进展', '现有八节/六答案候选与分层实验设计属于阶段进展', 1)
p.write_bytes(s.encode('utf-8'))
append(p.relative_to(ROOT).as_posix(), note)
p = ROOT / 'research/curriculum-multimodal.md'
s = p.read_bytes().decode('utf-8')
anchor = '> 2026-10-17 Lab108 D进展：'
assert s.count(anchor) == 1
s = s.replace(anchor, '> 2026-10-17 1612第8节进展：八节102主小节与六完整解答候选已齐，538公式严格渲染/40项答案有限核对通过；正式页仍未接入。见image-diffusion-section8-acceptance-v1.json。下一步交互、采用历史来源和旧Datawhale视觉缺口，再整章审校及网站验证；实验仍按真实执行范围记录。\n>\n'+anchor, 1)
p.write_bytes(s.encode('utf-8'))
p = ROOT / 'labs/108-image-diffusion/README.md'
s = p.read_bytes().decode('utf-8')
s = s.replace('正式1612尚未接入。', '八节正文与六份完整解答已形成候选；交互、采用资料缺口与整章审校待完成，正式1612尚未接入。', 1)
s = s.replace('已有结果直接读取；下一步是章节第8节、六份完整答案、交互和整章接入。', '已有结果直接读取；第8节和六份完整答案已写入候选，下一步是交互、采用资料核查和整章接入。', 1)
p.write_bytes(s.encode('utf-8'))
p = ROOT / 'HANDOFF.md'
marker = '下方保留历史迁移记录。'.encode('utf-8')
suffix = p.read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
top = '''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-17，1612八节与六答案）**：Goal active。父4642fcb0809ef0ee341585936d6e3d4695c02900，00e3a6洁净，上轮D是progress。八节102主小节与六完整答案已成候选，正式1612仍无；236内容+7导航和正式1611沿用验收。
>
> **下一步**读research/image-diffusion-section8-acceptance-v1.json和reading/multimodal-image-diffusion-section8-v1.md，制作对应边缘/联合、后验/MSE、U-Net结构、采样/clip、评价、资源的交互；处理采用范围内2015扩散/2019score/Improved DDPM历史来源与旧Datawhale七图视觉缺口，再整章审校、正式1612接入和本地网站验收。不要因书稿已齐就跳过阅读或交互，不默认下载权重/真实图集、租GPU或跑完整训练。
>
> 候选research/reading/multimodal-image-diffusion-course-candidate.md为154365B/SHAb9db9e513b01f66c159cfd9e2ac6448f5bb6087d8c159f77fb6bb8d53974acdc。原1—7节正文字节保持；第8节新增18小节，把A/B/C/D串成实验路径，六题含完整推导而非只给答案。649ab5/2cdac4/2aba8a/632a9b全文作者复读；SGD/0.9教学例不改B的Adam/.999，B05初始生成不扩写成全step0去噪，round与floor单列。
>
> e2468c v7静态检查：538公式/116显示、23表、34来源、六details，2前置8关联5正文内链，零warning。不是整章/浏览器验收。90a86f新答案核对40项通过：旧A/DDIM/D结果只读回，v0/±.45双点后验直接由似然归一核tanh/MSE；有理数核两坐标KL、显示、两步SGD/EMA。v.45后验p=.8807970779778824、噪声均值−.2654588746076866、最小MSE.7466210517582684；raw .4/.5、EMA .49/.491。这不是训练日志，不重跑已接收有限程序。
>
> Lab108设计和证据沿用D/C/B及A/U-Net/DDIM/评价各acceptance：D十三节23638B/SHA0ed5c02f49fa08e31e761baaeaacc528de90e51e924b3fa1e7020c5892a25c6a，16配置102模型作业未启动；d805e9冻结、4ce2a9首轮40声明/算术检查/八产物。C external gate定义已绑定，runtime_satisfied=false；九个D06别名对应B六项/C三项，不能重复运行/计预算。D源码三局部686行和九页采用文档不扩大成整库通读。接收读取器542c1e字段错误及修复保留。
>
> C为Diffusers0.35.2/b71269675ec1b85193107a691dd35c308e46f0a5、模型267b167dc01f0e4e61923ea244e8b988f84deb80；5796行阅读范围详见c-open-v1-ledger。682f3c启动/fe20cd完成18有限库检查，一次随机初始化CPU前向35746307参数/328张量；无公开权重/完整链/训练/GPU。28作业未启动，资产实际SHA/划分数/特征权重SHA仍空。DDIM50linspace19处/333trailing1处目标错位、截短DDPM末步加噪声保留；采用完整1000leading DDPM和100/50trailing DDIM。ENVIRONMENT_ADDENDUM区分旧环境观测与CPython3.12新环境配方。
>
> B60模型作业未启动，B1八峰8192/2048/2048点、B2条纹960/240/240图与22项材料检查保存；54274/50929参数是结构算术。A1/结构/DDIM/评价首次证据、原失败及源快照都保持。旧Lab106/107不重跑，包括Gloo失败；Lab107 D114作业未执行。正式1611为166378B/SHAbf4875fcbb63031c62f9db364af27d7594429f688315e01d73b701196def8de2。Qwen3-VL20/42页、原diffusion_utils.py未读及Datawhale图片缺口不冒称完成。
>
> 本批无新上游全文/下载、无build/browser、新代理、模型训练/权重/图集/云费用/公开。旧1503—1514独立审阅授权不外推16编。HANDOFF历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。潜空间/流匹配、图像视频生成、统一多模态、第17编、模型家族、论文/博客带读、实际Datawhale逐篇阅读及完整首版公开范围不缩；持续私有commit/push，完整验收后才公开。

'''
p.write_bytes(top.encode('utf-8')+marker+suffix)
changed = sorted(mutable) + [
    'research/check-image-diffusion-candidate-v7.mjs', static_path,
    'research/check-image-diffusion-answers-v1.py', arithmetic_path,
    'research/reading/multimodal-image-diffusion-section8-v1.md',
    'research/accept-image-diffusion-section8-v1.py',
]
assert len(changed)==len(set(changed))==12
receipt = {
    'created_at':datetime.now(timezone.utc).isoformat(),'parent':parent,'goal_status':'active','previous_goal_turn_classification':'progress',
    'scope':'Section8 and six complete worked-answer candidate; interactions/adopted-reading gaps/formal chapter and full site acceptance remain',
    'candidate':ident(candidate),'sections':8,'main_subsections':102,'worked_exercises':6,
    'sections1_7_body_preserved':{'bytes':len(old_body),'sha256':hashlib.sha256(old_body).hexdigest()},
    'author_full_read_tools':['649ab5','2cdac4','2aba8a','632a9b'],
    'static':{'file':ident(static_path),'tool':'e2468c','math':538,'display_math':116,'tables':23,'sources':34,'warnings':[]},
    'worked_answer_arithmetic':{'file':ident(arithmetic_path),'tool':'90a86f','checks':40,'passed':True,'old_programs_rerun':False},
    'new_upstream_acquisition_or_full_readings':False,
    'prior_acceptance':ident(prior_path),'prior_bound_files_preserved':list(preserved.values()),
    'B_C_D_model_jobs':'all not_started; complete executors unimplemented; D runtime gate false',
    'formal1612_exists':False,'site_pages_inherited':{'content':236,'navigation':7},
    'new_build_browser_agents_model_weights_datasets_full_training_cloud_spending':False,'published':False,
    'handoff_history':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},
    'next':['Image diffusion interactions','Adopted historical sources and old Datawhale seven-image gap',
            'Whole-chapter review/formal1612/site validation','All remaining book/families/readings/experiments/full public first edition'],
    'files':[ident(p) for p in changed],'staged_validation':{'expected_files_with_receipt':13,'require_index_exact_bytes':True},
}
with out.open('x',encoding='utf-8') as f:
    json.dump(receipt,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'files_with_receipt':13,'prior_preserved':len(preserved),'sections':8,'main_subsections':102,'answers':6,'goal':'active'}))
