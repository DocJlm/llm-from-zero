from pathlib import Path
import hashlib,json,subprocess,zipfile
ROOT=Path(__file__).resolve().parents[1]
PARENT='469f79012a2e37c26e6c022ca0ffcb19c506c2f7'
OUT=ROOT/'research/capability-project-formal-v1'
BROWSER=ROOT/'output/playwright/capability1708-formal'
RECEIPT=ROOT/'research/capability-project-formal-acceptance-v1.json'
assert not RECEIPT.exists()
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT)
def read(p):return json.loads(p.read_bytes())
def write(p,value):
    with p.open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
def entry(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':sha(b)}
assert git('rev-parse','HEAD').decode().strip()==PARENT
phases=['init-final','outcomes-final','retention-final','mobile-final','reading-final','search-final',
        'navigation-final-v2','downloads-final','lazy-final-v2','finish-final']
reports={name:read(BROWSER/(name+'.json')) for name in phases}
assert all(r['passed'] and r['cli_exit_code']==0 for r in reports.values())
assert len(reports['outcomes-final']['checks'])==14 and len(reports['retention-final']['checks'])==144
assert reports['init-final']['counts']['math']==62 and reports['init-final']['counts']['answers']==6
assert all(not values for values in reports['finish-final']['diagnostics'].values())
assert all(r['passed'] for r in reports['downloads-final']['records'])
assert read(BROWSER/'browser-closed.json')['cli_exit_code']==0
assert read(OUT/'runtime-closed.json')['listening'] is False
build=read(ROOT/'research/capability-project-build-v2/report.json')
assert [r['exit_code'] for r in build]==[0,0]
assert '# tests 222' in (ROOT/'research/capability-project-build-v2/tests.stdout').read_text(encoding='utf-8')
build_inputs=read(ROOT/'research/capability-project-build-v2/inputs.json')
assert all(sha((ROOT/r['path']).read_bytes())==r['sha256'] for r in build_inputs)
before_component=(OUT/'component-before-narrow-number.vue').read_bytes()
component=ROOT/'docs/.vitepress/theme/components/CapabilityProjectLab.vue'
assert before_component.replace(b'.cap-answer-status>strong{font-size:27px}',
    b'.cap-answer-status>strong{font-size:clamp(21px,6.9vw,27px)}')==component.read_bytes()
package=read(ROOT/'research/capability-project-package-v1/validation.json')
assert package['passed'] and package['temp_cleanup_verified'] and package['reader']['optimizer_updates']==0
assert package['reader']['generated_attempts']==16 and package['reader']['generated_steps']==614
archive=ROOT/'docs/public/labs/122-capability-project/capability-project-v1.zip'
assert sha(archive.read_bytes())==package['archive_sha256']
with zipfile.ZipFile(archive) as z:
    manifest=json.loads(z.read('MANIFEST.json'))
    assert len(z.namelist())==538
    for r in manifest['files']:
        b=z.read(r['path']);assert len(b)==r['bytes'] and sha(b)==r['sha256']
        if r['source'] is not None:assert b==(ROOT/r['source']).read_bytes(),r['path']
static=read(ROOT/'research/capability-project-formal-static-v1.json')
assert static['passed']
for p in static['pages']:assert sha((ROOT/p['path']).read_bytes())==p['sha256']
assert sha((ROOT/'research/reading/capability-project-course-candidate.md').read_bytes())=='b650e00c2d3ae5fedebb0a501c9fc73d93fc66e2161fdf39f6e236c4ce9197bc'
viewed=[
 'final-viewport-320-dark.png','final-viewport-390-light.png','final-clean-mobile-320-dark-outcomes.png','final-clean-mobile-390-light-raw.png',
 'final2-lab-desktop-top.png','final2-lab-mobile-command.png','final-search-body.png','final-mobile-reading-settings.png','final-clean-retention-lost.png',
 'final-clean-outcomes-full-17081.png','final-clean-retention-kept.png','final-clean-retention-zero-base-empty.png','final-clean-retention-zero-base-original.png',
 'final-clean-mobile-320-dark-empty.png','final2-lab-mobile-top.png','final-course-desktop.png','final-clean-retention-gained.png',
 'final-clean-mobile-390-light-lost.png','final-clean-mobile-320-dark-raw.png','final-clean-mobile-320-dark-lost.png']
assert len(viewed)==len(set(viewed))==20
write(OUT/'visual-review.json',{'scope':'20 final representative screenshots directly viewed; other images retained without claiming all were inspected',
    'files':[entry(BROWSER/n) for n in viewed],
    'checks':['desktop text and chapter/Lab hierarchy','actual 390/320 x844 viewport','one-line ratios at320','retained wrong original answers',
              'empty cells and zero denominator','raw IDs and local scroll','22px reading preference','search result and command scrolling'],
    'camera_note':'clean panels temporarily use taller same-width viewport to avoid fixed-header overlap; actual viewport images separate',
    'resolved_product_issue':'narrow score font clamp; exact prechange component retained',
    'historical_performance_review':['Inter preload audit','large chunks']})
maintenance=['HANDOFF.md','research/curriculum-independent-research.md','research/implementation-log.md']
before={n:(ROOT/n).read_bytes() for n in maintenance}
assert all(b==git('show',PARENT+':'+n) for n,b in before.items())
marker='下方保留历史迁移记录。'.encode();tail=before['HANDOFF.md'].split(marker,1)[1]
assert len(tail)==12558 and sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
for name in ['README.md','CPU-README-v1.md']:
    assert (OUT/(name+'.before-formal')).read_bytes()==git('show',PARENT+':labs/122-capability-project/'+name)
old=read(ROOT/'research/capability-project-report-acceptance-v1.json')
skip=set(maintenance)|{'labs/122-capability-project/README.md','labs/122-capability-project/CPU-README-v1.md'}
unchanged=0
for row in old['files']:
    if row['path'] not in skip:
        b=(ROOT/row['path']).read_bytes();assert len(b)==row['bytes'] and sha(b)==row['sha256'],row['path'];unchanged+=1
handoff="""
> **最新续作定位（1708与Lab122正式接入）**：2026-10-21，Goal active，父469f7901。完整八节36小节/62公式10显示/六答案、两保存证据互动与七节Lab122及538成员包完成本批验收，正式262内容+7导航。见reading/capability-project-formal-v1.md与formal-acceptance-v1.json。
>
> **实际检查**：新增七Node检查，全站222测试；最终构建239.73秒通过。仓库外包三CLI、16准备文件同字节、两旧CPU状态各8题共16次推理/614步/128批，原输出概率完全一致，0优化。浏览器14结果/144类别、390浅色/320深色、阅读/书签/收藏/搜索/互链/六下载/懒加载通过，最终20代表图实看。公开GPU研究仍未运行。
>
> **真实修正**：首构建成功后包装脚本路径下标错，原脚本与独立补核保留；图审发现320数字比例折行，改唯一CSS并重新构建。手机脚本桌面开关定位、导航正文等待、heading尾零宽字符匹配失败均留原记录并修验收脚本；最终0JS/控制台/网络错误。早期导航遮图保留并重拍，实际844高视口另存；历史Inter/大chunk未称已修。
>
> **直接下一步1709**：在新冻结材料上研究学习助手可靠性，复用1514/1618基础，完整设计检索/输入对照、引用/图声证据、权限与恢复、评测及CPU至多GPU方案；不复制按钮教程、不造公开半成品。1709—1710、家族/原文/Datawhale与整书完整公开保持。不要重跑1708原CPU148/1120、公开入口12更新或本次包检查。
>
> **收束边界**：专用浏览器和4197/PID38412已关，无待poll。无新训练/预训练权重/tokenizer/依赖/代理/全文阅读信用/GPU或云费/公开站；本批仅16次包验证CPU推理。B完整听核沿用，短窗/词时间/TTS分项另核。首LF/历史12558B/课程前缀/日志追加/旧1607保持，持续私有同步。
>

"""
course="""
> **1708正式接入进展**：2026-10-21，父469f7901。八节六答案两证据互动、七节Lab122/538成员包完成本批验收；222测试、最终构建239.73秒、仓库外三CLI/16题有限推理与浏览器14/144状态/手机/下载通过，20最终代表图实看，正式262+7。见reading/capability-project-formal-v1.md。直接1709新材料学习助手完整研究，不重跑1708；其余整书范围保持。

"""
log="""

## 2026-10-21 — 1708与Lab122正式站、互动和读者包

父469f7901，Goal active。完整候选正文只插两CapabilityProjectLab，课程40277B/62公式10显示/六答案，Lab七节五命令块/六下载。七模型35摘要与560旧题/36四格真实证据，原生控件/暗色/窄屏和独立异步chunk；六处回链与目录更新，正式262+7。

b48397七Node检查，997ab7正式静态通过；92cd59包538成员10826206B。82c13b/feca8b仓库外三CLI：16准备文件与参考同字节，两CPU状态各8题、614步/128批前向、原输出与概率误差0，0优化；临时目录安全核后删。没有重跑原148/1120或公开12更新。

首轮全站222测试/构建271.35秒成功，但9a41fb包装收尾Path下标错误，原脚本和81d87d七源独立补核保留。图审320分数折行，仅改CSS clamp，f6a33a/2518d0第二轮222测试/构建239.73秒及源身份通过；产品其后未改。mobile首轮查桌面主题开关失败，navigation首轮正文标题等待失败，lazy首轮精确heading零宽字符失败，实际快照/原日志和修后成功均保留。

8844fa/22a4bc最终14结果、144类别、390浅色/320深色通过；reading/search/navigation-v2/downloads/lazy-v2/finish均通过。6000px书签、收藏库、22px字、键盘回顶/命令局部横滚、目录/手机菜单/正文搜索定位、六文件HTTP字节SHA通过。新组件前章不请求、进入1708才请求371996B解码chunk；缓存传输不当冷网速。最终0JS/控制台/网络错误，字体loaded；历史Inter与大chunk留总体审校。20最终代表图实看，初期遮挡图和重拍都留，实际844高视口另存。

ea967c/a643c1只关闭专用浏览器和4197/PID38412，无待poll。无新训练/代理/依赖/模型tokenizer下载/GPU/云费/全文阅读信用/公开站。直接1709新冻结材料的学习助手研究，完整检索/输入/证据/权限/恢复/评测/CPU多GPU方案，再1710及家族/原文/Datawhale/整书公开；B分项与维护历史约定保持，持续私有push。
"""
for name,addition in [('HANDOFF.md',handoff),('research/curriculum-independent-research.md',course)]:
    b=before[name];i=b.index(b'\n')+1;(ROOT/name).write_bytes(b[:i]+addition.encode()+b[i:])
    assert (ROOT/name).read_bytes().endswith(b[i:])
(ROOT/maintenance[2]).write_bytes(before[maintenance[2]]+log.encode())
assert (ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]==tail
status=git('status','--porcelain=v1','-z','--untracked-files=all').decode('utf-8').split('\0')
paths=sorted(s[3:] for s in status if s)
assert not any('/16-multimodal/' in p for p in paths)
allowed=maintenance+['README.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json',
 'docs/.vitepress/theme/components/CapabilityProjectLab.vue','docs/.vitepress/theme/data/capability-project-examples.json',
 'docs/.vitepress/theme/utils/capability-project.mjs','tests/capability-project.test.mjs',
 'docs/zh-cn/course/17-independent-research/capability-improvement-project.md','docs/zh-cn/labs/capability-project.md',
 'docs/zh-cn/course/17-independent-research/small-language-model-project.md','docs/zh-cn/course/17-independent-research/designing-controlled-comparisons.md',
 'docs/zh-cn/course/10-finetuning/lora-low-rank-updates.md','docs/zh-cn/course/10-finetuning/checking-retained-abilities.md',
 'docs/zh-cn/models/qwen3.md','docs/zh-cn/papers/qwen3.md','docs/zh-cn/course/index.md','docs/zh-cn/labs/index.md',
 'labs/122-capability-project/reader_check_v1.py','labs/122-capability-project/README.md','labs/122-capability-project/CPU-README-v1.md',
 'docs/public/labs/122-capability-project/','output/playwright/capability1708-formal/',
 'research/capability-project-formal-v1/','research/capability-project-package-v1/','research/capability-project-build-v1/','research/capability-project-build-v2/',
 'research/reading/capability-project-formal-v1.md','research/capability-project-formal-static-v1.json']
allowed += ['research/'+n for n in ['prepare-capability-project-ui-v1.py','prepare-capability-project-formal-v1.py',
 'check-capability-project-package-v1.py','check-capability-project-formal-v1.mjs','run-capability-project-build-v1.py','run-capability-project-build-v2.py',
 'run-capability-project-browser-v1.py','prepare-capability-project-widget-checks-v1.py','finalize-capability-project-formal-v1.py']]
assert all(any(p==a or a.endswith('/') and p.startswith(a) for a in allowed) for p in paths),[p for p in paths if not any(p==a or a.endswith('/') and p.startswith(a) for a in allowed)]
write(RECEIPT,{'parent':PARENT,'goal_status':'active','scope':'1708/Lab122 formal batch, not full-book public acceptance',
 'formal_content':262,'navigation':7,'tests':222,'browser_success_phases':phases,'source_inputs':build_inputs,'build':build,
 'reader_package':{'members':538,'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes())},
 'new_CPU_inference_rows':16,'new_generated_steps':614,'new_greedy_batches':128,'new_optimizer_updates':0,
 'new_GPU_or_pretrained_model_execution':False,'new_paper_or_Datawhale_full_reads':0,
 'old_report_receipt_members_unchanged':unchanged,'final_representative_images_viewed':20,
 'history_suffix_bytes':len(tail),'history_suffix_sha256':sha(tail),
 'files':[entry(ROOT/p) for p in paths],'receipt_self_excluded':True})
print(json.dumps({'files':len(paths),'old_members_unchanged':unchanged,'formal_content':262,'tests':222,'runtime_closed':True}))
