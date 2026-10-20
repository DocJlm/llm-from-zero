"""Bind the current formal deliverables to bounded evidence and update handoff."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/research-reporting-formal-v1'
UI=ROOT/'output/playwright/reporting1710-formal'
LAB=ROOT/'labs/124-research-reporting'
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,x):
    with p.open('x',encoding='utf-8',newline='\n') as f:f.write(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def identity(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':sha(b)}
assert not (OUT/'maintenance-invariants.json').exists()
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
assert head=='8e6ccef3ca7e93fd0a651ad74c032511880f1d8c'
phases=['initialize','claims','denominators','mobile','reading','search','downloads','local-changes','settled-shots']
for name in phases:
    r=read(UI/(name+'.json'));assert r['exit_code']==0 and r['result']['passed']
    diagnostics=r['result']['diagnostics']
    assert not diagnostics['errors'] and not diagnostics['failed'] and not diagnostics['badResponses']
    assert all('inter-roman-latin.Di8DUHzh.woff2' in w and 'preloaded' in w for w in diagnostics['warnings'])
assert len(read(UI/'local-changes.json')['result']['changed'])==4
closed=read(OUT/'runtime-closed.json');assert closed['PreviewStopped'] and not closed['Listening'] and closed['NamedBrowserClosed']=='reporting1710formal'
build=read(ROOT/'research/research-reporting-build-v1/report.json');assert len(build)==2 and all(x['exit_code']==0 for x in build)
assert '# pass 233' in (ROOT/'research/research-reporting-build-v1/tests.stdout').read_text('utf-8')
static=read(ROOT/'research/research-reporting-formal-static-v1.json');assert static['passed']
for row in static['pages']:assert sha((ROOT/row['path']).read_bytes())==row['sha256']
package=read(ROOT/'research/research-reporting-package-v1/validation.json');assert package['passed'] and package['members']==37 and package['temporary_directory_removed']
assert package['archive_sha256']==sha((ROOT/'docs/public/labs/124-research-reporting/research-reporting-v1.zip').read_bytes())
for a in read(OUT/'downloads.json'):
    assert sha((ROOT/('docs/public'+a['site'])).read_bytes())==a['sha256']
    assert sha((ROOT/'docs/.vitepress/dist'/a['site'].lstrip('/')).read_bytes())==a['sha256']
for row in read(LAB/'source-lock-v1.json')['files']:
    data=(LAB/row['path']).read_bytes();assert len(data)==row['bytes'] and sha(data)==row['sha256']
    assert data==(ROOT/row['original']).read_bytes()
    assert data==subprocess.check_output(['git','show',head+':'+row['original']],cwd=ROOT)
for row in read(LAB/'companion-lock-v1.json')['files']:
    assert (LAB/row['path']).read_bytes()==(ROOT/row['original']).read_bytes()
    assert sha((LAB/row['path']).read_bytes())==row['sha256']
inspected=['course-desktop.png','claims-desktop.png','denominators-desktop.png','mobile-390-claim.png',
           'mobile-320-review.png','mobile-320-denominators.png','mobile-large-reading.png','final-lab-desktop.png',
           'final-lab-mobile.png','settled-claim-c12.png','settled-pairs-gains.png','settled-formula.png','final-search-body.png']
write(OUT/'visual-review.json',{'inspected':[identity(UI/n) for n in inspected],'count':len(inspected),
      'scope':'13 representative final native screenshots, not every screenshot/state',
      'observations':['numeric and separate author judgments readable','390 light and 320 dark readable without whole-page horizontal overflow',
                      'denominator changes retain local losses and gains','22px reading, formula, course/lab and search inspected'],
      'also_viewed_not_final':['claim-c12-keyboard.png','formula-desktop.png','denominators-pairs.png'],
      'capture_issue':'oversized node screenshots included fixed navigation; settled viewport captures retained separately'})
write(OUT/'final-deliverable-identities.json',{'scope':'current source identities after successful source/static/build/browser checks; not a pre-build freeze',
      'files':[identity(ROOT/n) for n in ['docs/.vitepress/theme/components/ResearchReportingLab.vue',
        'docs/.vitepress/theme/utils/research-reporting.mjs','docs/.vitepress/theme/data/research-reporting-examples.json',
        'tests/research-reporting.test.mjs','docs/zh-cn/course/17-independent-research/writing-research-reports.md',
        'docs/zh-cn/labs/research-reporting.md','docs/.vitepress/theme/data/catalog.json']]})
paths=[ROOT/'HANDOFF.md',ROOT/'research/curriculum-independent-research.md',ROOT/'research/implementation-log.md']
before={p:p.read_bytes() for p in paths}
for p,b in before.items():assert b==(OUT/'maintenance-before'/p.name).read_bytes()
marker='下方保留历史迁移记录。'.encode();history=before[paths[0]].split(marker,1)[1]
assert len(history)==12558 and sha(history)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
handoff='''

> **最新续作定位（1710与Lab124正式接入）**：2026-10-21，Goal active，父8e6ccef3。1710八节六答案/6公式、七节Lab124、13主张和9分母组合互动、37成员读者包完成本批验收；正式266内容+7导航。见reading/research-reporting-formal-v1.md及research-reporting-formal-acceptance-v1.json。直接第17编其余全文/跨编综合审查，再其余全目标，不重跑旧模型矩阵。
>
> **实际检查**：新增6 Node合233通过，唯一build成功303.812608秒；37成员163843B包，30相对Markdown链接/仓库外2CLI/原件不变通过。六HTTP下载200/字节SHA一致，最终ZIP SHA c39b7f86c9570ba36701aa63b4060c6b3385634f9656dbea75a787c441f16932。13句状态/讲评/键盘C06→C12、9分区口径、4局部变化、390浅320深、六答案/22px/6000书签恢复/收藏阅读库/回顶/搜索锚点/目录前后页均核。13代表最终PNG实看。
>
> **证据边界**：原9份510939B及CLI不改，另7份83412B原字节文档补历史报告相对链接；包不是前三Lab全部运行依赖或离线整站。denominators首QA已数4变化但嵌套locator文字取空，local-changes另核4条实际li与方向，原记录保留。过长元素截图带固定导航/首次公式目录未稳定，另稳定视口重拍，未改应用。无页面错误/失败请求/HTTP错误；末阶段累计7次同一Inter预加载警告，构建大chunk仍待全书性能总审，不能称零警告。
>
> **下一步范围**：第17编各页剩余正文/公式/题解/原实验采用结论、跨编一致性和许可来源逐项核。上一批只有9课指定段复读，本批站点验收不算全文终审。之后模型家族、原文带读、Datawhale逐篇真实通读、全书最新事实/许可/交互/公开首版继续。正式首版前仍私有，不建公开半成品。可选完整GPU研究与必需完整设计分清，不为凑绿灯默认下权重或租卡。
>
> **运行已收尾**：专用reporting1710formal浏览器已关；预览30364创建UTC ticks核对后停止，4198无监听；build正常结束，无待poll。本批0模型/处理器/分词/ASR/训练/GPU/新原文全文信用/新代理/依赖安装/云费。B音频沿用用户整片听核，TTS再分发/词窗等旧总审项保留。首LF/12558B历史/课程前置/日志append保持；Git空白检查以cr-at-eol识别原CRLF，持续私有commit/push。
>

'''.encode()
first,rest=before[paths[0]].split(b'\n',1);paths[0].write_bytes(first+b'\n'+handoff+rest)
curriculum='''

> **1710正式交付**：2026-10-21，父8e6ccef3。八节六答案/6公式、七节Lab、两个真实记录互动、37成员报告复查包完成本批验收；233 Node/build303.812608秒、仓库外2CLI/30相对链接、13句/9口径/4局部/移动深浅阅读搜索与六HTTP下载通过，13最终代表图实看。原9来源不改，7伴随文档不等于原Lab全部依赖。见reading/research-reporting-formal-v1.md。正式266+7；直接第17编剩余全正文/跨编综合审查，再家族/原文/Datawhale/全书公开，Goal active。Inter预加载和大chunk仍待总审，0新模型。

'''.encode()
first,rest=before[paths[1]].split(b'\n',1);paths[1].write_bytes(first+b'\n'+curriculum+rest)
log='''

## 2026-10-21 — 1710研究报告与Lab124正式接入

父8e6ccef3，Goal active。cceb31将八节六答案稿接正式课，增七节Lab、5课回链/两目录/README/自动目录，正式266+7。两个异步Vue互动按67701B固定证据核13主张与48逐题/9分母视图，作者讲评独立显示，数值不判语义。a739de新增6测试过；原9来源/CLI不改。历史报告相对文档闭包7份83412B原样附于evidence-v1并另锁，明确不包含原模型研究全部依赖。

5c28a6包37成员163843B，SHA c39b7f86c9570ba36701aa63b4060c6b3385634f9656dbea75a787c441f16932；f754ac仓库外37原件/30相对Markdown/正常CLI和覆盖拒绝2进程通过，原件未改临时目录清理，0模型。cc2722静态8/7节6答案6公式6下载/先修related通过；396fc4/014fa6完整233测试/唯一build303.812608秒成功。大chunk提示保留。

浏览器reporting1710formal在专用4198预览：be6b24结构，44f320全13句/讲评/键盘/来源，aff395九口径及18题4变化标记，8172a3为390浅320深控件44px与无横溢，5fa04e六题/22px/书签6000恢复/收藏阅读库/回顶，52d74d标题/无结果/正文§8锚点/目录/前页related，4a3af4六HTTP资产200和SHA及Lab手机页。denominators嵌套locator取文字空数组，d7123b另从标记li核P01/P04丢1和P05/P06增1，并核下一节模型专题往返。未修改应用代码。66fde4稳定视口重拍避免过长元素截图带固定导航，公式等待目录激活；13代表最终PNG实看，3初始截图另保留不当最终。

全阶段页面error/请求失败/HTTP错误0，末阶段7次同一Inter预加载未使用警告，不称零warning。d80253关闭仅本次浏览器，5c69e9核创建ticks后停30364且4198无监听；build已结束无待poll。0新模型/tokenizer/处理器/ASR/训练/GPU/权重/依赖安装/代理/云费/公开部署，无新论文或Datawhale通读信用。第17编剩余全正文和跨编综合审查直接下一步，不能拿上一批指定段+本次站点验收当全编已审。其余家族/原文/Datawhale/全书最新事实许可/公开首版仍在Goal。B听核沿用、TTS词窗/Inter大chunk旧总审项保留。维护首LF/固定历史/课程前置/日志追加核后私有同步。
'''.encode()
paths[2].write_bytes(before[paths[2]]+log)
assert paths[0].read_bytes().split(marker,1)[1]==history
assert paths[1].read_bytes().endswith(before[paths[1]].split(b'\n',1)[1])
assert paths[2].read_bytes().startswith(before[paths[2]])
write(OUT/'maintenance-invariants.json',{'history_bytes':len(history),'history_sha256':sha(history),'first_LF_prepend':True,
      'curriculum_prepend':True,'log_append':True,'before':[{'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':sha(b)} for p,b in before.items()]})
write(ROOT/'research/research-reporting-formal-acceptance-v1.json',{'schema':'research-reporting-formal-acceptance-v1','parent':head,
      'goal_status':'active','entire_goal_complete':False,'formal_content':266,'navigation':7,'sections':8,'answers':6,'lab_sections':7,
      'interactions':2,'claims':13,'denominator_combinations':9,'test_count':233,'build':build,
      'package_members':37,'package_bytes':163843,'package_sha256':package['archive_sha256'],'reader_cli_processes':2,
      'browser_phases':[identity(UI/(n+'.json')) for n in phases],'final_representative_images_viewed':13,
      'browser_warnings':read(UI/'settled-shots.json')['result']['diagnostics']['warnings'],
      'page_errors':0,'failed_requests':0,'http_errors':0,'download_assets':6,'source_files_unchanged':9,
      'companion_docs':7,'new_model_calls':0,'new_training_updates':0,'new_GPU_runs':0,'new_agents':0,
      'new_primary_full_reading_credit':False,'published':False,'runtime_closed':closed,
      'remaining':['part17 remaining full-body technical and cross-part review','model families and primary guided reading',
                   'Datawhale actual per-file reading','global latest fact/license/UX/public first-edition acceptance',
                   'Inter preload/large chunks and prior B audio redistribution/word-window boundaries']})
changed=subprocess.check_output(['git','diff','--name-only','-z'],cwd=ROOT).decode().split('\0')
fresh=subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=ROOT).decode().split('\0')
files=sorted(set(filter(None,changed+fresh)))
prefixes=('docs/','labs/124-research-reporting/','research/research-reporting-',
          'research/prepare-research-reporting-','research/package-research-reporting-','research/check-research-reporting-',
          'research/build-research-reporting-','research/run-research-reporting-','research/finalize-research-reporting-',
          'research/reading/research-reporting-formal-','output/playwright/reporting1710-formal/','tests/research-reporting.')
assert all(p.startswith(prefixes) or p in ['README.md','HANDOFF.md','research/curriculum-independent-research.md','research/implementation-log.md'] for p in files)
write(ROOT/'research/research-reporting-formal-index-v1.json',{'scope':'batch files before index creation; excludes itself','files':[identity(ROOT/p) for p in files]})
print(json.dumps({'batch_files_without_index':len(files),'formal_content':266,'goal':'active','runtime_closed':True}))
