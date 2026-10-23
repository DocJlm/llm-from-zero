from pathlib import Path
import json,hashlib,gzip,re,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy3-primary-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
rows=[]
def note(name,status,scope,points):
 p=C/name;rows.append({**rec(p),'status':status,'scope':scope,'observations':points,'new_paper_full_read_credit':0,'new_Datawhale_credit':0})
for lang in ['README.md','README_CN.md']:
 note('Hy3-preview/'+lang,'full_text_read','Entire text, architecture/base tables, code and links; target images separately recorded',['80+1层、64Q/8KV/128显式头维；20项基座表与指令图不同。','192路由专家表不显示共享专家，需补HF配置；默认模式与部署脚本为入口，不是运行证据。','社区协议与April23发布身份；工具错误恢复/超参敏感需结合官方正文。'])
 note('Hy3/'+lang,'full_text_read','Entire text, architecture table, product metrics, code and links; images separately recorded',['同主要尺寸，后训练/反馈迭代而非已知新主骨干；FP8作为独立发布物。','中英标准差/variance措辞不等价；270专家四分制均分不等于胜率。','主模型80层+单MTP与服务推测2词元分别登记；不能由卡片证明全部生产训练。'])
for n in ['Hy3-preview','Hy3-preview-Base','Hy3','Hy3-FP8']:
 note('hf/'+n+'/config.json','full_text_read','All JSON fields',['首层Dense13312、专家1536；192路由+1共享Top8，Q投影8192不等于H4096。','route_norm、sigmoid、expert_bias与缩放只是配置声明，完整源码路径下一阶段核。']+(['FP8 static activation/KV与embedding/lm_head例外单列，不把dtype BF16当全部权重精度。'] if n.endswith('FP8') else []))
 note('hf/'+n+'/tokenizer_config.json','selected_metadata_read','Top-level flags, template presence/AST and selected added-token ID meanings; not all 818 descriptions read',['正式标记加:opensource；Base和指令边界不同。','model_max_length为巨大sentinel，模型context须看config而不是当无限上下文。'])
for n in ['Hy3','Hy3-preview']:
 note('hf/'+n+'/generation_config.json','full_text_read','All generation JSON fields',['EOS120025、pad120002与词表绑定；temperature0.9、top_p1仅为发布配置，不能自动推所有评测使用同样长度。'])
note('hf/Hy3/chat_template.jinja','full_text_read','Complete standalone Jinja source',['formal非法effort拒绝、工具默认preserved_thinking、fallback与raw_last_assistant分支。','参数须mapping；工具响应本身不含call id/name，需核外部关联路径。'])
mapping=json.loads((D/'duplicate-mapping.json').read_bytes())
for i,x in enumerate(mapping):
 x['differences_read']=True;x['reading_method']='full-read base plus all displayed difference hunks' if not x['identical_bytes'] else 'byte identity to already read formal template';x['new_full_read_credit']=False
 note(Path(x['other']).relative_to(C.relative_to(R)).as_posix(),'mapped_to_read_base',x['reading_method'],['差异或同字节已核；不重复计独立报告全文。'])
put(D/'duplicate-reading-review.json',mapping)
note('hf/Hy3-preview/embedded-chat-template.jinja','AST_mapped_to_read_source','Jinja parsed AST exactly matches fully read standalone preview; 96 matching renders; source formatting diff output truncated, not a fresh full-text read',['保留JSON嵌入字符串与外置文件字节差异；AST与有效渲染支持本范围相同语义。'])
note('hf/Hy3-preview-Base/embedded-chat-template.jinja','full_text_read','Complete one-line base source',['仅简单user/assistant串接与不同placeholder边界；不能沿用指令模型聊天模板语义。'])
note('Hy3/rl/README_CN.md','full_text_read','Complete Chinese guide including commands, tables, reported experiment and references; English guide not read',['固定verl/Megatron-Bridge版本，未执行128H20运行；TransferQueue未锁与镜像缺digest。','mini_batch参数单位、std开关是否完整DrGRPO、重算边界与实际曲线需要限定。'])
for n,chars,scope in [('hy3-preview',29420,'Readable copy consecutive character slices0:10000,10000:20000,20000:end after an earlier truncated attempt'),('hy3',5720,'Entire readable copy')]:
 p=C/'official'/(n+'-content.readable.txt');assert len(p.read_text(encoding='utf8'))==chars
 note('official/'+n+'-content.md','full_article_text_read',scope+'; URLs replaced by indexed links only; all prose and embedded text examples retained; video/docx targets not read',['发布日期与后台迁移时间分开；精选产品示例/证言不构成独立泛化证据。','逐题输入与评价条件缺失，不把产品百分比混为统一指标。'])
