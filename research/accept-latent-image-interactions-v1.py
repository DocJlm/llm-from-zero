"""Receive six analytic interactions, bounded browser checks and partial author reread."""
from datetime import datetime,timezone
import hashlib,json,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PARENT='7560d2adb4365d4f5176963469d9a53977e48973'
LAB='labs/109-latent-image-generation/'
CANDIDATE='research/reading/multimodal-latent-image-course-candidate.md'
THEME='docs/.vitepress/theme/index.js'
NOTE='research/reading/multimodal-latent-image-interactions-v1.md'
LEDGER='research/reading/multimodal-latent-image-author-review-part1-v1.json'
OUT='research/latent-image-interactions-acceptance-v1.json'
OUTPUT='output/playwright/latent1613/'
def read(p):return json.loads((ROOT/p).read_bytes())
def ident(p):
    b=(ROOT/p).read_bytes();return dict(path=p,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def verify(r):assert ident(r['path'])=={k:r[k] for k in ('path','bytes','sha256')},r['path']
def dump(p,obj):
    assert not (ROOT/p).exists(),p
    (ROOT/p).write_bytes((json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
assert not (ROOT/OUT).exists() and not (ROOT/LEDGER).exists()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==PARENT
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT)
assert not subprocess.check_output(['git','diff','--name-only','--','docs/zh-cn'],cwd=ROOT)
assert not (ROOT/'docs/zh-cn/course/16-multimodal/latent-image-generation.md').exists()
final=read(OUTPUT+'build-final.json');initial=read(OUTPUT+'build-v1.json')
assert final['returncode']==initial['returncode']==0
for r in final['sources']:verify(r)
for r in initial['sources'][1:]:verify(r)
for name in ['build-v1.log','build-final.log']:
    log=(ROOT/OUTPUT/name).read_text(encoding='utf-8')
    assert '237 articles, 7 navigation pages' in log and 'build complete' in log
numeric=read('research/latent-image-interactions-numeric-v1.json')
assert numeric['tests']==numeric['passed']==11 and numeric['failed']==0
for r in numeric['sources']:verify(r)
controls=read(OUTPUT+'controls.json');visual=read(OUTPUT+'visual-final.json');details=read(OUTPUT+'final-details.json')
for report,count in [(controls,30),(visual,4),(details,4)]:
    assert report['passed'] and len(report['checks'])==count
    assert not any(report['diagnostics'].values())
assert not read(OUTPUT+'visual.json')['passed']
assert 'keyboard horizontal scroll size' in read(OUTPUT+'visual.json')['error']
assert len(visual['screenshots'])==15 and len(visual['scrolls'])==3
for p in visual['screenshots']:assert (ROOT/OUTPUT/p).exists()
assert len(list((ROOT/OUTPUT).glob('*.png')))==32
cleanup=read(OUTPUT+'cleanup.json');assert cleanup['server_stopped'] and cleanup['browser_closed']
static=read('research/latent-image-interactions-static-v2.json')
verify(static['candidate']);verify(static['component'])
assert static['previous_body_preserved_except_six_insertions_and_documented_3_9_wording']
assert static['math']==768 and static['display_math']==154 and len(static['interaction_modes'])==6
assert not static['warnings'] and not static['vue_compilation_errors']
assert static['site_content_pages']==237 and static['site_navigation_pages']==7

old_theme=subprocess.check_output(['git','show',PARENT+':'+THEME],cwd=ROOT).decode('utf-8').replace('\r\n','\n')
theme=(ROOT/THEME).read_text(encoding='utf-8').replace("\nimport LatentImageLab from './components/LatentImageLab.vue'",'',1)
theme=theme.replace("\n    app.component('LatentImageLab', LatentImageLab)",'',1)
assert theme==old_theme
mutable={'HANDOFF.md','research/implementation-log.md','research/curriculum-multimodal.md',
         'research/reading/multimodal-latent-image-intake-v1.md',LAB+'README.md',CANDIDATE,THEME}
prior_path='research/latent-image-section8-acceptance-v1.json';prior=read(prior_path)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[ident(prior_path)] if r['path'] not in mutable}
for r in preserved.values():verify(r)
for path,count in [(LAB+'b-plan-v1.json',163),(LAB+'c-plan-v1.json',35),(LAB+'d-plan-v1.json',250),
                   ('labs/108-image-diffusion/b-plan-v1.json',60),('labs/108-image-diffusion/c-plan-v1.json',28),
                   ('labs/108-image-diffusion/d-plan-v1.json',102)]:
    jobs=read(path)['jobs'];assert len(jobs)==count and all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
for path in [LAB+'d-bindings-v1.json','labs/108-image-diffusion/d-bindings-v1.json']:assert not read(path)['runtime_satisfied']
marker='下方保留历史迁移记录。'.encode('utf-8');suffix=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'

body=(ROOT/CANDIDATE).read_text(encoding='utf-8');review=[]
for section,tools,observations in [
    (1,['d6571d'],['Separate position/scalar/byte ratios and computational costs','Collision and independent sampling differ from paired recovery','Coordinate transforms, aggregate posterior and two-stage roles remain explicit']),
    (2,['bf1cc9','0fc7a1'],['ELBO gap KL and prior KL are distinguished','Sampling gradients and reductions agree with the authored scalar examples','VQ STE and true derivative, legacy beta/reduction differences are explicit','Perceptual and adversarial signals retain limits and state/gradient distinctions']),
    (3,['faed36'],['Cache sample/mode and scale conventions distinguish three latent arrays','Sampling endpoints and zero-coefficient random draws remain implementation-specific','Corrected one contradictory sentence before the vector-error relation in3.9; all equations and values unchanged'])]:
    fragment=('## '+str(section)+'. '+body.split('## '+str(section)+'. ',1)[1].split('## '+str(section+1)+'. ',1)[0]).encode('utf-8')
    review.append(dict(section=section,subsections=len(re.findall(rb'^### ',fragment,re.M)),normalized_utf8_bytes=len(fragment),sha256=hashlib.sha256(fragment).hexdigest(),tools=tools,observations=observations))
assert sum(r['subsections'] for r in review)==51
dump(LEDGER,dict(created_at=datetime.now(timezone.utc).isoformat(),candidate=ident(CANDIDATE),reader='root author',
    scope='Author reread of sections1-3 only, not new upstream/source reading',sections=review,
    narrow_edit=dict(section='3.9',before='两个误差之间并不偶然相等，而是满足：',after='这两个误差并不相等，但有确定的比例关系。先看向量误差：',formula_and_values_unchanged=True),
    remaining=['sections4-8','six worked answers in continuous whole-chapter review','formal-page integration and browser checks'],
    whole_chapter_read=False,independent_review=False,new_upstream_reading=False,new_datawhale_credit=False))

p=ROOT/NOTE;p.write_bytes(p.read_bytes()+f'\n接收补记：最终全站构建exit0，命令{final["seconds"]:.2f}秒；精确输入身份和日志在`output/playwright/latent1613/build-final.json`及`.log`。已核当前组件/计算模块/数据/主题字节一致。\n'.encode('utf-8'))
summary=f'''## 2026-10-18：1613六类解析交互与前三节复读

父7560d2adb4365d4f5176963469d9a53977e48973，86c9e5洁净，上一第8节/六答案轮为progress。新增LatentImageLab六模式和纯JS计算，ea5c6b只读导出四来源/五参数；100d6a首次Node11组通过，旧实验不重跑。a02e86最终SFC/严格公式768/154通过，候选189697B/SHA0b7b9a211417141cea67999702bf7b407c52c4447e897a5cd327714048e61ac2。

独立fixture控件4d2dd1的30项通过含六JSON剪贴板；初favicon404与e66539 End不横滚保留。改用方向键后三表横移，修灰块字色/蓝字对比与s1/分支提示；d1a0b4四补核、24e8f5四布局/键盘检查通过。图审31张，最终15张采用，全部32PNG过程保留。初构建379.92秒、最终{final['seconds']:.2f}秒均exit0，仍237内容+7导航，不含正式1613。保留chunk提示。

d6571d/bf1cc9/0fc7a1/faed36复读1—3节51小节，修3.9误差相等措辞，公式/数值不改；其余4—8与六答案的整章连续审阅待。d91595只关闭本预览浏览器/Node30796，ccdc33主动停止exit1不记故障。090ca2 PRIVATE，无新论文/Datawhale信用/代理/模型/云费。接收latent-image-interactions-acceptance-v1.json；下一步第4节起整章复读、正式页/related/构建/整页搜索书签进度手机验收。全书范围及Goal active保持。
'''
p=ROOT/'research/implementation-log.md';p.write_bytes(p.read_bytes()+('\n\n'+summary).encode('utf-8'))
p=ROOT/'research/curriculum-multimodal.md';b=p.read_bytes();anchor='> 2026-10-18 1613第八节/六答案：'.encode('utf-8');assert b.count(anchor)==1
prefix='> 2026-10-18 1613交互：六解析组件完成，Node11组/控件30项/最终布局4项与补核4项通过，最终15图已审；现有站点构建通过。前三节51小节已作者复读，仅修3.9一句措辞；从第4节继续全章审阅，再正式接入与整页验收。见latent-image-interactions-acceptance-v1.json，正式计数未增。\n>\n'.encode('utf-8')
p.write_bytes(b.replace(anchor,prefix+anchor,1))
p=ROOT/'research/reading/multimodal-latent-image-intake-v1.md';s=p.read_bytes().decode('utf-8')
latest='最新状态（2026-10-18，父7560d2ad）：六类解析交互已插入候选并通过独立本地控件/键盘/窄屏/明暗图审与现有站点兼容构建；Node11组、控件30项、布局4项/补核4项，最终15图已逐张审。候选189697B/SHA0b7b9a211417141cea67999702bf7b407c52c4447e897a5cd327714048e61ac2，严格768公式/154显示式。前三节51小节已作者复读，修3.9措辞而公式数值不变；从第4节继续全章复读，再正式1613/整页验收。见`../latent-image-interactions-acceptance-v1.json`。Goal active。'
s,n=re.subn(r'^最新状态[^\n]+',latest,s,count=1,flags=re.M);assert n==1
s=s.replace('交互/全章验收仍待','六交互局部已验收，整章验收仍待',1)
s=s.replace('现未实现组件。','六组件已实现并通过独立本地预览，正式整页验收仍待。',1)
s=s.split('## 下一步的明确顺序',1)[0]+'''## 下一步的明确顺序

1. 六类解析交互和前三节作者复读已完成，B/C/D原方案与未执行状态保持；不重做交互或扩大来源审计。
2. 从第4节继续作者全章复读，随后复核六答案与整体衔接。前三节范围见author-review-part1-v1.json，除发生新改动无需重复计阅读。
3. 正式1613及related接入、严格公式/链接、全站构建和本地整页验收：六交互、六答案、公式、搜索/导航/收藏/阅读恢复/手机；已有局部组件报告不能替代整页结果。
4. 每批持续私有commit/push，继续剩余多模态/17编/家族/论文博客/Datawhale阅读，全书验收后公开仓库与Pages，Goal active。
'''
p.write_bytes(s.encode('utf-8'))
p=ROOT/LAB/'README.md';s=p.read_bytes().decode('utf-8')
a='A读者入口、第8节与六份完整答案现已写成；接下来完成交互、全章复读和正式章节验收。'
assert s.count(a)==1
s=s.replace(a,'A读者入口、八节与六答案已写成，六类解析交互通过独立本地检查。前三节已复读，接着从第4节完成全章审阅与正式整页验收；组件图表仅显示解析算例，不是模型结果。',1);p.write_bytes(s.encode('utf-8'))
top=f'''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，1613六交互已验收）**：Goal active。父7560d2adb4365d4f5176963469d9a53977e48973，86c9e5洁净，上一第8节/六答案轮为progress。接收research/latent-image-interactions-acceptance-v1.json。整书未完成/未公开。
>
> **下一步从第4节继续全章复读**：1—3节51小节已复读，范围见reading/multimodal-latent-image-author-review-part1-v1.json；第4—8节、六答案的连续整章审阅和整体衔接仍待。然后正式1613与related接入、严格公式/链接、全站构建、本地整页公式/六交互/六答案/搜索/收藏/阅读恢复/手机验收。不要再制作已完成交互、重研B/C/D或重跑旧实验。完整模型按用户要求交付实验设计，不默认训练/下载权重/租GPU。
>
> 候选research/reading/multimodal-latent-image-course-candidate.md：8节141主小节+6答案+6交互，189697B/SHA0b7b9a211417141cea67999702bf7b407c52c4447e897a5cd327714048e61ac2。a02e86最终SFC/严格静态768公式/154显示/11表/38来源。六插入在1.2/1.5/3.9/4.12/5.10/8.17末尾；除维护注记与3.9一句修正，旧正文保持。3.9“两个误差之间并不偶然相等”改为“这两个误差并不相等，但有确定的比例关系。先看向量误差”，公式数值不改。
>
> LatentImageLab.vue26986B/SHA4f6a1bac17aa016c84ffc4473c66ea2330f151fe4f92d6bb02ed71f9cdded941；utils/latent-image.mjs为纯解析，数据只导出四来源身份与B五参数。100d6a首轮Node11组通过，旧A121/材料11/B18/C修正15/D23均未重跑。4d2dd1控件30项含六JSON真剪贴板；d1a0b4四补核，24e8f5四最终布局/键盘通过。深灰字对比已修，浅色小蓝字5.37；全部mask输出未定义，坏G24累积不取整，成本实测保持null。
>
> output/playwright/latent1613保留32PNG，实际审31、最终采用15；初favicon404、首次End不横滚失败、v2/最终记录均保留，方向键实际三表横移。全组件截图用同宽高视口且仅隐藏fixture导航，另保留真实390×844视口。初构建379.92秒，最终{final['seconds']:.2f}秒exit0，现有237内容+7导航，chunk提示保持，正式1613尚无。d91595关闭浏览器latent1613/核命令停Node30796，ccdc33exit1为主动停止；没有后台预览。
>
> 作者复读d6571d第1节、bf1cc9/0fc7a1第2节、faed36第3节，未称全章/独立审阅。无新上游/论文/Datawhale信用。1503—1514独立审阅11发现已关闭，不重派、不扩16xx授权。
>
> Lab109 B163/C35/D250全not_started/actual_results=null，完整执行器未实现。D53配置、21个B别名执行一次；222000完整登记更新含B99000、新增123000，诊断12584均预算。C资源定义closed而runtimefalse，旧c-bindings.pending历史不改；C浮点初失败/获取422保留。原创384图216/72/96，缓存CPU FP32/batch1/KL存μℓ再抽，训练global24；C推理50k/13000规范批，数组预算52019200000B、空间预留58294861824B均非实测。
>
> 新B/C指标环境按ENVIRONMENT_ADDENDUM用Python3.12系列/NumPy1.26.4，实际patch/wheel待门槛；旧3.13.7有限报告保持，C历史3.8.5/Torch1.7未验证。cin256-v2 f4/64²3/VQ8192×3/context512/classes1001，权重只HEAD1827378153B、正文0/SHA未知，无真实图集/特征器权重。Lab108 B60/C28/D102未启动/runtimefalse，旧Gloo失败与1612网页证据保持。
>
> 090ca2核PRIVATE，持续私有commit/push。17方向、模型家族、原文带读、真实Datawhale逐篇阅读与完整首版公开目标保持；验收前不公开仓库/Pages。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2不变。

'''
(ROOT/'HANDOFF.md').write_bytes(top.encode('utf-8')+marker+suffix)
new={'docs/.vitepress/theme/components/LatentImageLab.vue','docs/.vitepress/theme/utils/latent-image.mjs',
     'docs/.vitepress/theme/data/latent-image-examples.json','tests/latent-image.test.mjs',
     'research/export-latent-image-interactions-v1.py','research/check-latent-image-interactions-v1.mjs',
     'research/check-latent-image-interactions-v2.mjs','research/latent-image-interactions-static-v1.json',
     'research/latent-image-interactions-static-v2.json','research/latent-image-interactions-numeric-v1.json',
     'research/latent-image-local-preview-v1.json',NOTE,LEDGER,'research/accept-latent-image-interactions-v1.py'}
new|={p.relative_to(ROOT).as_posix() for p in (ROOT/OUTPUT).iterdir() if p.is_file()}
files=sorted(mutable|new)
dump(OUT,dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',previous_goal_turn_classification='progress',
    scope='Six isolated analytic interactions and author reread sections1-3; formal1613 and whole-book acceptance pending',
    candidate=ident(CANDIDATE),component=static['component'],static=ident('research/latent-image-interactions-static-v2.json'),
    numeric=ident('research/latent-image-interactions-numeric-v1.json'),numeric_tool='100d6a',
    controls=ident(OUTPUT+'controls.json'),visual=ident(OUTPUT+'visual-final.json'),details=ident(OUTPUT+'final-details.json'),
    browser_tools=['4d2dd1','e66539','5c0edd','d1a0b4','24e8f5'],build_initial=ident(OUTPUT+'build-v1.json'),build_final=ident(OUTPUT+'build-final.json'),
    final_screenshots=[ident(OUTPUT+p) for p in visual['screenshots']],screenshots_created=32,screenshots_human_viewed=31,
    final_screenshots_human_viewed=15,author_review=ident(LEDGER),whole_chapter_read=False,independent_review=False,
    cleanup=ident(OUTPUT+'cleanup.json'),private_repo_tool='090ca2',prior_labs_rerun=False,model_or_GPU_run=False,
    new_source_reading=False,new_datawhale_credit=False,public_release=False,formal_page_absent=True,
    pending=['reread sections4-8 and six answers as a whole chapter','formal1613 and whole-page acceptance','remaining full book and final public launch'],
    handoff_history=dict(bytes=len(suffix),sha256=hashlib.sha256(suffix).hexdigest()),
    prior_bound_files_preserved=list(preserved.values()),files=[ident(p) for p in files],
    staged_validation=dict(expected_files_with_receipt=len(files)+1,require_index_exact_bytes=True)))
print(json.dumps(dict(receipt=ident(OUT),preserved=len(preserved),files_with_receipt=len(files)+1)))
