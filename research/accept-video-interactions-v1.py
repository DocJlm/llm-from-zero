"""Bind actual local UI evidence; never runs a lab or declares the full book done."""
from pathlib import Path
import datetime
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]

def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))

def identity(path):
    p = ROOT / path
    b = p.read_bytes()
    return {'path': path, 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}

def verify(record):
    assert identity(record['path']) == record, record['path']

def append(path, text):
    p = ROOT / path
    p.write_bytes(p.read_bytes() + ('\n\n' + text.strip() + '\n').encode('utf-8'))

out = ROOT / 'research/video-integration-acceptance-v1.json'
assert not out.exists()
parent = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
assert parent == 'cd3d19723523de7d353f7daa96fa45ea6d9cfea4'
prior = read('research/video-whole-chapter-acceptance-v1.json')
preserved = prior['preserved_prior_bound_files'] + prior['standalone_drafts_unchanged'] + [prior['formal1610_unchanged']]
for item in preserved:
    verify(item)
export = read('research/video-interaction-source-v1.json')
for item in export['sources'] + [export['output'], export['script']]:
    verify(item)
static = read('research/video-static-formal-v2.json')
verify(static['candidate'])
verify(static['component'])
pre = read('research/video-interaction-prebrowser-v1.json')
for item in pre['files']:
    if item['path'] not in ['docs/.vitepress/theme/components/VideoTimeLab.vue']:
        verify(item)

qa = {}
for name in ['controls1', 'controls2', 'controls3', 'visual', 'reading-final', 'search-final', 'search-body-final']:
    path = 'output/playwright/video1611/' + name + '.json'
    result = read(path)
    assert result['passed'] and all(not v for v in result['diagnostics'].values()), name
    qa[name] = {'record': identity(path), 'checks': len(result['checks']), 'passed': True}
partial_training = read('output/playwright/video1611/controls3-attempt1.json')
assert not partial_training['passed'] and partial_training['error'] == 'Error: clipboard complete sampling'
assert len(partial_training['checks']) == 4
assert read('output/playwright/video1611/clipboard-newline.json')['normalizedEqual']
build_text = (ROOT / 'output/playwright/video1611/build-final.log').read_text(encoding='utf-8')
assert 'build complete in 148.64s.' in build_text
assert '236 articles, 7 navigation pages' in build_text

candidate_path = 'research/reading/multimodal-video-course-candidate.md'
p = ROOT / candidate_path
candidate_before = identity(candidate_path)
s = p.read_bytes().decode('utf-8')
note = '> 制作状态：本候选已接入正式1611与七个交互，并完成作者本地网站验收，见research/video-integration-acceptance-v1.json。A/B/C1/C2/C3沿用各自有限运行与原失败，D完整114作业设计保持未执行；这不是完整模型训练、独立代理复核或全书公开验收。'
s, n = re.subn(r'^> 制作状态：[^\r\n]*', note, s, count=1, flags=re.M)
assert n == 1
p.write_bytes(s.encode('utf-8'))
formal = re.sub(r'^> 制作状态：[^\r\n]*\r?\n\r?\n', '', s, count=1, flags=re.M).encode('utf-8')
assert formal == (ROOT / static['candidate']['path']).read_bytes()

readme = ROOT / 'labs/107-video-time-evidence/README.md'
readme_before = identity('labs/107-video-time-evidence/README.md')
r = readme.read_bytes().decode('utf-8')
old = '交互、正式1611及网站验收继续。'
assert r.count(old) == 1
r = r.replace(old, '七个交互与[正式1611](../../docs/zh-cn/course/16-multimodal/video-time-evidence.md)已接入并通过作者本地网站验收；最新记录为[video-integration-acceptance-v1.json](../../research/video-integration-acceptance-v1.json)。')
old = '当前还没有正式1611或视频交互组件的浏览器验收。'
assert r.count(old) == 1
r = r.replace(old, '正式1611与七交互已完成构建、宽/窄屏、搜索、收藏及阅读位置恢复检查；本目录旧实验结果未改。')
readme.write_bytes(r.encode('utf-8'))

curr = ROOT / 'research/curriculum-multimodal.md'
c = curr.read_bytes().decode('utf-8')
new = '> 2026-10-17最新执行定位：1601—1611已正式接入。1611《视频里的先后关系怎样保留》八节98主小节、六完整答案、七交互与Lab107完整CPU至多GPU设计已交付，作者本地网站验收见video-integration-acceptance-v1.json。236内容+7导航是当前接入量，不是整书完成量。A/B/C1/C2/C3沿用有限实跑与原失败，D114作业保持未执行；不默认下载权重/租GPU/跑全训练。下一单元按已批准知识依赖进入连续图像扩散，拟1612，再潜空间/流匹配、图像视频生成、统一多模态与综合证据任务。以下v1编号与起步状态为历史设计，范围保留并顺延；现有16编之外的新代理仍未授权。'
c, n = re.subn(r'^> 2026-10-17执行定位：[^\r\n]*', new, c, count=1, flags=re.M)
assert n == 1
curr.write_bytes(c.encode('utf-8'))

