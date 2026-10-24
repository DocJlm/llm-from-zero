from pathlib import Path
import json,hashlib,copy,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
assert not (R/'research/hunyuan-image-formal-acceptance-v1.json').exists()
for name in ['content-check-v1','preservation-check','browser-states-v2','browser-layout-v2','browser-search-v1','browser-reader-v2','download-check','http-check']:
    assert read(D/(name+'.json'))['passed'],name
for name in ['tests-v1','build-v1','build-v2']:assert read(D/(name+'.status.json'))['exit_code']==0
assert 'closed' in (D/'browser-close-final.log').read_text(encoding='utf8')
assert (D/'preview-status-v2.json').exists() and read(D/'preview-stop-final.json')['stopped']
for name in ['browser-states-v2','browser-layout-v2','browser-reader-v2']:
    data=read(D/(name+'.json'));errors=data.get('errors')
    if errors:
        assert not errors['errors'] and not errors['console'],(name,errors)
        for event in errors['failed']:
            assert name=='browser-reader-v2' and event['url']=='http://127.0.0.1:4211/llm-from-zero/labs/151-preserve-edits/preserve-edits-complete-cpu-v1.zip' and event['failure']['errorText']=='net::ERR_ABORTED'
            assert read(D/'download-check.json')['passed']
dump(D/'browser-error-classification.json',{'unexpected_browser_errors':0,'download_navigation_aborted_into_successful_download':read(D/'browser-reader-v2.json')['errors']['failed'],'actual_download_hash_and_all_members_verified':'download-check.json'})
nav=read(D/'navigation-fix.json');assert sha(R/nav['path'])==nav['after_sha256'];assert (R/nav['path']).read_bytes()==(D/'before'/nav['path']).read_bytes()+nav['addition'].encode()
pres=read(D/'preservation-check.json');pres['navigation_delta_after_initial_check']={'path':nav['path'],'before_sha256':nav['before_sha256'],'after_sha256':nav['after_sha256'],'append_only':True};pres['scope_note']='Original full preservation check retained; subsequent source change is the byte-verified tablet navigation CSS append. No neural reruns.';dump(D/'preservation-final.json',pres)
pages=['docs/zh-cn/models/hunyuan-image.md','docs/zh-cn/papers/hunyuan-dit.md','docs/zh-cn/papers/hunyuan-image30.md','docs/zh-cn/labs/preserve-edits.md']
for p in pages:
    row=next(x for x in read(D/'content-check-v1.json')['new_pages'] if x['path']==p);assert sha(R/p)==row['sha256']
screens=[]
for name in ['browser-layout-v2','browser-reader-v2','lab-bottom-visual']:
    for rel in read(D/(name+'.json')).get('screenshots',[]):
        src=R/rel;dst=D/'browser-final'/src.name;dst.parent.mkdir(exist_ok=True);shutil.copyfile(src,dst);screens.append({'path':dst.relative_to(R).as_posix(),'sha256':sha(dst)})
