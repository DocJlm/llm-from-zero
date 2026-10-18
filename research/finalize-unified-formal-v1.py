"""Write this batch's append-only checkpoint and raw-byte acceptance bindings once."""
from pathlib import Path
import hashlib,json,subprocess

ROOT=Path(__file__).resolve().parents[1]
PARENT='b1bd7e03e0a38584b27caa487771ebbfd81324db'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==PARENT
def raw(path):return (ROOT/path).read_bytes()
def bind(path):
    data=raw(path)
    return {'path':path,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
def old(path):return subprocess.check_output(['git','show',PARENT+':'+path],cwd=ROOT)
def write(path,text):
    with (ROOT/path).open('x',encoding='utf-8',newline='\n') as f:f.write(text)

checkpoint='''> **最新续作定位（1617与Lab113正式接入已验收）**：2026-10-19，Goal active，父b1bd7e03。全章第1—9节作者逐段审校、六完整题解、六交互与完整B/C/D设计已接入正式网站源码。主站244内容+7导航。正式1617为178055B/SHA7c7d1613687e76354961fab71856582ec0895aa0be0c0383b57a4ba56e9ef996，116源小节/312公式/105显示/12表/44来源；Lab八节十一命令块。详见research/unified-formal-acceptance-v1.json与reading/multimodal-unified-intake-v11.md。
>
> **真实修复与网站检查**：145项测试全过；首轮build成功但浏览器原始JSON因Node/Chrome末位精度不同发生水合错误，旧组件与失败保留。仅改为mounted后显示完整精度，v2静态与生产build成功199.7615秒。最终组件27771B/SHA8dae42b10b4c6ea1ab4105ce83f0d1244d4b79741c82bd43950cdf82437dfd48。生产浏览器公式/六交互、正文搜索、收藏/20000px书签恢复、阅读设置、前章/实验/目录互链、手机菜单与公式/命令键盘滚动通过，最终错误警告均0。15图实看；旧查询、动画和路由暂态图保存，稳定图替代。检查脚本CRLF比较与顶部控件超时只限定补验，原失败不改。
>
> **直接继续**：不要将统一章审校/正式接入再列待办。接续curriculum-multimodal原批准最后的“给学习助手加入可回看的图像和声音证据”综合项目与多模态收束；原表1614属旧规划编号，按现正式1617后合理细分编号。其后第17编、家族、原文、Datawhale真实逐篇阅读、全书完整验收和最终公开全范围保持。
>
> **状态与清理**：上轮与本轮均progress。214516关闭Chrome36148，122f90有意Ctrl-C预览91632/4188；4753a9确认PID/监听不存在，PRIVATE。无待poll进程。无新模型/optimizer/GPU/DDP/权重/项目依赖/独立代理/论文或Datawhale通读；B12全训/C1446请求不默认执行。完整首版前持续私有commit/push、不公开；历史后缀12558B固定、课程前缀、日志追加。
>

'''
for name in ['HANDOFF.md','research/curriculum-multimodal.md']:
    before=raw(name);assert before==old(name)
    head,body=before.split(b'\n',1)
    (ROOT/name).write_bytes(head+b'\n\n'+checkpoint.encode('utf-8')+body)
    assert raw(name).split(checkpoint.encode('utf-8'),1)[1]==body
marker='下方保留历史迁移记录。'.encode('utf-8')
suffix=raw('HANDOFF.md').split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''
## 2026-10-19 — 1617作者整合审校、Lab113阅读页与正式生产验收

父b1bd7e03e0a38584b27caa487771ebbfd81324db，8e99cd初始干净、goal active，上轮与本轮progress。逐段读取完整候选1—9节及全部44来源metadata，修正“负夹角”为负内积/大于90度、原mixed待办状态、Show-o→Transfusion过渡、CFG约定和算例差异说明、a_t定义；采用范围复读Transfusion固定4/5/6页、Meta出版页与PyTorch版本说明，未增加论文/Datawhale全文信用。具体读取证据见reading/multimodal-unified-course-author-review-v1.md。

正式1617与Lab113阅读页、主题注册、1616/实验/目录互链完成，244内容+7导航。正式178055B/7c7d1613，候选178702B/90c4f87a，Lab18433B/c9acfb3a，完整SHA见根清单。b0d3aa静态v1通过；145测试通过0失败0跳过。cfd90e首轮build退出0/213.652s但31d288浏览器水合失败；35cbb8实际HTML/DOM对比定位完整精度JSON一ULP差异，80fc40归档旧组件，mounted后再显示原精度。v2静态通过、build199.7615s退出0（78be27确认已结束），不舍入导出、不压制警告、不改计算。最终组件27771B/8dae42b1。

91aefb隔离浏览器36148；2ba417正式加载9H2/122DOM H3/312公式/0公式错/六模式。93ef08搜索脚本正文信用撤销，7d8cb0等待清空后唯一7.7命中并跳转。7a7cc5六默认/170唯一ID/0无label/键盘通过后剪贴板比较失败；66f059发现仅Windows CRLF，d8bb6c限定规范换行、严格JSON全精度一致并接续布局/六答案80公式。9ad0ec字号/收藏/书签20000px刷新已过，顶部找尚未出现的进度控件超时；107fbb滚动后可访问定位/Enter回顶部及1616往返通过。8c4549 Lab八节十一代码块、手机目录、命令键盘滚动、目录与正文回链通过。fcbe63仅续稳定截图及公式键盘，290d6e最终Lab稳定图与诊断四类全0。15张不同PNG实看，旧查询/两动画图/Lab路由暂态图保留且标不作稳定证据。原检查报告不改成功。

214516关闭浏览器，122f90主动Ctrl-C预览exit1；4753a9核PID36148与4188监听不存在，仓库PRIVATE。无待poll进程。没有新增模型/optimizer/GPU/DDP/权重/项目依赖/独立代理或原文通读；旧1503–1514审阅已闭环不扩大授权。B12全训/C1446请求不默认执行。继续原批准可回看图像/声音证据综合项目、多模态收束、第17编、家族、原文、Datawhale、全书验收与完整首版公开。历史12558B后缀不变，课程仅加前缀、日志仅追加。清单research/unified-formal-acceptance-v1.json。
'''
before=raw('research/implementation-log.md');assert before==old('research/implementation-log.md')
(ROOT/'research/implementation-log.md').write_bytes(before+log.encode('utf-8'))
assert raw('research/implementation-log.md').startswith(before)

for phase in ['init-v2','search-v2','layout-v2','reading-v2','navigation','visual-final','final-state']:
    report=json.loads(raw('output/playwright/unified1617-formal/'+phase+'.json'))
    assert report['passed'] and report['cli_exit_code']==0
    assert all(not values for values in report['diagnostics'].values())
assert json.loads(raw('research/unified-formal-static-v2.json'))['passed']
assert json.loads(raw('research/unified-formal-build-v2/summary.json'))['exit_code']==0
for name in ['docs/.vitepress/theme/utils/unified-multimodal.mjs','docs/.vitepress/theme/data/unified-multimodal-examples.json']:
    assert raw(name)==old(name)
lab_changes=subprocess.check_output(['git','diff','--name-only','--','labs/113-unified-multimodal'],cwd=ROOT,text=True).splitlines()
assert lab_changes==['labs/113-unified-multimodal/README.md']

paths=[
 'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md',
 'docs/zh-cn/course/16-multimodal/unified-multimodal.md','docs/zh-cn/course/16-multimodal/video-generation.md',
 'docs/zh-cn/labs/unified-multimodal.md','docs/zh-cn/labs/index.md',
 'docs/.vitepress/theme/components/UnifiedMultimodalLab.vue','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json',
 'docs/.vitepress/theme/utils/unified-multimodal.mjs','docs/.vitepress/theme/data/unified-multimodal-examples.json',
 'labs/113-unified-multimodal/README.md','research/reading/multimodal-unified-course-candidate.md',
 'research/reading/multimodal-unified-course-author-review-v1.md','research/reading/multimodal-unified-author-source-check-v1.json',
 'research/reading/multimodal-unified-formal-browser-v1.md','research/reading/multimodal-unified-intake-v11.md',
 'research/check-unified-formal-v1.mjs','research/check-unified-formal-v2.mjs',
 'research/unified-formal-static-v1.json','research/unified-formal-static-v2.json',
 'research/run-unified-formal-browser-v1.py','research/prepare-unified-browser-followups-v1.py','research/finalize-unified-formal-v1.py']
for folder in ['research/reading/unified-hydration-before-v1','research/unified-formal-build-v1','research/unified-formal-build-v2','output/playwright/unified1617-formal']:
    paths.extend(p.relative_to(ROOT).as_posix() for p in sorted((ROOT/folder).rglob('*')) if p.is_file())
assert len(paths)==len(set(paths))
receipt={
 'date':'2026-10-19','accepted_batch':True,'scope':'author-reviewed formal chapter1617 and Lab113 local production integration; not whole book or public release',
 'parent_commit':PARENT,'goal_status':'active','previous_turn':'progress','this_turn':'progress',
 'formal_chapter':bind('docs/zh-cn/course/16-multimodal/unified-multimodal.md'),'lab_page':bind('docs/zh-cn/labs/unified-multimodal.md'),
 'candidate':bind('research/reading/multimodal-unified-course-candidate.md'),'component':bind('docs/.vitepress/theme/components/UnifiedMultimodalLab.vue'),
 'whole_chapter_author_review':True,'independent_agent_review_this_batch':False,
 'core_sections':8,'complete_exercises':6,'source_subsections':116,'math':312,'display_math':105,'tables':12,'sources':44,
 'site_content_pages':244,'site_navigation_pages':7,'tests':{'passed':145,'failed':0,'skipped':0,'evidence':'68e4a9'},
 'initial_production_hydration_failed':True,'hydration_repaired':True,'final_browser_errors':0,'final_browser_warnings':0,
 'initial_search_body_claim_withdrawn':True,'test_failures_preserved':True,'screenshots_viewed':15,
 'browser_closed':True,'preview_port_closed':True,'cleanup_evidence':'4753a9','repository_visibility':'PRIVATE','public_release':False,
 'model_runs_this_batch':0,'optimizer_calls_this_batch':0,'GPU_used':False,'DDP_processes':0,'new_paper_reading_credit':False,'new_Datawhale_reading_credit':False,
 'project_dependencies_changed':False,'whole_book_complete':False,
 'handoff_suffix':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},
 'implementation_log_append_only':True,'curriculum_prefix_only':True,
 'next':'原批准的可回看图像与声音证据综合项目、多模态收束；其后第17编、家族、原文、Datawhale、全书验收及最终公开。B12全训/C1446模型请求不默认执行。',
 'files':[bind(p) for p in paths]
}
write('research/unified-formal-acceptance-v1.json',json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'bindings':len(paths),'handoff_suffix':receipt['handoff_suffix'],'accepted_batch':True,'whole_book_complete':False},ensure_ascii=False))
