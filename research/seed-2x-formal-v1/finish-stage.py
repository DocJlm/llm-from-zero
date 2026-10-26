"""Close evidence and update maintenance only after local acceptance."""
from pathlib import Path
import copy,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;NAME=D.name
def read(name):return json.loads((D/name).read_bytes())
def save(name,obj):
    with (D/name).open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
for stem in ['content-v1','companion-check-v1','tests-v2','build-v1','preservation-v1']:
    assert read(stem+'.status.json')['exit_code']==0,stem
for name in ['content-check.json','companion-check.json','preservation-check.json','served-check.json','browser-interactions-v1.json','browser-layout-v1.json','browser-search-v1.json','browser-reader-v1.json','browser-final-v1.json','browser-formulas-v1.json','browser-tables-v1.json','browser-runtime-final-v1.json','visual-review.json']:
    assert read(name)['passed'],name
assert re.search(r'# pass 426\b',(D/'tests-v2.log').read_text(encoding='utf8'))
assert read('browser-layout-v1.json')['layout_combinations']==16
assert len(read('browser-search-v1.json')['queries'])==4
assert read('browser-reader-v1.json')['downloads']==1
assert read('visual-review.json')['viewed_files']
assert read('closure.json')['preview_closed'] and read('closure.json')['browser_closed']
content=read('content-check.json');companion=read('companion-check.json')
for row in content['pages']:assert hashlib.sha256((R/row['file']).read_bytes()).hexdigest()==row['sha256']
summary={'status':'local_two_page_acceptance_passed','parent_commit':'cae2de5b0be1c40f28d6b4a0c5ea57c19bcbd4be',
 'formal_content':377,'navigation':7,'counts':content['counts'],'new_pages':content['pages'],
 'node_tests_passed':426,'strict_formulas':content['strict_formulas'],'local_links':content['local_links'],
 'layout_combinations':16,'article_font_px':22,'answers_opened':12,'search_queries':4,
 'bookmarks_and_progress':2,'crosslinks':2,'code_copies':1,'browser_downloads':1,
 'companion':companion,'public_package':read('package.json'),'visual':read('visual-review.json'),
 'preservation':read('preservation-check.json'),'production_build_seconds':read('build-v1.status.json')['seconds'],
 'large_chunk_warning_remaining_whole_book_gate':True,'initial_test_invocation_failed_before_suite':'node --test tests treated directory as module; corrected to package glob, 426 passed',
 'initial_preview_navigation_refused_then_same_process_and_browser_retried':True,
 'tables_checked_at_390px':3,'display_formulas_checked_at_320px':5,
 'new_full_research_paper_credit':0,'new_Datawhale_credit':0,'model_calls':0,'training_runs':0,'dependency_installs':0,
 'GPU_runs':0,'new_agents':0,'new_listening':0,'paid_cloud_usage':0,
 'public_release':False,'whole_goal_complete':False,'next':'Seed-Coder and Seed Diffusion primary sources; full family/book scope preserved'}
