"""Bind completed formal evidence, update handoff without changing historical bytes."""
from pathlib import Path
import json,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'labs/123-assistant-research'))
from common_v1 import LAB,canonical,identity,read,require,sha,write
from batch_common_v1 import load_plan
OUT=ROOT/'research/assistant-research-formal-v1'
UI=ROOT/'output/playwright/assistant1709-formal'
phases=['initialize-v3','selection-final','states-final','mobile-final','reading-race-final','reading-drag-final',
        'reading-final-v2','search','downloads','settled-reading-shots']
for name in phases:
    report=read(UI/(name+'.json'));require(report['passed'] and report['cli_exit_code']==0,'browser phase failed '+name)
    require(all(not value for value in report.get('diagnostics',{}).values()),'browser diagnostics '+name)
require(read(UI/'reading-race-probe.json')['observedReturnsToOldPosition']==3,'original race not recorded')
require(read(UI/'reading-race-final.json')['observedReturnsToOldPosition']==0,'race not fixed')
closed=json.loads((OUT/'runtime-closed.json').read_text(encoding='utf-8-sig'))
require(closed['browserClosed'] and not closed['listening'],'runtime still live')
build=read(ROOT/'research/assistant-research-build-v3/report.json')
require(len(build)==2 and all(r['exit_code']==0 for r in build),'final build failed')
require('# pass 227' in (ROOT/'research/assistant-research-build-v3/tests.stdout').read_text(encoding='utf-8'),'test count')
for e in read(ROOT/'research/assistant-research-build-v3/inputs.json'):
    require(sha((ROOT/e['path']).read_bytes())==e['sha256'],'final build source changed')
# The complete interaction/mobile sweep binds the same component/data as final build-v3.
v2={e['path']:e['sha256'] for e in read(ROOT/'research/assistant-research-build-v2/inputs.json')}
for name in ('components/AssistantResearchLab.vue','utils/assistant-research.mjs','data/assistant-research-examples.json'):
    p='docs/.vitepress/theme/'+name;require(sha((ROOT/p).read_bytes())==v2[p],'interaction source changed after sweep')
package=read(ROOT/'research/assistant-research-package-v2/validation.json')
require(package['passed'] and package['members']==2091 and package['temp_cleanup_verified'],'final package')
require(sha((ROOT/'docs/public/labs/123-assistant-research/assistant-research-v1.zip').read_bytes())==package['archive_sha256'],'final ZIP')
for a in read(OUT/'downloads-v2.json'):
    require(sha((ROOT/('docs/public'+a['site'])).read_bytes())==a['sha256'],'download changed')
    require(sha((ROOT/'docs/.vitepress/dist'/a['site'].lstrip('/')).read_bytes())==a['sha256'],'built download changed')
require(read(ROOT/'research/assistant-research-formal-static-v1.json')['passed'],'formal static')
plan=load_plan(LAB/'research-plan-v4/plan.json')
inspected=['final-course-desktop.png','final-selection-gain-desktop.png','final-selection-unknown-desktop.png',
 'final-states-desktop.png','final-states-failed-desktop.png','final-mobile-390-selection-top.png',
 'final-mobile-320-selection-evidence.png','final-mobile-320-state-empty.png','final-mobile-320-selection-top.png',
 'final-mobile-390-state-empty.png','final-search-body.png','final-lab-desktop.png','final-lab-mobile.png',
 'v3-course-top-settled.png','v3-formula.png','v3-mobile-reading-settled.png']
write(OUT/'visual-review.json',dict(inspected=[identity(UI/name) for name in inspected],count=len(inspected),
      observations=['light/dark text and status distinctions readable after global selector repair',
                    '390/320 controls and stacked evidence readable by scrolling; no whole-page horizontal overflow',
                    'unsupported candidate and original unreviewed note remain separate',
                    'settled course/lab/search/formula/22px preference views inspected'],
      initial_frames_not_final_acceptance=['mobile-390-selection-top.png','mobile-320-selection-evidence.png','v3-mobile-large-reading.png'],
      scope='16 representative final native screenshots, not every recorded screenshot or every state visually inspected'))
paths=[ROOT/'HANDOFF.md',ROOT/'research/curriculum-independent-research.md',ROOT/'research/implementation-log.md']
before={p:p.read_bytes() for p in paths}
for p,raw in before.items():
    dest=OUT/'maintenance-before'/p.name;dest.parent.mkdir(exist_ok=True)
    with dest.open('xb') as f:f.write(raw)