src=R/'output/playwright/hunyuan-image-formal/search-recovery.png';dst=D/'browser-final/search-recovery.png';shutil.copyfile(src,dst);screens.append({'path':dst.relative_to(R).as_posix(),'sha256':sha(dst)})
dump(D/'browser-screenshots.json',screens)
reading='''# 混元图像四正式页：采用与阅读记录

2026-10-24，接399c4ff7。三份既有候选转换为正式模型/两篇带读，新增Lab151完整阅读页。四页各八节、六份答案；Lab完整九节设计可展开。作者核对了形状、掩码、缓存、扩散v与线性flow、评价分母、包内命令和真实失败图的叙述。

本批没有新增原文通读或Datawhale阅读信用。沿用hunyuan-image-primary-v1、hunyuan-image-code-v1、preserve-edits-core/recovery-v1的实际阅读范围；未读Taylor缓存、Image2.1独立报告和Image3.5未知仍保持。原图、论文示意、公开源码夹具和原创模型不混报。

交互独立参考192形状、5论文块查询、54公开夹具查询阶段和144Lab条件状态；浏览器395状态通过。公开27×27矩阵逐项对固定源码旧结果，Lab解释PAD与变化前缀，字节量不是峰值显存。374测试、六显示公式、40正文内链和两次正式构建通过。

实际浏览器32明暗/22px布局、24答案、九设计节、搜索、四篇收藏/进度刷新、复制、互链、移动导航、5223成员下载核对，详独立JSON。768px旧导航挤出容器，临时样式验证后只追加6px菜单间距规则；新构建再次验收。初次闭合details读取、服务未就绪、包目录前缀和许可文件名错误均保留，未改写成首遍通过。

README中三组各4条单步加clean专属2条oracle第二步、4条rollout步骤的总数澄清；18主要输出仍质量全0，8cached是重复执行对照。下载包只有README与旧已包外执行版本不同，其余5222成员、运行源和数据保持。本批0神经调用、0优化更新、0GPU/API/权重/依赖/新代理/费用。完整三种子学习和多GPU仍是设计。

Goal active，正式341内容+7导航不表示整书完成。所有其他家族、多模态、17方向、Datawhale真实逐篇阅读和公开站点验收继续，下一见hunyuan-image-formal-v1/adoption-next.md。原私有仓库持续备份，首版验收前不公开。
'''
(R/'research/reading/hunyuan-image-formal-v1.md').write_text(reading,encoding='utf8',newline='\n')
inbox=R/'research/model-source-inbox.json';raw=inbox.read_bytes().decode('utf8');original=json.loads(raw);d=copy.deepcopy(original);family=next(x for x in d['families'] if x['family']=='混元 Hunyuan');entry=next(x for x in family['entries'] if x['name']=='图像生成')
entry.update(state='four_formal_image_pages_interactions_download_and_bounded_local_acceptance_done_full_family_pending',next='按hunyuan-image-formal-v1/adoption-next.md继续混元视频/声音与其他既定范围；完整学习/GPU保留设计。',recovery_reading=entry['reading'],reading='reading/hunyuan-image-formal-v1.md',recovery_acceptance=entry['acceptance'],acceptance='hunyuan-image-formal-acceptance-v1.json',formal_integration=True,new_neural_calls=0)
entry['original_lab_runtime']['formal_integration']=True;entry['formal']={'pages':pages,'interactions':2,'download_assets':67,'content_count':341,'navigation':7,'whole_book_complete':False,'public_release':False}
family['state']='language_OCR_image_formal_done_remaining_multimodal_and_full_book_pending';family['next']='混元视频与声音关键原文，再三维/世界/专用方向及所有已批准家族、Datawhale、17方向和完整首版公开验收。';family['reading_records'].append('reading/hunyuan-image-formal-v1.md')
marker=raw.index('"family": "混元 Hunyuan"');start=raw.rfind('{',0,marker);old,used=json.JSONDecoder().raw_decode(raw[start:]);assert old==next(x for x in original['families'] if x['family']=='混元 Hunyuan')
nl='\r\n' if '\r\n' in raw else '\n';replacement=json.dumps(family,ensure_ascii=False,indent=2).replace('\n',nl+'    ');new=raw[:start]+replacement+raw[start+used:];assert json.loads(new)==d;inbox.write_bytes(new.encode('utf8'))
dump(D/'inbox-update.json',{'only_family':'混元 Hunyuan','outside_family_bytes_preserved':True,'other_families_equal':all(a==b for a,b in zip(original['families'],d['families']) if a['family']!='混元 Hunyuan')})
note='''
> **最新续作定位（混元图像/Lab151四正式页完成）**：2026-10-24，Goal active，父399c4ff7。models/hunyuan-image、papers/hunyuan-dit/image30、labs/preserve-edits，两原创交互与67资源完成本地验收；正式341内容+7导航（180课程/44模型/54带读/62实验/1资源）。见reading/hunyuan-image-formal-v1.md和hunyuan-image-formal-acceptance-v1.json。
>
> **验证与边界**：374测试/两构建、395实际交互状态、32明暗22px布局、24答案/9设计节/6公式、搜索/四收藏进度/3复制/4互链/移动导航/实际下载5223成员通过。768px旧顶部导航溢出经6px间距修复并新构建验收。Lab151仅README澄清18条组成，运行源与其余5222包成员不变；当前18输出质量全0，完整学习与GPU仍设计，本批0神经。
>
> **直接下一**：按hunyuan-image-formal-v1/adoption-next.md进入混元视频与声音关键一手资料，继续其余多模态/专用/全部家族/Datawhale/17方向/整书验收公开。2923缓存/65历史/28候选锁/旧Lab与5223当前Lab151文件/303张量保持，11可逆互链；首次错误记录保留。旧试听与审阅授权不扩。自有Playwright与预览已关且终态，旧Chrome隔离空白页仍未知。私有备份，未公开/complete。
>

'''
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    p=R/rel;b=p.read_bytes();idx=b.index(b'\n')+1;p.write_bytes(b[:idx]+note.encode()+b[idx:])
p=R/'research/implementation-log.md';p.write_bytes(p.read_bytes()+('\n\n## 2026-10-24 混元图像正式集成\n'+note).encode())
sources=pages+['docs/.vitepress/theme/components/ImageLatentPathLab.vue','docs/.vitepress/theme/components/ImageConditionMaskLab.vue','docs/.vitepress/theme/utils/image-generation.mjs','docs/.vitepress/theme/index.js','docs/.vitepress/theme/style.css','docs/.vitepress/theme/data/catalog.json','tests/image-generation.test.mjs','labs/151-preserve-edits/README.md']+[x['path'] for x in read(D/'integration.json')['backlinks']]+[p.relative_to(R).as_posix() for p in (R/'docs/public/labs/151-preserve-edits').rglob('*') if p.is_file()]
lock=[{'path':p,'bytes':(R/p).stat().st_size,'sha256':sha(R/p)} for p in sorted(set(sources))];dump(D/'final-source-lock.json',lock)
out={'date':'2026-10-24','parent_commit':'399c4ff7e85785b4f8630de0034c08268277cab7','goal':'active','passed_bounded_formal_acceptance':True,'formal_content':341,'navigation':7,'new_pages':pages,'interactions':2,'download_assets':67,'tests':374,'builds':2,'browser_states':395,'layout_combinations':32,'font_size':22,'answers':24,'nested_design_sections':9,'strict_display_formulas':6,'search_queries':5,'favorites_and_progress':4,'code_copies':3,'crosslinks':4,'download_members':5223,'new_neural_calls':0,'GPU':False,'new_agents':0,'new_dependencies':0,'inference_APIs':0,'fees':0,'new_Datawhale_credit':0,'full_learning_completed':False,'whole_book_complete':False,'family_complete':False,'public_release':False,'browser_and_preview_closed':True,'old_Chrome_blank_closure':'unknown','source_lock':{'path':(D/'final-source-lock.json').relative_to(R).as_posix(),'files':len(lock),'sha256':sha(D/'final-source-lock.json')},'next':'hunyuan-image-formal-v1/adoption-next.md','evidence':{}}
for name in ['content-check-v1.json','preservation-final.json','browser-states-v2.json','browser-layout-v2.json','browser-search-v1.json','browser-reader-v2.json','download-check.json','http-check.json','navigation-fix.json','visual-review.json']:
    out['evidence'][name]={'path':(D/name).relative_to(R).as_posix(),'sha256':sha(D/name)}
dump(R/'research/hunyuan-image-formal-acceptance-v1.json',out);dump(R/'research/manifests/hunyuan-image-formal-v1.json',{'source_lock':out['source_lock'],'no_new_primary_reading':True,'fixed_sources':'hunyuan-image-primary-v1 and hunyuan-image-code-v1','assets':read(D/'assets.json')['archive']})
print({'accepted_pages':4,'content':341,'source_lock':len(lock),'public':False})
