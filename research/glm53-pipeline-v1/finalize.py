from pathlib import Path
from importlib.metadata import version
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/glm53-pipeline-v1'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,j):
 assert not p.exists(),p
 p.write_bytes((json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode())
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent=='a5b9fb3291aadc89dac70d6c13edaf0674f5f4a5'
baseline={k:version(k) for k in ['transformers','huggingface-hub','tokenizers','safetensors','torch','torchvision']}
assert baseline=={'transformers':'4.57.3','huggingface-hub':'0.36.0','tokenizers':'0.22.1','safetensors':'0.7.0','torch':'2.9.1+cpu','torchvision':'0.24.1+cpu'}
sources=read(D/'source-inventory.json');assert len(sources)==3136
for row in sources:assert sha(R/row['path'])==row['sha256'],row['path']
manifest=read(R/'research/manifests/glm53-pipeline-v1.json')
assert sha(C/'transformers.zip')==manifest['archive_sha256'] and manifest['status']==200
tokenizer=read(D/'tokenizer-acquisition.json')
assert sha(R/tokenizer['path'])==tokenizer['sha256'] and tokenizer['status']==200
for row in tokenizer['copied_fixed_files']:assert sha(C/'tokenizer'/row['name'])==row['sha256']
load=read(D/'config-load.json');assert len(load['results'])==4 and all(r['passed'] for r in load['results'])
for row in load['results']:
 assert row['layer_types'].count('linear_attention')==34 and row['layer_types'].count('indexed_attention')==11
 assert row['index_kpool']==4 and row['hidden_size']==row['vision_out_hidden_size']==4096
tiny=read(D/'tiny-pipeline.json');real=read(D/'real-processor.json');cache=read(D/'cache-boundaries.json');expansion=read(D/'video-expansion.json')
assert tiny['passed'] and len(tiny['rows'])==7 and len(cache['rows'])==3 and all(r['passed'] for r in cache['rows'])
assert len(real['rows'])==6 and [r['name'] for r in real['rows'] if not r['passed']]==['video-generate-beams2']
assert len(expansion['rows'])==3 and expansion['rows'][0]['matches_expected']
assert expansion['rows'][1]['observed_feature_lengths']['video']==[]
assert expansion['rows'][2]['observed_feature_lengths']['video']==[]
assert tiny['calls']['model_forwards']+real['calls']['model_forwards']+cache['model_forwards']==37
assert tiny['calls']['vision_forwards']+real['calls']['vision_forwards']==12
assert tiny['calls']['text_forwards']+real['calls']['text_forwards']+cache['model_forwards']==35
assert tiny['calls']['backwards']==1
static=read(D/'content-checks.json');assert static['passed'] and len(static['rows'])==3
for row in static['rows']:assert sha(R/row['path'])==row['sha256']
install=read(D/'dependency-install.json');assert len(install['install'])==19
assert not subprocess.check_output(['git','diff','--name-only','--','docs','labs'],cwd=R).strip()
assert subprocess.check_output(['git','check-ignore',str(C/'source/src/transformers/__init__.py')],cwd=R).strip()
acceptance={'parent_commit':parent,'date':'2026-10-23','scope':'fixed-source reading and small random model pipeline study',
 'research_evidence_reviewed':True,'all_runtime_paths_passed':False,'known_runtime_failures':['video beam2 empties precomputed features in this fixed source'],
 'reading':read(D/'reading-summary.json'),'archive_http200':True,'tokenizer_http200':True,
 'source_files_SHA256_reverified':3136,'upstream_source_bytes_unchanged':True,'base_environment_versions_unchanged':baseline,
 'new_isolated_dependency_distributions':19,'published_config_loads':4,
 'random_model_instances':3,'instance_parameter_counts':[81470,10028606,81470],
 'full_small_model_forward_entries':37,'completed_model_forwards':35,'expected_image_count_rejection':1,'video_beam_forward_failure':1,
 'vision_forward_calls':12,'text_forward_calls':35,'backward_calls':1,'gradient_tensors':121,'positive_vision_gradient_tensors':25,
 'direct_beam_expansion_method_calls':3,'real_processor_calls':2,'chat_template_calls':2,
 'optimizer_steps':0,'GPU_calls':0,'released_model_weights_loaded':False,'released_model_weights_downloaded':False,
 'video_file_decoding_or_frame_sampling_executed':False,'fees':0,'new_agents':0,'static_content':static,
 'formal_content_unchanged':288,'navigation':7,'public_release':False,'goal_status':'active',
 'full_edition_acceptance':False,'no_live_browser_preview_or_CPU_commands':True}
save(R/'research/glm53-pipeline-acceptance-v1.json',acceptance)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
text='''

> **最新续作定位（Flash配置/缓存/视觉链路）**：2026-10-23，Goal active，父a5b9fb32。固定Transformers 360d22e2（代码5.21.0.dev0）补完模型2372行/图像322行/视频425行累积阅读；10条范围账。4次真实发布配置加载通过，基类旧名映射关闭deepseek_sparse_attention静态疑点。链路伴读8节6答案/GLM候选已更新，正式仍288内容+7导航。见research/reading/glm53-pipeline-v1.md及glm53-pipeline-acceptance-v1.json。
>
> **真实执行**：3个随机小模型实例（81470/10028606/81470参数），37完整模型入口/35完成；2次分别为预期图片数拒绝和视频beam2错误。12视觉/35文本调用、1反向/121梯度张量，0优化器/GPU/费用/新代理。真实模板2次/处理器2次，65/66/129长度缓存跨64边界与批重排通过；源码未改、未下发布模型权重。
>
> **已知失败与边界**：真实视频预处理把video标记展开成image帧位置；beam扩展仍数原video标记，复制为空并在cat报错。单束通过；直接扩展3例中图片成功，视频/混合批视频失败。保留具体版本限制，不称所有部署路径通过；文件视频解码/实际抽帧/语义/GPU后端未验证。
>
> **环境与下一步**：固定源码归档3136文件仅建索引，未批量记通读；20MB tokenizer只运行加载。19包安装在ignored独立target，旧4.57.3等核心版本不变。下一原创IndexPool Lab133，然后GLM53/SAO134/mHC135正式导航/交互/实验包/浏览器验收；全家族/多模态/Datawhale正文Notebook练习媒体/全书范围保留，B音频确认沿用。
>
> **收尾**：全部CPU命令终态已收，无预览/浏览器或待poll；源3136文件SHA复核未改，源码/依赖/分词器ignored。维护首LF/历史12558B尾/日志前缀及非GLM对象保护，持续私有commit/push；完整首版验收前不公开、不启Pages、不标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();n=old.index(b'\n')+1;add=text.replace('\n','\r\n').encode()
p.write_bytes(old[:n]+add+old[n:]);assert p.read_bytes()[n+len(add):]==old[n:]
assert hashlib.sha256(p.read_bytes()[-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';old=p.read_bytes()
text='''

## 2026-10-23 Flash固定配置、缓存与视觉链路

父a5b9fb32。固定360d22e2归档HTTP200/3136源码文件SHA复核，三份模型相关文件补完累积通读，基础设施只选定范围；20MB分词器HTTP200且实际加载，不授全词表通读信用。10条范围账，无新论文/Datawhale信用。19包独立target安装，旧环境4.57.3/hub0.36/tokenizers0.22.1等保持。

4次真实配置加载把deepseek_sparse_attention经基类映射为indexed_attention，34/11层、池4，关闭旧静态疑点。3随机小模型/37完整模型入口（35完成、1预期图片数拒绝、1视频beam2失败），12视觉/35文本调用、1反向121梯度张量，0优化器/发布权重/GPU/费用/新代理。短串缓存与65/66/129跨64边界、左pad、批重排通过，误差最大约1.05e-7。

发布模板/真实分词器/处理器接通图片16和预解码视频32视觉位置；视频单束通过而双束失败。直接扩展3例定位原video标记消失导致特征空列表，不改上游或掩盖失败，不写全面部署通过。文件解码、实际抽帧、模型语义、生产kernel不在证据范围。

链路伴读8节6答案，GLM候选补配置/缓存/视频边界；三文档13本地文件链接结构检查通过。正式288内容+7导航不变，下一原创IndexPool133及GLM53/SAO134/mHC135正式导航、交互、实验包和浏览器验收；全家族/多模态/Datawhale/整书范围继续。

全部命令终态，无浏览器/预览；首LF/历史尾/日志前缀/非GLM对象保护，B听核沿用，持续私有备份。详reading/glm53-pipeline-v1.md、glm53-pipeline-acceptance-v1.json。Goal active。
'''
p.write_bytes(old+text.replace('\n','\r\n').encode());assert p.read_bytes().startswith(old)
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();n=old.index(b'\n')+1
add='\r\n> 2026-10-23续更：Flash固定配置4次实际加载及随机小模型缓存/图片/预解码视频链路已核，视频多束已知失败如实保留；正式仍288内容+7导航。下一原创IndexPool133及GLM53/SAO134/mHC135正式集成，其他全书范围不变。详reading/glm53-pipeline-v1.md。\r\n'.encode()
p.write_bytes(old[:n]+add+old[n:]);assert p.read_bytes()[n+len(add):]==old[n:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n'
start=s.rfind('{',0,s.index('"family": "GLM"'));obj,length=json.JSONDecoder().raw_decode(s[start:]);end=start+length
entry=next(x for x in obj['entries'] if x['name']=='GLM-5.3 and GLM-5.3-Flash selected primary research')
entry['state']='primary_SAO_mHC_and_bounded_config_cache_vision_checked_known_video_beam_failure_formal_pending'
entry['pending']='original IndexPool Lab133 and formal integration;unread linked media/full family scope;fixed backend video multi-beam limitation retained'
entry['pipeline_followup']='reading/glm53-pipeline-v1.md'
obj['entries'].append({'name':'Flash fixed configuration cache vision pipeline','state':'bounded_random_models_checked_video_beam2_known_failure_not_all_runtime_paths_passed',
 'url':'https://github.com/huggingface/transformers/tree/360d22e2d1183af882ad437bfc74ce3337065f5d',
 'source_manifest':'manifests/glm53-pipeline-v1.json','reading_record':'reading/glm53-pipeline-v1.md',
 'acceptance':'glm53-pipeline-acceptance-v1.json','study':'research/glm53-pipeline-v1/pipeline-study.md',
 'execution':'4 actual config loads;37 random small model forward entries/35 complete;1 backward;real processor image/video;known beam2 error',
 'pending':'original IndexPool133;formal integration;document specific backend limitation;no production weight/GPU claims'})
obj['reading_records']+=['reading/glm53-pipeline-v1.md','reading/glm53-pipeline-files-v1.jsonl']
obj['next']='原创IndexPool Lab133；GLM53/SAO134/mHC135及链路解释正式导航、交互、实验包和浏览器验收。固定视频多束限制保留；全家族/多模态/旧新媒体/Datawhale与全书验收继续。'
lines=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();rep=nl.join([lines[0]]+['    '+x for x in lines[1:]])
p.write_bytes((s[:start]+rep+s[end:]).encode());assert p.read_bytes().startswith(s[:start].encode()) and p.read_bytes().endswith(s[end:].encode())
save(D/'maintenance-preservation.json',{'handoff_historical_tail_sha256':hashlib.sha256((R/'HANDOFF.md').read_bytes()[-12558:]).hexdigest(),
 'handoff_first_LF_only_insertion':True,'implementation_old_prefix_preserved':True,'inbox_outside_GLM_preserved':True,
 'remaining_first_LF_only_insertion':True,'GLM_candidate_old_bytes_preserved':True})
print(json.dumps({'research_evidence_reviewed':True,'all_runtime_paths_passed':False,'forward_entries':37,
 'completed_forwards':35,'backwards':1,'formal_content_unchanged':288,'goal':'active'}))