marker='下方保留历史迁移记录。'.encode();history=before[paths[0]].split(marker,1)[1]
require(len(history)==12558 and sha(history)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2','history identity')
handoff="""
> **最新续作定位（1709正式交付）**：2026-10-21，Goal active，父fd9092b8。完整八节六答案课程/七节Lab123、两个真实证据互动、2091成员读者包完成本批验收；正式264内容+7导航。见reading/assistant-research-formal-v1.md、assistant-research-formal-acceptance-v1.json。直接1710研究报告与第17编收束，再其余全目标，不重跑1709原矩阵。
>
> **实际验收**：新增5 Node合全站227通过；最终build-v3成功255.567秒。仓库外新版2091成员/39579954B包，源码/摘要/README相对链接、data-audit和5进程有限保存重开通过；两版检查合10 worker、0模型。浏览器48最终输入/7步进/30筛选/4job、390浅320深、字号/六题/书签/收藏/搜索/锚点/前后页/6下载SHA通过。16代表最终原图实看，未把所有截图都称已审。当前无待poll；仅本任务浏览器/9168预览已关，4198无监听。
>
> **失败与修复留存**：UI第一次误包含3段作者private-control，63/60保护在写出前拒绝，改course+current后仅60公开段。首2089包缺README所链两份Markdown，原ZIP保留后补2091；最终SHA6726fab79ad57686a0f66bbcfbcb73cd93a6f9922748a01462e4f5f304b33c48。暗色全局选择器曾编成仅.dark导致对比不足，改完整后计算色与像素核。阅读旧80ms恢复在回顶后3/3拉回6000，ReadingProgress明确回顶/拖动先取消待恢复；修后3次回顶/1次真实拖动与正常恢复均过。旧源、原失败/截图/三构建均保留。
>
> **下一步**：1710把主张—证据、失败、未知、资源/许可/来源、复现包与后续问题写成可质疑可复查报告，完成第17编综合审查；后续模型家族、原文正式带读、Datawhale真实逐篇、全部互链/事实版本/许可/阅读与最终公开验收仍在Goal。完整首版前仓库保持私有，不建公开半成品站。
>
> **真实边界**：当前runner仍plan-v4/936科学条件，原80源/旧实验不改；无新模型分词/前向/权重/ASR/训练/GPU实验/依赖安装/代理/云费。作者900克不是模型结果；副本/切分/统一吞吐等模型研究仍按指南真实范围。包不含B音频/字体/上游资产，听核沿用不重问，TTS/词窗另核；Inter/大chunk历史性能问题留总审，不能因本次零浏览器错误就宣称全部解决。首LF/12558B历史/课程前置/日志append保持，持续私有同步。
>

""".encode()
first,rest=before[paths[0]].split(b'\n',1);paths[0].write_bytes(first+b'\n'+handoff+rest)
curriculum="""
> **1709正式接入**：2026-10-21，父fd9092b8。八节六答案、七节Lab、两证据互动及2091成员包完成本批验收；227测试/最终build255.567秒/仓库外两CLI与5有限worker/浏览器48+7输入状态、30筛选4job、阅读搜索移动端下载通过，16最终代表图实看。修暗色选择器与书签恢复覆盖显式回顶/拖动race，失败旧源全留。见reading/assistant-research-formal-v1.md，正式264+7。直接1710可审查研究报告与整编收束，其余家族/原文/Datawhale/全书公开目标保持。

""".encode()
first,rest=before[paths[1]].split(b'\n',1);paths[1].write_bytes(first+b'\n'+curriculum+rest)
log="""
## 2026-10-21 — 1709正式课程、真实证据互动、读者包与阅读时序修复

父fd9092b8，Goal active。1709八节六答案、七节Lab123、两异步Vue互动、目录/先修/related/前后页接入，正式264+7。输入互动回放24题两政策/60公开段，任务账保留936全分母与作者控制原候选/评审。8bd854首提取误把current head中的private-control三段纳入，63/60保护写前拒绝，原源留；441849改course集合后396151B JSON，607766五新增Node通过。

c7f5ac首2089包/74b837仓库外清单及两CLI通过，后核README相对文档链接缺页；首ZIP留research，0bd698补课程/Lab到2091成员39579954B。91c1b9新包另验原字节/链接/data-audit/5真实worker，2未审note，0模型；两版合10reader worker，临时目录验证后清理。最终ZIP SHA6726fab79ad57686a0f66bbcfbcb73cd93a6f9922748a01462e4f5f304b33c48。无上游资产/依赖/字体/B WAV或维护交接备份入读者包。

首build227测试/362.229秒通过，补文档后仅ZIP/SHA复制到首dist且留差异。像素发现暗色强调色被组件默认覆盖，24fe0e/e963fd浏览器规则仅.dark，改全局完整后1aac58编译证实；786bb5第二build227/237.220秒，434f81与1881bc核48输入7步进30筛选4job，296409核390浅320深实际色/无横向溢出/控件高度。

eead8c阅读末尾回顶超时，aab999保原输出。8a75e6/1463d3三次真实SPA返回均先smooth0后旧timer auto6000。ReadingProgress回顶和拖动明确取消待恢复，保原组件。082565第三build227/255.567秒；6c11e8原源码/6资产核；79341b三次回顶保持0，fb2992真实拖动新位置/书签一致，296582字号/六题/收藏/恢复/阅读库/键盘路径全过。9e5234标题/无结果/正文搜索锚点/目录/前后页related，36a8a4六HTTP下载/最终ZIP及Lab桌面390/返回课程通过。4cf593稳定布局重拍顶部/公式/22px，避免把侧栏过渡帧当最终图；16最终代表原图实看并列清单。末诊断全0，历史Inter/大chunk仍待全书总审。

7d7298关仅本次命名浏览器；首preview关闭保护发现JSON DateTime与字符串比较不等，845f52确认UTC创建时间完全相同，f541d3按ticks核后关9168/4198监听消失，无待poll。无新模型tokenizer/前向/权重/ASR/训练/GPU实验/依赖安装/代理/费用/公开站；原80源、plan-v4科学条件和旧矩阵不改，B听核不重问。正式记录落盘后私有commit/push。直接1710报告与整编收束，再全部家族/原文/Datawhale/许可事实/全书公开验收，Goal active。
""".encode()
paths[2].write_bytes(before[paths[2]]+log.rstrip(b'\n')+b'\n')
require(paths[0].read_bytes().split(marker,1)[1]==history,'history changed')
require(paths[0].read_bytes().split(b'\n',1)[0]==before[paths[0]].split(b'\n',1)[0],'first LF changed')
require(paths[1].read_bytes().endswith(before[paths[1]].split(b'\n',1)[1]),'curriculum suffix')
require(paths[2].read_bytes().startswith(before[paths[2]]),'log append')
write(OUT/'maintenance-invariants.json',dict(history_bytes=len(history),history_sha256=sha(history),first_LF_prepend=True,
     curriculum_prepend=True,log_append=True,before=[dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=sha(b)) for p,b in before.items()]))