summary = '''## 2026-10-17：视频1611、七交互与本地网站验收

父cd3d19723523de7d353f7daa96fa45ea6d9cfea4。原创VideoTimeLab七模式接入3.7/4.4/5.28/6.2/7.5/7.10/8.9；10个固定资料只读导出，不重新跑旧Lab。476204首次JavaScript有限验证41/41（包括14个A参照、超2^53整数、空/缺口/未知时长、时钟、排列、预算、完整分母、区间/NMS及625种梯度计数）。cfa9ab确认除七组件外审校正文逐字不变，b0423a正式页只去维护注；正式166378B/SHAbf4875fcbb63031c62f9db364af27d7594429f688315e01d73b701196def8de2。

第一次构建249113成功185.50秒，图审后只澄清组件标题与“梯度和乘R/N”，d1ec9d最终严格静态v2仍291公式73显示/22表/7代码/32来源/八内链/六答案，组件解析无误；2f6355最终构建148.64秒，236内容+7导航，保留已有500kB chunk提示。没有重跑旧模型/媒体/指标/训练或产生云费。

浏览器62ee2e控件1为20项，5cbc76控件2为22项；e5b437先四训练状态已过，后剪贴板原字符串比较失败。6444ff实核仅Windows LF→CRLF；98bb42按换行归一后七完整JSON复制及六答案/状态复位9项通过。1e59d8最初getByLabel定位超时，保留原脚本/报告，按实际role定位后通过。4437a9最初把scrollWidth===innerWidth作为要求误判（实际1425<1440，有15px滚动条），13aa21实核没有溢出；94bcd8修为不大于视口后宽/窄屏、291公式/73显示、唯一ID、34处超宽内容真实键盘横移、深色与减动画共37项通过。

07845c最终8项：两处最终文案、1440×1000/390×844布局、22px字号、收藏刷新、20000px阅读位置恢复、进度按钮键盘回顶、1610往返、受控剪贴板拒绝的手动记录回退。2fbe65标题搜索有效，但图审发现正文搜索截图仍是旧标题16结果；不能将该项当新查询完成。5ac48a另等705600的结果缩至唯一6.1命中，实际点击回正文134px锚点，修正版两项与截图保留。全程页面错误/警告/失败请求均0。31截图中作者实际亲看20张（含发现旧搜索列表那张），精确清单及文件SHA见接收记录。

新论文/Datawhale全文0、新代理0、公开部署0。此前86个直接绑定文件核验不变；Lab106全目录与Lab107除README状态之外Git字节无差异。D114作业仍not_started/actual_results=null，既有失败保持。下一主线进入拟1612连续图像扩散的一手资料/推导/原创小实验设计，随后潜空间/流匹配、图像视频生成、统一多模态与综合项目；第17编、家族、原文带读、相关Datawhale阅读与全书公开验收不缩减。持续私有commit/push，Goal active。
'''
append('research/implementation-log.md', summary)
append('research/reading/multimodal-video-intake-design-v1.md', summary)

review = '''# 视频1611交互与本地页面审阅

本记录是作者审阅与限定本地验收，不是新子代理独立报告或全书完成。

七交互计算使用精确有理数/BigInt，展示的小数不用于判断相等或容差。SVG蓝卡/灯是作者时间表的示意；布局/预算/给定梯度均不执行模型。旧解析器一栏只重放九个已保存字符串观察，未收录时留未知。

审校过的八节98主小节与六答不改，只插七个组件；正式页只移除制作注记。组件最终两处文案明确“分别归零”和“梯度和乘R/N”。读者正文没有本机硬件信息或伪造训练结果。

宽/窄屏截图中标题、输入、统计与说明可读；手机上三列控制和统计转为纵排，模型格子保持4×6的实际几何，长表与胶片横滚。深色仍有描边、数字和斜线区分；数学291处/73显示式尺寸为正。实际键盘横移34处超宽内容，六题答案打开，七份JSON复制完整（仅Windows换行差异）。浮动阅读进度沿用站点组件。

实际图审20张的文件名由接收JSON单列，未把仅截取的其余11张称为亲看。初搜索正文截图暴露异步旧列表：早先等待条件也能被标题搜索旧结果满足，故保留其“passed”原报告但降为仅标题/导航证据；补充search-body-final.json等待唯一正文命中才计通过。其余定位、换行及视口断言的初次失败均保留，未修改页面来迎合错误检查。

最终新构建与阅读设置/收藏/位置恢复/导航/搜索通过，没有页面错误、控制台警告或失败请求。构建有既存大chunk提示；未隐去或调高警告阈值。GPU峰值、完整模型语义质量、全部训练作业不在这些浏览器证据内。

来源阅读与模型有限实验范围沿全章审校、A/B/C1/C2/C3及D各自台账，未以这次交互新增任何论文或Datawhale“通读”。
'''
(ROOT / 'research/reading/multimodal-video-browser-review-v1.md').write_text(review, encoding='utf-8')

