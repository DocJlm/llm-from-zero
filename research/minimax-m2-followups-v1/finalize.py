from pathlib import Path
import ast,hashlib,json,re,subprocess
from urllib.parse import unquote
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent=='b3e6b38479bf9ce1f95466f69d9c6ac5e33c368f'
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
assert not subprocess.check_output(['git','diff','--name-only','--','docs','labs','tests'],cwd=R).strip()
contract=read(D/'contract-check-v1/results.json');math=read(D/'arithmetic-v1.json');media=read(D/'media-reading.json');source=read(D/'source-reading.json');reconciliation=read(D/'source-reconciliation.json')
assert contract['passed'] and (contract['case_count'],contract['rendered'],contract['expected_rejections'])==(48,34,14)
assert contract['sources']['script']==sha(D/'check-contracts.py')
for x in contract['cases']:
    if 'path' in x:assert sha(R/x['path'])==x['sha256']
assert math['passed'] and math['script_sha256']==sha(D/'check-arithmetic.py') and math['finite_reference']['development_plus_heldout_assignments']==1024
assert (media['downloaded_static'],media['actually_opened'],media['fully_legible_technical'],media['partial_visual'],media['not_viewed'])==(38,35,33,2,3)
assert len(source['files'])==71 and len(reconciliation['python_code_blocks'])==19
assert sum(x['AST']=='fail' for x in reconciliation['python_code_blocks'])==3
cache=read(D/'cache-file-index.json');assert len(cache)==164
for x in cache:assert sha(R/x['path'])==x['sha256']
old=[]
for batch in ['minimax01-primary-v1','minimax-m1-primary-v1','minimax-m2-primary-v1','minimax-m2-code-v1']:
    rows=read(R/'research'/batch/'cache-file-index.json')
    for x in rows:assert sha(R/x['path'])==x['sha256']
    old.append({'batch':batch,'unchanged_files':len(rows)})
assert sum(x['unchanged_files'] for x in old)==575
content=[]
for name,answers in [('model-candidate.md',6),('experiment-design.md',0)]:
    p=D/name;s=p.read_text(encoding='utf8')
    assert len(re.findall(r'^## ',s,re.M))==8 and s.count('<details>')==s.count('</details>')==answers
    for dest in re.findall(r'\]\(([^)]+)\)',s):
        if not re.match(r'https?://',dest):assert (p.parent/unquote(dest.split('#')[0])).exists(),dest
    content.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'sections':8,'answers':answers})
for p in list(D.glob('*.py'))+[R/'research/prepare-minimax-m2-followups-v1.py']:ast.parse(p.read_text(encoding='utf8'))
writes={}
accept={'date':'2026-10-23','parent_commit':parent,'goal_status':'active','previous_goal_turn':'progress',
 'scope':'Independent M2.1/M2.5/M2.7 sources, delta/media reading, bounded contracts, original exact arithmetic andcandidate/design; notformal integration',
 'formal_content_unchanged':303,'navigation_unchanged':7,'docs_labs_tests_unchanged':True,
 'downloaded_remote_sources':109,'cache_files_including_derived':164,'upstream_cache_not_staged':True,
 'release_bodies_read_lines':[141,58,52],'HF_card_body_lines_excluding_brand_SVG':[179,257,137],
 'Git_HF_README_complete_diffs_read_lines':[38,115,52],
 'reading_method':'Previouslyread M2 exactbyte oridentifier mapping plus completed differences; notthree repeatedfullcode reads',
 'media':{k:media[k] for k in ['downloaded_static','actually_opened','fully_legible_technical','partial_visual','not_viewed']},
 'demo_video_GIF_watched':False,'Chinese_guide_prose_read':False,'Chinese_code_mappings':12,
 'English_guides_prior_baseline_plus_delta_read':13,'English_Python_AST':{'pass':16,'fail':3,'reason':'same missingcomma in3toolguides block2line80'},
 'contract':{'runs':1,'configuration_objects':4,'cases':48,'rendered':34,'expected_rejections':14,'result_assertions_passed':True,'final_exit_code':None,'terminal_evidence':'Final poll output truncated;subsequentpoll reports session64917 no longerexists;complete result file andoutputSHA verified,not rerun'},
 'arithmetic':{'runs':1,'exit_code':0,'finite_development_assignments':64,'finite_development_and_heldout_assignments':1024,'candidate_counts':[1,2,10,100],'exact_fractions':True,'not_model_measurements':True},
 'new_model_forwards':0,'new_backwards':0,'new_optimizer_steps':0,'new_tool_executions':0,'new_API_model_calls':0,'GPU_DDP_runs':0,'new_dependencies':0,'cloud_fees':0,'new_agents':0,'new_Datawhale_credit':0,
 'candidate_documents':content,'old_cache_verification':old,'public_release':False,'full_edition_acceptance':False,
 'next':['Implement portable original world/score/selection experiment thenformal followup comparison andinteractive integration','Read M3/M3.1 andadopted multimodal primary material withactualscope,all otherfamilies/Datawhale andbookwideacceptance','Onlyafter completefirsteditionacceptance publicrepository andGitHubPages']}