save('acceptance.json',summary)
with (R/'research/seed-2x-formal-acceptance-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(summary,f,ensure_ascii=False,indent=2);f.write('\n')
reading='''# Seed 2.x正式专题与交付计分伴随材料

2026-10-26；父cae2de5b。上一轮是实际阅读与原创算术进展，本轮把材料接入正式站点，不重新计模型卡/论文/Datawhale信用。

## 完成范围

两篇完整八节六解答：`docs/zh-cn/models/seed-2x-agents.md`和`docs/zh-cn/papers/seed-2x-evidence.md`。两原创Vue交互分别解释三次结果与评分项门槛，保留模型、工具、观察、任务/检查/尝试分母及来源未知范围。正式377正文＋7导航：180课程、53模型、73原文带读、70实验、1资源。

Lab124新增`seed-2x-companion-v1`独立子目录，提供作者编写输入、标准库有理数计算、实际参考报告、来源/许可及摘要。七成员包可项目外独立运行；它不包含上游材料、权重、依赖或旧Lab159工程。六组反例及缺失/超时槽不是模型成绩。训练扩展链接回既有完整设计，不新增全量训练门槛。

## 实际核验

426 Node测试通过，包括512种三题三次二元安排、门槛端点与坏输入。伴随包另用Python做512安排、12类坏输入、7个门槛；项目外实际运行的结果和源码身份一致，重复输出路径被拒且原字节保持。21处严格公式、12本地链接、三旧页正文/元数据增补范围检查通过。

生产构建完成；既有大chunk警告留在全书性能门。浏览器实际检查16种布局（两页×320/390/768/1365×明暗，文章字号22px）、12答案、4搜索、2收藏/进度恢复与互链、1复制/1下载；另核点击、键盘、滑块端点与重载。公式超宽时检查其独立滚动，不把文档横向溢出当正常。浏览器下载、HTTP资源与打包文件摘要一致。

截图生成与实际观看分开，具体文件与观察见本批`visual-review.json`；运行时错误检查、SSR默认结果和关闭记录分别保留。测试首命令误将目录当模块，未运行测试套件；按package中的glob纠正后426项通过，失败日志未删。预览首次导航先于服务就绪而拒绝连接，保持原进程与浏览器，后续goto通过。检查不冒充独立子代理审阅。

## 保留与范围

旧Lab124的27文件与Lab159/158/157共643文件保持原字节；两前序资料manifest的320及163记录核摘要。只给三旧正文页增加related，旧段落不改；主题新增两个异步组件注册，继续VitePress＋Vue/easy-vibe衍生站。来源卡里的图表差异、微型附件/全源码未逐项核、专业结论未认证和媒体未播放均不因正式化改变。

本轮0新全文论文、0Datawhale、0模型/训练、0安装、0GPU、0代理、0听核及0云费用。私有备份不是公开发布，Goal未complete。专用浏览器和4220预览已关闭。后续从`seed-2x-formal-v1/adoption-next.md`接Seed-Coder/Seed Diffusion等必要分支，再完整家族/17方向/Datawhale和全书公开验收。
'''
with (R/'research/reading/seed-2x-formal-v1.md').open('x',encoding='utf8',newline='\n') as f:f.write(reading)
paras=[
 '**最新续作定位（Seed2.x两正式专题）**：2026-10-26，Goal active，父cae2de5b。models/seed-2x-agents与papers/seed-2x-evidence、两原创交互和Lab124独立计分伴随包完成局部验收。正式377正文+7导航（180课程/53模型/73原文/70实验/1资源），不增加论文阅读信用。详reading/seed-2x-formal-v1.md与seed-2x-formal-acceptance-v1.json。',
 '**实际检查**：426测试、21严格公式/12本地链接、16种明暗22px正文布局、12答案、4搜索、2收藏/进度/互链、1复制/1下载通过。标准库伴随包512安排/12坏输入/7阈值、7成员6摘要项目外运行一致且拒绝覆盖；0模型训练。旧Lab124的27文件及Lab159/158/157的643文件保持。',
 '**直接下一与边界**：按seed-2x-formal-v1/adoption-next.md接Seed-Coder/Seed Diffusion原文与采用路径，再其余Seed分支/全家族17方向/Datawhale逐篇和最终公开验收。未知训练配方/微型附件/完整外部代码与专业结论不因正式化而变成已验证。大chunk留全书性能门；专用浏览器与4220预览已关。0新全文/Datawhale/安装/GPU/代理/听核/云费；私有备份，未公开/complete。'
]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old;at=old.index(b'\n')+1
    (R/rel).write_bytes(old[:at]+('\n'+'\n\n'.join('> '+x for x in paras)+'\n\n').encode('utf8')+old[at:])
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
(R/rel).write_bytes(old+('\n\n## 2026-10-26：Seed2.x两专题与交付计分伴随包\n\n'+'\n'.join('- '+x for x in paras)+'\n').encode('utf8'))
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw;s=raw.decode('utf8');obj=json.loads(s);seed=next(x for x in obj['families'] if x['family']=='Seed');prior=copy.deepcopy(seed)
seed['state']='Thinking_OSS_1_6_1_8_2x_formal_groups_local_checked_code_and_other_branches_pending'
seed['next']='按seed-2x-formal-v1/adoption-next.md接Seed-Coder与Seed Diffusion关键原文和采用源码，再其余Seed分支与全家族17方向/Datawhale逐篇及最终公开验收。'
seed['entries'][0]['state']='early_Thinking_OSS_1_6_1_8_2x_formal_groups_local_checked_other_branches_pending'
seed['entries'][0]['next']='早期Thinking、OSS、1.6/1.8及2.x正式专题已局部核验；继续代码/形式证明/多模态等必要分支。'
seed['entries'][2]['state']='Seed1_6_1_8_2_0_2_1_formal_pages_local_verified'
seed['entries'][2]['next']='四现代版本按各自公开范围已进入正式专题；发布前保留全书终审与时效检查，微型附件/未知训练配方不冒充完整验证。'
seed['reading_records'] += ['reading/seed-2x-formal-v1.md']
seed['seed_2x_formal_checkpoint']={'acceptance':'seed-2x-formal-acceptance-v1.json','pages':[x['file'] for x in content['pages']],
 'formal_content':377,'navigation':7,'node_tests':426,'browser_layouts':16,'authored_companion':'labs/124-research-reporting/seed-2x-companion-v1',
 'new_full_paper_credit':0,'new_Datawhale_credit':0,'model_calls':0,'family_complete':False,'public_release':False}
at=s.rfind('{',0,s.index('"family": "Seed"'));decoded,length=json.JSONDecoder().raw_decode(s[at:]);assert decoded==prior
nl='\r\n' if '\r\n' in s[at:at+length] else '\n';prefix=s[s.rfind('\n',0,at)+1:at];lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
(R/rel).write_bytes((s[:at]+replacement+s[at+length:]).encode('utf8'))
save('maintenance-update.json',{'paths':['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md',rel],'non_Seed_unchanged':True})
print(json.dumps({'accepted':True,'formal_content':377,'navigation':7,'public_release':False},ensure_ascii=False))