changed={p for p in subprocess.check_output(['git','diff','--name-only','-z'],cwd=ROOT).decode().split('\0') if p}
fresh={p for p in subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=ROOT).decode().split('\0') if p}
require(all(p.startswith(('docs/','labs/123-assistant-research/','research/assistant-research-','research/check-assistant-research-',
        'research/prepare-assistant-research-','research/repack-assistant-documents-','research/run-assistant-research-',
        'research/finalize-assistant-research-','research/reading/assistant-research-formal-',
        'output/playwright/assistant1709-formal/','tests/assistant-research.')) or p in ['README.md','HANDOFF.md','research/curriculum-independent-research.md','research/implementation-log.md'] for p in changed|fresh),'unexpected scope')
require(not any('/1607' in p or p.startswith('.references/') for p in changed|fresh),'old source/upstream scope')
receipt=dict(schema='assistant-research-formal-acceptance-v1',date='2026-10-21',goal_status='active',entire_goal_complete=False,
      parent_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
      formal_content_pages=264,navigation_pages=7,chapter_sections=8,complete_answers=6,lab_sections=7,interactions=2,
      test_count=227,final_build=build,final_build_sources=read(ROOT/'research/assistant-research-build-v3/inputs.json'),
      package_members=2091,package_bytes=39579954,package_sha256=package['archive_sha256'],
      total_reader_workers_across_package_versions=10,final_package_reader_workers=5,final_package_notes=2,
      browser_phases=[identity(UI/(name+'.json')) for name in phases],final_representative_images_viewed=16,
      interaction_inputs=48,keyboard_steps=7,ledger_filters=30,ledger_attempted_jobs=4,
      reading_restore_race_before=3,reading_restore_race_after=0,drag_priority_checked=True,
      download_http_assets=6,current_execution_plan_sha256=plan['plan_sha256'],old80_sources_unchanged=True,
      new_model_tokenization_calls=0,model_forward_calls=0,ASR_calls=0,training_updates=0,GPU_model_runs=0,
      no_upstream_assets_in_reader_package=True,no_publication=True,new_agents_used=False,
      new_paper_or_Datawhale_reading_credit=False,runtime_closed=closed,
      remaining=['1710 and part17 synthesis','model family and primary reading columns','remaining actual Datawhale reading',
                 'global factual/version/license/navigation review and full publication','B audio redistribution/word-window scope','historical Inter preload and large-chunk performance audit'],
      maintenance_invariants=read(OUT/'maintenance-invariants.json'),files=[identity(ROOT/p) for p in sorted(changed|fresh)])
write(ROOT/'research/assistant-research-formal-acceptance-v1.json',receipt)
print(canonical(dict(files=len(receipt['files']),bytes=sum(f['bytes'] for f in receipt['files']),formal_content=264,navigation=7,goal_status='active')).decode())
