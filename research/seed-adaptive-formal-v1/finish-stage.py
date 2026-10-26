from pathlib import Path
import datetime,hashlib,json,socket,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_bytes())
def info(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def write(p,obj):
    with p.open('x',encoding='utf8',newline='\n')as f:f.write(obj if isinstance(obj,str)else json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==read(D/'start.json')['parent_commit']
for label in ['browser-interactions-v2','browser-layout-v2','browser-search-v2','browser-reader-v2','browser-final-v2','browser-formulas-v2','browser-clean-belief-v2','browser-runtime-final-v2']:
    assert read(D/(label+'.json'))['passed'],label
for label in ['build-v2','tests-v2','content-v1','preservation-v1']:assert read(D/(label+'.status.json'))['exit_code']==0,label
assert '# pass 422'in(D/'tests-v2.log').read_text(encoding='utf8')
for name in ['content-check','package-check','preservation-check','served-check-v2','download-check-v2']:assert read(D/(name+'.json'))['passed'],name
visual=read(D/'visual-review.json');assert visual['accepted_round_actually_viewed']>=10
assert read(D/'browser-interactions-v2.json')['selected_option_checks']==15
for row in visual['screenshots']:assert info(R/row['path'])['sha256']==row['sha256']
closure=read(D/'closure.json');assert closure['browser_closed']and closure['preview_port_closed']
with socket.socket()as s:s.settimeout(1);assert s.connect_ex(('127.0.0.1',4219))!=0
content=read(D/'content-check.json');assert content['content']==375 and content['strict_formulas']==25 and content['local_links']==15
assets=read(D/'assets.json')['assets'];assert len(assets)==7
for f in assets:assert info(R/f['path'])['sha256']==f['sha256']
partial={**info(R/'.references/seed-adaptive-formal-v1/vue-context7.json'),'urls':['https://vuejs.org/guide/essentials/computed','https://vuejs.org/api/reactivity-core','https://vuejs.org/guide/essentials/list'],
         'status':'returned_API_excerpts_read','observation':'computed getter只派生值，不修改状态；数组变换先复制。仅返回片段，不计文档全文或新库安装。'}
write(R/'research/manifests/seed-adaptive-formal-v1.json',{'date':'2026-10-26','reused_manifests':['seed-modern-primary-v1.json','belief-query-data-v1.json'],
      'partial_API_sources':[partial],'new_full_paper_credit':0,'new_Datawhale_credit':0,'formal_pages':[info(R/x['file'])for x in content['pages']],
      'assets':assets,'new_original_components':[info(R/'docs/.vitepress/theme/components'/name)for name in ['SeedAdaptiveChoiceLab.vue','SeedBeliefEvidenceLab.vue','SeedBeliefBudgetLab.vue','seed-adaptive-lab.css']],
      'recorded_diagnostic_conditions':24,'belief_presets':4,'scripted_data_not_neural':True,'new_neural_calls':0,'new_backwards':0,'new_optimizer_updates':0})
rows=[{'date':'2026-10-26','source':source,'status':'existing_evidence_formally_adopted','observation':note,'new_full_paper_credit':0,'new_Datawhale_credit':0}for source,note in[
 ('research/seed-modern-primary-v1/candidates','两篇候选正式整合，原件保持；模型卡/技术文与指标选段的实际阅读范围不增加，2.0/2.1仍未读。'),
 ('labs/159-belief-query','复用5632数据、24诊断条件与包外证据；猜测真值40/80但有依据10/80，完整神经与恢复仍是设计。'),
 ('docs/.vitepress/theme/utils/seed-adaptive-lab.mjs','界限判定与三盒子枚举在84672状态交叉核对；同观察反世界需实际查询才改变证明，原创线性期望得分不叫AdaCoT配方。'),
 ('docs/.vitepress/theme/components/SeedBeliefBudgetLab.vue','24注册条件逐项核真值/有依据/查询/脚本token；五档guess行为相同，不能算五份能力收益。')]]
write(R/'research/reading/seed-adaptive-formal-v1.jsonl',''.join(json.dumps(x,ensure_ascii=False)+'\n'for x in rows))
reading=f'''# Seed1.6／1.8与信息查询实验三正式页

日期2026-10-26，父72009513。正式整合models/seed-adaptive、papers/seed-adaptive、labs/belief-query，各八节六答案。全书目录为375正文＋7导航（180课程/52模型/72原文带读/70实验/1资源）；当前不是家族或整书完成。

## 内容与交互

模型页从缺计算与缺信息区分1.6自适应思考、1.8工具观察和未公开架构，保留版本边界。资料带读保留指标单位、双语表签、正文/表格差异和附录完整执行受限。实验页解释可证明条件、独立世界枚举、5632题数据、查询/输出合同与完整神经/CPU至多GPU设计。

三个原创Vue交互分别比较人为期望得分、查询后缩小三盒子相容世界，以及24条实际解析诊断记录。源码数据包复用127成员2241147字节原件；本轮再核126成员摘要及公开/浏览器下载字节一致。上批项目外35数据文件重建与80原/80改ID结果复用，不冒称本批重新跑过。

## 实际本地验收

422个Node测试通过，包括本批84672状态枚举/界限及来源数据交叉核查；25严格公式、15本地链接、五旧页仅加7related且正文未变。第二次生产构建通过，已有大chunk警告仍列全书性能门。首次视觉检查发现区间select显示与实际计算不同，改为v-model绑定并加15项显示值/重载断言；原组件、第一轮截图与日志保留。

浏览器核24注册诊断条件、三种期望得分预设、隐藏世界/预算/条件转换和键盘焦点；320/390/768/1365宽度×明暗×三页共24种22px布局，18答案、6次全文搜索、3收藏/进度恢复/互链、1代码复制及1源码包下载通过。两轮共{visual['captured']}张截图实际查看{visual['actually_viewed']}张，其中修复后的验收轮{visual['accepted_round_captured']}张、实际看{visual['accepted_round_actually_viewed']}张，详visual-review；采集不等于全部看过。公式在320px下另核渲染及需要时的有界横向滚动。

7个公共资源经HTTP核SHA，唯一跨页自定义锚点可到达。组件标签、无重复ID/KaTeX错误、移动导航和768px导航已核，浏览器及4219预览按closure记录关闭。

## 保持与下一项

Lab159全部128文件、Lab158全部287、Lab157全部228、旧Seed125源记录及现代45源/97派生保持；原候选/设计/依赖不改。仅多读一个Vue文档返回片段，不给全文论文或Datawhale信用；0新神经、权重、安装、API、GPU、代理、试听或云费。来源网页/快照仍在忽略目录。

按[续作入口](../seed-adaptive-formal-v1/adoption-next.md)转Seed2.0与2.1正文/图表，之后其余分支、全家族、17方向、Datawhale逐篇/Notebook/练习和最终公开验收。Goal active，仅私有备份，未公开。
'''
write(R/'research/reading/seed-adaptive-formal-v1.md',reading)
paras=[
 '**最新续作定位（Seed1.6／1.8三正式页）**：2026-10-26，Goal active，父72009513。models/seed-adaptive、papers/seed-adaptive、labs/belief-query及三原创交互/7资源完成本地核验。正式375正文+7导航（180课程/52模型/72原文带读/70实验/1资源）；不新增论文阅读信用。详reading/seed-adaptive-formal-v1.md与seed-adaptive-formal-acceptance-v1.json。',
 f'**实际检查**：422测试、25严格公式/15本地链接、24种明暗22px布局、18答案、6搜索、3收藏/进度/互链、1复制/1下载；{visual["captured"]}截图实际看{visual["actually_viewed"]}。24解析条件逐项核对，三盒子84672状态核验。127成员原包字节复用并核126摘要，复用上批35重建及80原/80改ID包外证据；0新神经。',
 '**直接下一与边界**：按seed-adaptive-formal-v1/adoption-next.md实际读Seed2.0/2.1（78/73页仍仅缓存），再余下Seed分支/全家族17方向/Datawhale逐篇与最终公开验收。Lab159/158/157及旧源/候选/设计/依赖保持，五旧页仅加7related。神经/持久恢复/多GPU仍设计；大chunk留全书性能门。浏览器seedadaptive与4219预览已关，0新全文/Datawhale/权重/安装/模型API/GPU/代理/听核/云费；私有备份，未公开/complete。']
changes=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=R/rel;before=(D/'before'/rel).read_bytes();assert p.read_bytes()==before,rel;s=before.decode('utf8');nl='\r\n'if'\r\n'in s else'\n'
    if rel.endswith('model-source-inbox.json'):
        repl={
         'early_Thinking_Seed_OSS_formal_modern_1_6_1_8_Lab159_reference_checked_formal_other_branches_pending':'early_Thinking_Seed_OSS_and_1_6_1_8_formal_groups_local_checked_2_x_other_branches_pending',
         '早期Thinking及Seed-OSS正式页已核；1.6/1.8候选和Lab159标准库参照/独立评分/包外已核，直接正式整合，再2.x/其余分支和全书。':'早期Thinking、Seed-OSS及1.6/1.8三组正式页本地已核；直接2.0/2.1原文与图表，再其余分支和全书。',
         'Seed1_6_1_8_read_candidates_and_Lab159_reference_verified_formal_pending_2_0_2_1_unread':'Seed1_6_1_8_three_formal_pages_local_checked_2_0_2_1_cached_unread',
         '1.6技术文/1.8模型卡与发布文已读；Lab159数据/事件/独立评分/包外完成，接三正式页与交互。2.0/2.1仍缓存未读，不借1.6/OSS填1.8未知架构。':'1.6/1.8模型、原文、Lab159三正式页/交互/下载及本地验收完成；2.0/2.1仍缓存未读，接逐页正文图表与教学增量。',
         'modern_Seed1_6_1_8_Lab159_standard_library_reference_verified_formal_2_x_other_branches_pending':'Seed1_6_1_8_Lab159_three_formal_pages_local_acceptance_complete_2_x_other_branches_pending',
         '按belief-query-data-v1/adoption-next.md直接做1.6/1.8模型/原文/Lab159三正式页及交互下载验收；神经/多GPU保留完整设计，再2.x逐页/其余family-queue/整书完整范围。':'按seed-adaptive-formal-v1/adoption-next.md读2.0/2.1正文图表，随后其余family-queue、全家族17方向/Datawhale逐篇和全书公开验收；不以三页当家族完成。'}
        for a,b in repl.items():assert s.count(a)==1,a;s=s.replace(a,b)
        token='"reading/belief-query-data-v1.jsonl"';tail=s[s.index(token)+len(token):];ln='\r\n'if tail.startswith('\r\n')else'\n'
        a='        '+token+ln+'      ]';b='        '+token+','+ln+'        "reading/seed-adaptive-formal-v1.md",'+ln+'        "reading/seed-adaptive-formal-v1.jsonl"'+ln+'      ]';assert s.count(a)==1;s=s.replace(a,b)
        key='      "family_queue": "seed-intake-v1/family-queue.json",'
        record={'reading':'reading/seed-adaptive-formal-v1.md','manifest':'manifests/seed-adaptive-formal-v1.json','acceptance':'seed-adaptive-formal-acceptance-v1.json','pages':['models/seed-adaptive','papers/seed-adaptive','labs/belief-query'],'content_total':375,'navigation':7,'node_tests':422,'strict_formulas':25,'local_links':15,'new_components':3,'assets':7,'package_members':127,'local_site_checked':True,'new_full_paper_credit':0,'new_Datawhale_credit':0,'new_neural_calls':0,'Seed2_0_2_1_read':False,'public_release':False,'family_complete':False}
        block=json.dumps(record,ensure_ascii=False,indent=2).replace('\n','\n      ').replace('\n',ln);assert s.count(key)==1;s=s.replace(key,key+ln+'      "seed_adaptive_formal": '+block+',');json.loads(s)
    elif rel.endswith('implementation-log.md'):s+=nl+nl+'## 2026-10-26：Seed1.6／1.8与Lab159三正式页'+nl+nl+nl.join('- '+x for x in paras)+nl
    else:
        i=s.index('\n')+1;s=s[:i]+nl+nl.join('> '+x+nl for x in paras)+nl+s[i:]
    p.write_bytes(s.encode('utf8'));changes.append({'path':rel,'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':info(p)['sha256']})
write(D/'maintenance-update.json',{'files':changes,'formal_content':375,'navigation':7})
evidence=[R/'research/reading/seed-adaptive-formal-v1.md',R/'research/reading/seed-adaptive-formal-v1.jsonl',R/'research/manifests/seed-adaptive-formal-v1.json']
evidence += [p for p in sorted(D.rglob('*'))if p.is_file()and'before'not in p.relative_to(D).parts and p.name not in ['finish-v1.log','finish-v1.status.json']]
write(R/'research/seed-adaptive-formal-acceptance-v1.json',{'date':'2026-10-26','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':read(D/'start.json')['parent_commit'],'goal':'active',
      'three_pages_local_acceptance_passed':True,'formal_content':375,'navigation':7,'counts':content['counts'],'node_tests':422,'strict_formulas':25,'local_links':15,
      'new_components':3,'assets':7,'recorded_diagnostic_conditions_checked':24,'layout_combinations':24,'answers':18,'search_checks':6,'favorites_and_progress':3,'copies':1,'downloads':1,
      'screenshots':visual['captured'],'actually_viewed':visual['actually_viewed'],'source_members':127,'source_bytes':2241147,'source_package_reused':True,'select_hydration_display_repaired':True,'selected_option_checks':15,'first_HTTP_check_refused_until_preview_ready':True,
      'new_neural_calls':0,'new_backward_calls':0,'new_updates':0,'new_full_paper_credit':0,'new_Datawhale_credit':0,'preservation':read(D/'preservation-check.json'),
      'large_chunk_warning_remains':True,'public_release':False,'whole_book_complete':False,'next':'research/seed-adaptive-formal-v1/adoption-next.md','evidence':[info(p)for p in evidence]})
print({'passed':True,'formal_content':375,'navigation':7,'goal':'active'})