views={
 'Hy3/assets/benchmark.png':'12组正式图，部分双值单元格选自测值，非所有比较都以外部报告第一值为准。',
 'Hy3/assets/benchmark-appendix.png':'40行和脚注全部实际看；Hy3/preview两列转录。GitHub多ProgramBench脚注，主表未列同名行；TerminalV4flash52.58与官网52.6不同。',
 'Hy3-preview/assets/bench_stem.jpg':'6组图；HLE国内text-only/国外full-set不可同条件排名。',
 'Hy3-preview/assets/bench_context.jpg':'5组图，CL22.8/15.7和长文子集条件分开。',
 'Hy3-preview/assets/bench_agent_overview_v3.jpg':'4组时间图；Terminal2.0 54.4，WideSearch70.2，与正式回列另分身份。',
 'Hy3-preview/assets/bench_claw_agent.png':'WildClaw文字子集45.3与Claw pass^3 55.0，指标不同。',
 'Hy3-preview/assets/bench_claw_agent2.jpg':'Hy-Backend54.7、Hy-Vibe50.5、Hy-SWEMax30均内部题；新版Backend2.0不能替换旧行。',
 'official/images/hy3-preview-38.png':'30行及脚注实际看；Skills72与非思考SWE/Claw条件保留；Hy3/Hy2两列手录。',
 'official/images/hy3-10.png':'40行及脚注实际看，Hy3两列与GitHub图核；没有GitHub的ProgramBench脚注。',
 'Hy3/assets/rl-training.png':'6曲线面板；早期概率差超过.015、验证非单调，不从字段名唯一确认数据划分，不提取虚构精确日志。'
}
for name,obs in views.items():note(name,'image_actually_viewed','Full image via view_image; some large images resized in tool output; selected adopted numbers readable and recorded',[obs])
put(D/'image-reading-review.json',{'actually_viewed':[rec(C/x) for x in views],'count':len(views),'same_byte_additional_copy':rec(C/'official/images/hy3-8.png'),'same_as':'Hy3/assets/benchmark.png','not_viewed':['all other official image downloads','logos','demonstration videos','linked DOCX'],'all_media_of_articles_verified':False})
p=C/'official/hy2-wechat.html';b=p.read_bytes();b=gzip.decompress(b) if b.startswith(b'\x1f\x8b') else b;s=b.decode();assert '环境异常' in s and '完成验证' in s
put(D/'lineage-review.json',{'passed':True,'HY2_original_still_not_read':True,'HY2_response':rec(p),'verification_page':True,'no_access_control_bypass':True,'public_list_count':11,'public_list_same_bytes_as_previous':sha(C/'official/public-list.json')==sha(R/'.references/hunyuan-turbos-primary-v1/discovery/public-list-1.json'),'Hy4_scope':'Only GitHub web architecture excerpt and identity/tree metadata; full README, blog, code, images not read','Hy4_not_adopted_into_Hy3_candidates':True,'no_family_complete_claim':True,'articles':json.loads((D/'official-article-index.json').read_bytes()),'upstream_model_weights_downloaded':False,'upstream_source_executed':'Only fixed Jinja text rendering in immutable sandbox; no model/framework training code'})
previous=json.loads((R/'research/hunyuan-intake-v1/existing-reading-reconciliation.json').read_bytes());old=next(x for x in previous['records'] if 'models/Hy3/' in x['existing']['path'])
put(D/'Datawhale-reconciliation.json',{'existing':old,'new_credit':0,'now_primary_checked':['2026-07-06 release identity','declared Apache2 formal identity distinct frompreview','295B/21B/3.8B and explicitconfigshape'], 'still_unresolved_or_not_executed':['tutorial wrong downloaded path vsFP8 mount','served model/request and port mismatch','container digest/runtime validation','placeholder weather output not genuine inference']})
ledger=R/'research/reading/hunyuan-hy3-files-v1.jsonl'
with ledger.open('x',encoding='utf8',newline='\n') as f:
 for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
put(D/'reading-totals.json',{'records':len(rows),'full_GitHub_READMEs':4,'full_official_article_texts':2,'full_selected_configs':4,'full_RL_CN_guide':1,'actual_images':10,'new_full_papers':0,'new_Datawhale_credit':0,'unread_acquired_guides':['Hy3 finetune CN/EN','Hy3-preview train CN/EN','Hy3 RL EN'],'whole_repository_read':False,'model_execution':0,'full_multimedia_read':False})
print({'records':len(rows),'images_actually_viewed':10,'official_text_articles':2,'paper_credit':0,'Datawhale_credit':0})