handoff = ROOT / 'HANDOFF.md'
hb = handoff.read_bytes()
marker = '下方保留历史迁移记录。'.encode('utf-8')
marker_at = hb.index(marker)
suffix = hb[marker_at + len(marker):]
assert len(suffix) == 12558 and hashlib.sha256(suffix).hexdigest() == '1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
top = '''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-17，视频1611与七交互验收）**：Goal active。父cd3d19723523de7d353f7daa96fa45ea6d9cfea4。正式1611已接入：docs/zh-cn/course/16-multimodal/video-time-evidence.md，166378B/SHAbf4875fcbb63031c62f9db364af27d7594429f688315e01d73b701196def8de2。八节98主小节+六完整答案、七Vue交互、32来源；236内容+7导航不等全书完成。
>
> **下一步**先读research/video-integration-acceptance-v1.json及reading/multimodal-video-browser-review-v1.md，再依research/curriculum-multimodal.md进入拟1612连续图像扩散。先核已有资料阅读范围、选定正式原文与采用实现，完成推导/原创一二维小例子/CPU至多GPU完整实验设计，再正文与交互；不要将旧摘要/入口阅读算全文。潜空间/流匹配、图像视频生成、统一多模态、综合证据任务、17编、家族与带读/真实Datawhale阅读/全书公开验收范围全部保留。
>
> 本批476204有限JS41/41；cfa9ab插组件前后旧审校正文不变。正式静态最终v2通过291公式73显示/22表/7代码/八内链/六答案，组件41703B/SHAb1c9f3133204f0d7ad45ce5bee538a4a63f77785b8e5d341d57284c2dac588ea。原始计算/数据/测试在图审后未变，只澄清组件两处文字。2f6355最终构建148.64秒，保留既有500kB提示。
>
> 七控件、完整JSON复制、六答案、1440×1000/390×844、34处键盘横移、深色/减动画、22px字号、收藏刷新、20000px阅读恢复、1610往返、复制拒绝回退已验。标题搜索过；早先正文搜索曾误等到旧16结果，5ac48a改等705600唯一6.1结果并点击核134px锚点，原报告/截图保留。作者亲看20/31截图，清单见验收记录，不声称全31亲看。页面错误/警告/失败请求为0。浏览器video1611与4181预览已关闭。
>
> 不重跑A/B/C1/C2/C3或旧语音/Video-MME/TALL/DrVideo预算。旧失败与原件保持；D完整设计114作业仍not_started/actual_results=null，默认不跑全训练/下载权重/租云GPU。Qwen报告仍20/42页，余22页采用相关结论或完整带读时再补。Lab107 README只更新接入状态，候选只更新制作注；正式1610字节不变。
>
> 本批新全文/新代理/公开部署均0。1503–1514旧授权不外推新16编代理。HANDOFF历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持；上游快照/依赖/凭据/权重不提交。成果持续私有commit/push；完整首版全部验收后才公开仓库和Pages，Goal保持active。

'''
handoff.write_bytes(top.encode('utf-8') + marker + suffix)

lab_diff = subprocess.check_output(['git', 'diff', '--name-only', 'HEAD', '--', 'labs/106-speech-generation', 'labs/107-video-time-evidence'], cwd=ROOT, text=True).splitlines()
assert lab_diff == ['labs/107-video-time-evidence/README.md'], lab_diff
viewed = ['desktop-sampling','desktop-layout','desktop-metrics','mobile-sampling',
          'desktop-alignment','desktop-budget','mobile-layout','mobile-denominator','mobile-training-bottom','dark-layout',
          'final-desktop-alignment','final-mobile-alignment','final-mobile-training','final-search-body','final-search-anchor',
          'final-search-body-v2','final-search-anchor-v2','final-desktop-training','mobile-budget','mobile-metrics']