writes[R/'research/minimax-m2-followups-acceptance-v1.json']=pack(accept)
writes[R/'research/manifests/minimax-m2-followups-v1.json']=pack({'date':'2026-10-23','parent_commit':parent,'pins':read(D/'pins-with-github.json'),'release_pages':{'M2.1':'https://www.minimax.io/news/minimax-m21','M2.5':'https://www.minimax.io/news/minimax-m25','M2.7':'https://www.minimax.io/news/minimax-m27-en'},'sources':'../minimax-m2-followups-v1/acquired-source-index.json','cache':'../minimax-m2-followups-v1/cache-file-index.json','source_reading':'../minimax-m2-followups-v1/source-reading.json','media_reading':'../minimax-m2-followups-v1/media-reading.json','unknown':'snapshotcommit dates are notproof ofweight firstrelease;images/body disagreements unresolved;demo videos andCNprose unread','old_cache_verification':old})
note='''

> **最新续作定位（M2.1/2.5/2.7独立资料）**：2026-10-23，Goal active，父b3e6b384。三发布正文/固定HF卡、Git差异、代码/模板/指南差异及许可本批审阅；109远程文件、164缓存文件。38静态图打开35（33可完整读、2透明图标签部分、3宣传图未看），视频/GIF未看。正式仍303内容+7导航。详research/reading/minimax-m2-followups-v1.md与minimax-m2-followups-acceptance-v1.json。
>
> **新证据**：M2.5浅/深检索图Browse75.1/72，对发布/总览76.3，BFCL/Telecom亦冲突；M2.1发布图对固定卡分数变化保留，不选最高值合并。37%速率增长对应27%耗时减少；M2.7技能/记忆/harness与权重更新分开，MLE最好/平均、GDPval图/Elo和24h图轴未知保留。
>
> **实际检查**：4配置/48模板案例34渲染14预期拒绝；空值None、name:null歧义、ID交换不变、BOS/EOS缺省有实证。合同最终poll截断，后句柄不存在，完整passed与SHA已核，未虚记退出0/重跑。原创Fraction算术一次退出0，64/1024穷举、K1/2/10/100选优分布；19指南Python块16过3缺逗号。0模型前向/反向/更新/API/工具/GPU/费用/依赖/新代理。CN正文未读，仅12代码映射。
>
> **直接下一步**：research/minimax-m2-followups-v1/model-candidate.md（8节6答案）与experiment-design.md（8节CPU至8GPU）已有；先原创可运行世界/评分/选择实验，再M2后续版本正式集成，继而M3/M3.1、采用多模态、其他家族/Datawhale与整书验收公开。设计未实现不算训练完成；未采用演示不扩张无关产品审计。B音频沿用户完整试听确认。
>
> **收尾**：575旧缓存SHA未变，docs/labs/tests未改，本批无网站构建/浏览器/预览。首LF/12558B历史尾/日志前缀/非MiniMax对象保护；持续私有commit/push，不提前公开/Pages/complete。
>
'''
p=R/'HANDOFF.md';s=p.read_bytes();i=s.index(b'\n')+1;writes[p]=s[:i]+note.replace('\n','\r\n').encode()+s[i:]
assert hashlib.sha256(writes[p][-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''

## 2026-10-23 MiniMax后续三版独立来源、合同与选择算例

父b3e6b384；三发布正文141/58/52行、三固定HF卡（品牌SVG略）与Git差异、13英文指南基线/差异、许可读完本批范围。109下载/164缓存，35/38静态图打开（33完整可读、2部分、3未看），演示视频/GIF与12中译正文不计已读。具体图文/深浅分数冲突、模板与配置边界、M2.7改进归因保留；详reading/minimax-m2-followups-v1.md。

一次4配置/48模板检查34渲染14预期拒绝；最终poll截断、句柄已消失，完整结果/SHA确认，退出码未知不伪记0。一次标准库精确算术退出0，64/1024有限世界和K1/2/10/100分布通过。19指南AST16过3缺逗号。0模型/GPU/API/实际工具/费用/依赖/代理；原准备断言、bs4探针、输出截断与映射盲点保留历史。

候选8节6答案、实验设计8节CPU至8GPU，尚待便携实现与正式集成；正式303+7未变，docs/labs/tests不改，不重复构建。575旧缓存和维护字节保护。下一原创选择实验，再M2后续/M3/M3.1/多模态/其他家族/Datawhale/完整首版验收公开。Goal active，B音频确认沿用，持续私有备份。
'''
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+log.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';s=p.read_bytes();i=s.index(b'\n')+1;note='\r\n> 2026-10-23续更：M2.1/2.5/2.7独立来源/35张静态图（2部分）/版本合同/精确选择算例及8节候选设计完成本批，正式仍303+7。下一可运行原创世界与选择实验、后续版本正式集成，再M3/M3.1/多模态/其他家族/Datawhale与整书完整验收公开。未采用演示及中译正文不计通读。详reading/minimax-m2-followups-v1.md。\r\n';writes[p]=s[:i]+note.encode()+s[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));o,n=json.JSONDecoder().raw_decode(s[a:]);b=a+n
for name in ['MiniMax-M2.1','MiniMax-M2.5','MiniMax-M2.7']:
    e=next(x for x in o['entries'] if x['name']==name)
    e['prior_state_before_followups']=e['state'];e['state']='independent_release_card_license_delta_static_media_and_bounded_contract_reading_done_with_explicit_unread_scope;formal_followup_pending'
    e['followup_research']={'reading':'reading/minimax-m2-followups-v1.md','source_reading':'minimax-m2-followups-v1/source-reading.json','media_reading':'minimax-m2-followups-v1/media-reading.json','acceptance':'minimax-m2-followups-acceptance-v1.json','candidate':'minimax-m2-followups-v1/model-candidate.md','design':'minimax-m2-followups-v1/experiment-design.md','unread':'demo_video_GIF,hero_images,CNguideprose;notallfamily latestcoverage','formal_integration':False}
o['state']='MiniMax01_M1_M2_formal_done_M21_M25_M27_research_done_bounded_scope_followup_formal_andlater_family_pending';o['next']='实现原创世界/评分/选择实验并接M2后续版本正式内容；继续M3/M3.1与采用多模态、一手源码、其他家族、Datawhale及整书验收公开。';o['reading_records'].append('reading/minimax-m2-followups-v1.md');o['last_checked']='2026-10-23'
lines=json.dumps(o,ensure_ascii=False,indent=2).splitlines();rep=lines[0]+''.join(nl+'    '+line for line in lines[1:]);new=s[:a]+rep+s[b:];assert new[:a]==s[:a] and new[a+len(rep):]==s[b:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_lf_insertion':True,'HANDOFF_tail_bytes':12558,'HANDOFF_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'implementation_log_prefix_preserved':writes[R/'research/implementation-log.md'].startswith((D/'before/research/implementation-log.md').read_bytes()),'non_MiniMax_prefix_suffix_preserved':True,'old_cache_files_unchanged':575})
writes[D/'content-check.json']=pack({'passed':True,'documents':content,'local_links_exist':True,'own_Python_AST_pass':True,'docs_labs_tests_unchanged':True,'three_display_equations':(D/'model-candidate.md').read_text(encoding='utf8').count('$$')==6})
for p,data in writes.items():
    assert not p.exists() or p.relative_to(R).as_posix() in maintenance
    p.write_bytes(data)
print(json.dumps({'passed':True,'new_sources':109,'cache_files':164,'old_cache_unchanged':575,'formal_content':303,'navigation':7,'candidate_sections':8,'answers':6,'design_sections':8,'goal':'active'},ensure_ascii=False))