screenshots = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / 'output/playwright/video1611').glob('*.png'))
assert len(screenshots) == 31 and len(set(viewed)) == 20
changed = [
    'HANDOFF.md', 'docs/.vitepress/theme/data/catalog.json', 'docs/.vitepress/theme/index.js',
    'docs/.vitepress/theme/components/VideoTimeLab.vue', 'docs/.vitepress/theme/data/video-time-examples.json',
    'docs/.vitepress/theme/utils/video-time.mjs', static['candidate']['path'],
    'labs/107-video-time-evidence/README.md', 'research/curriculum-multimodal.md', 'research/implementation-log.md',
    candidate_path, 'research/reading/multimodal-video-intake-design-v1.md', 'research/reading/multimodal-video-browser-review-v1.md',
    'research/check-video-formal-static-v1.mjs', 'research/integrate-video-interactions-v1.py',
    'research/video-candidate-static-v19.json', 'research/video-interaction-prebrowser-v1.json',
    'research/video-interaction-source-v1.json', 'research/video-static-formal-v1.json', 'research/video-static-formal-v2.json',
    'scripts/build-video-time-examples.py', 'tests/video-time.test.mjs', 'research/accept-video-interactions-v1.py']
changed += sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / 'output/playwright/video1611').iterdir() if p.is_file())
receipt = {
    'scope': 'Formal1611, seven authored interactions and local author website acceptance; not independent subagent, model/full-training or whole-book/public acceptance',
    'created_at': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'parent': parent, 'goal_status': 'active', 'published': False,
    'private_repository_evidence': '746813 PRIVATE/main', 'formal': identity(static['candidate']['path']),
    'candidate': identity(candidate_path), 'candidate_before_status_note_only': candidate_before,
    'formal_equals_candidate_without_maintenance_note': True,
    'readme_before_status_only_update': readme_before, 'prior_lab_diff_only': lab_diff,
    'static': static, 'unit_tests': pre['unit_tests'],
    'build': {'first_seconds': 185.50, 'first_exit0_tool': '249113', 'final_seconds': 148.64, 'final_exit0_tool': '2f6355',
              'final_log': identity('output/playwright/video1611/build-final.log'), 'warning': 'Existing minified chunks exceed500kB; no warning limit suppression'},
    'browser_reports': qa,
    'training_partial_passes_preserved': {'record': identity('output/playwright/video1611/controls3-attempt1.json'), 'first_four_checks_passed': True, 'later_clipboard_assertion_not_counted_as_passed': True},
    'search_evidence_correction': 'search-final proves title query and navigation only; its body-query wait was also satisfied by old title results. search-body-final is the accepted new-query result/anchor proof.',
    'browser_initial_failures_preserved': ['controls1-attempt1: getByLabel locator mismatch', 'controls3-attempt1: Windows CRLF clipboard comparison', 'visual-attempt1: scrollbar width incorrectly required equal viewport'],
    'screenshots': [identity(p) for p in screenshots],
    'screenshots_actually_viewed': ['output/playwright/video1611/' + p + '.png' for p in viewed],
    'keyboard_horizontal_contents': 34, 'wide_viewport': [1440,1000], 'narrow_viewport': [390,844],
    'browser_diagnostics': {'page_errors': [], 'console_warnings': [], 'failed_requests': []},
    'browser_closed_tool': '746813', 'preview_stopped_tool': '2ce624; 1fb6f7 no4181 listener',
    'preserved_prior_bound_files': preserved, 'preserved_source_export_files': export['sources'],
    'formal1610_unchanged': prior['formal1610_unchanged'], 'D_actual_jobs_not_started': 114,
    'new_paper_or_Datawhale_full_readings': 0, 'new_agents': 0, 'new_models_weights_media_training_GPU_cloud_spending': False,
    'handoff_history': {'bytes':len(suffix), 'sha256':hashlib.sha256(suffix).hexdigest()},
    'next': ['1612 continuous image diffusion primary source intake, derivations, authored small examples and complete experiment design',
             'Continue latent/flow, image-video generation, unified multimodal and evidence project scope',
             'Preserve full part17/families/guided readings/Datawhale/fullbook/public-site requirements'],
    'files': [identity(p) for p in changed],
    'staged_validation': {'expected_files_with_receipt': len(changed)+1, 'require_index_exact_bytes': True,
                          'exclude_upstream_cache_dependencies_credentials': True}}
out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'formal':receipt['formal'],'browser_report_counts':{k:v['checks'] for k,v in qa.items()},
                  'preserved':len(preserved),'screenshots':len(screenshots),'viewed':len(viewed),'stage_files':len(changed)+1}, ensure_ascii=False))
