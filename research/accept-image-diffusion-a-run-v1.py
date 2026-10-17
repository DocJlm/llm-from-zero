"""Accept the finite A1 run and fourth draft section without claiming model/book completion."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib,json,re,subprocess

ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def ident(p):
 b=(ROOT/p).read_bytes();return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def verify(r):
 x=ident(r['path']);assert x['bytes']==r['bytes'] and x['sha256']==r['sha256'],r['path']
def append(p,t):
 path=ROOT/p;path.write_bytes(path.read_bytes()+('\n\n'+t.strip()+'\n').encode('utf-8'))

out=ROOT/'research/image-diffusion-a-run-acceptance-v1.json';assert not out.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
assert parent=='b85160f6a247fa438bfe55e4a13bc8c156e54d3b'
prior=read('research/image-diffusion-intake-acceptance-v1.json')
candidate='research/reading/multimodal-image-diffusion-course-candidate.md'
for r in prior['files']:
 if r['path']!=candidate:verify(r)
old=subprocess.check_output(['git','show','HEAD:'+candidate],cwd=ROOT)
new=(ROOT/candidate).read_bytes()
def reader(b):return re.sub(r'^> 制作状态：[^\r\n]*\r?\n\r?\n','',b.decode('utf-8').split('---',2)[2],count=1,flags=re.M)
assert reader(new).split('## 4. ',1)[0].rstrip()==reader(old).rstrip()
static=read('research/image-diffusion-candidate-static-v2.json');verify(static['candidate'])
frozen=read('research/image-diffusion-a-implementation-freeze-v1.json')
for r in frozen['files']:verify(r)
run_path='labs/108-image-diffusion/results/first-run-v1'
run=read(run_path+'/report.json')
assert run['passed'] and run['normal_passed']==run['normal_cases']==12 and run['rejection_passed']==run['rejection_cases']==17
assert run['checks']==1199 and run['error_count']==0
for r in run['files']:
 verify({'path':run_path+'/'+r['path'],'bytes':r['bytes'],'sha256':r['sha256']})
guard_path='labs/108-image-diffusion/results/cli-guards-v1'
guards=read(guard_path+'/report.json')
assert guards['passed'] and len(guards['checks'])==10 and all(r['passed'] and r['exit_code']==2 for r in guards['checks'])
for p,sha in guards['preserved_first_run_files'].items():assert ident(run_path+'/'+p)['sha256']==sha
saved=read('research/image-diffusion-a-saved-validation-v1.json');assert saved['passed'] and saved['quadrature_bins']==254 and not saved['calculator_rerun']

note='''## 2026-10-17：Lab108 A1首轮与扩散第4节

父b85160f6a247fa438bfe55e4a13bc8c156e54d3b，8ff1fb洁净。实现原创schema/core/verify/run四文件，A_IMPLEMENTATION补充有限合同；cf680c先冻结8源/材料文件并AST语法检查，再首次CLI运行：12/12正常、17/17预期拒绝、1199字段/数值/结构检查通过。实际报告SHA31812bfff0ff11bdc146a1f7192b98b4f1c7da8d24e1c857c327d981f72ea3c6，23产物含原件/六源副本/逐例结果。计算器不读参照，不导入TF/权重/随机采样/模型训练。

961c50核实际逐例输出并完成10项CLI预检保护，全部exit2且不产生目标输出，首轮23文件原SHA保持。A10的1045核对点主要是结构/对称/选定解析条件；6ec319追加只读独立积分，254内部bin最大差1.1709383462843448e−16，两个尾部另核，未重跑计算器。260b6b确认8冻结文件继续一致、仓库PRIVATE。

第4节4.1—4.11写成：联合路径、Jensen/ELBO差值、贝叶斯消去三项、固定/学习方差KL、噪声参数化及权重、真实A12/A09/A10数值、时间与像素分母、离散bin、条件/边缘score、clip边界。421dc3确认原1—3读者正文保持，新增两已读源与Lab108链接；d325a9/8fe3b4第4节全文复读。严格静态v2通过四节31小节、229公式53显示/7表/7来源/1正文内链、零warning；候选40564B/SHA55663a9ae03160c1366ec694f15f1dfa056ae3f5355b0142930292cc2bc7ca97。

具体范围见multimodal-image-diffusion-a-runtime-v1.md及image-diffusion-a-run-acceptance-v1.json。新论文/Datawhale全文0、新代理0、公开0；236内容+7导航/正式1611仍沿用原验收，本批无站点构建或浏览器。不要重复本A1及旧Lab106/107。下一步第5节U-Net/时间嵌入/形状预算，再DDIM等采用资料、第6—8/B/C/D/六解答/交互与正式1612；原全书/家族/带读/真实阅读/最终公开范围保持，Goal active，持续私有commit/push。
'''
append('research/implementation-log.md',note)
append('research/reading/multimodal-image-diffusion-intake-design-v1.md',note)
p=ROOT/'research/curriculum-multimodal.md';c=p.read_bytes().decode('utf-8')
prefix='> 2026-10-17续作进展：1612已到第1—4节31小节候选；Lab108 A1首次12正常/17拒绝、10项CLI保护和保存结果独立核对已完成。不是模型训练或完整章节。详见image-diffusion-a-run-acceptance-v1.json，下一步第5节结构/形状与后续训练采样资料及完整实验设计。\n>\n'
anchor='> 2026-10-17新增进展：';assert c.count(anchor)==1;c=c.replace(anchor,prefix+anchor,1);p.write_bytes(c.encode('utf-8'))

p=ROOT/'HANDOFF.md';b=p.read_bytes();marker='下方保留历史迁移记录。'.encode();suffix=b.split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-17，Lab108 A1首次运行与扩散第4节）**：Goal active。父b85160f6a247fa438bfe55e4a13bc8c156e54d3b，8ff1fb洁净。本轮1612候选到四节31小节，正式1612仍无；236内容+7导航/正式1611沿用已验收状态。
>
> **下一步**先读research/image-diffusion-a-run-acceptance-v1.json及reading/multimodal-image-diffusion-a-runtime-v1.md。继续第5节U-Net输入/输出、逐层形状、skip、时间嵌入、attention和参数/激活预算；继而接读DDIM等第6节采样采用的一手材料，闭合训练/EMA/恢复/采样协议与B/C/D完整资源设计，再第7—8/六解答/交互/全章/正式页。不重复本A1、旧语音/视频Lab或指标。
>
> Lab108原A_SPEC/a-inputs/a-reference保持，输入SHA1ad98c71267132703b58ee86a85b45ca34d7154a735361527e77a0d1f25c9a1f、参考SHAe09fbbd6c86787d471dad2e992b3c1cf53daf80950e9d406198ad47f33c2e76d。原actual_results=null是执行前材料字段，实际运行另存，不能再说“Lab108尚无运行器/未执行”。schema/core/verify/run与A_IMPLEMENTATION的8冻结文件在首轮后未变。
>
> cf680c首轮exit0，results/first-run-v1有23文件，12/12正常、17/17预期拒绝、1199字段/数值/结构核对；实际报告SHA31812bfff0ff11bdc146a1f7192b98b4f1c7da8d24e1c857c327d981f72ea3c6。961c50十CLI保护全exit2且首轮产物SHA不变。A10原1045点不等1045独立实验；6ec319另对254内部概率作只读Simpson积分，最大差1.1709383462843448e−16，两尾另核，不重跑计算器。没有TF导入、模型/训练、随机采样或云费。
>
> 第4节完整11小节包含ELBO与KL差值、三个项、固定方差常数、噪声权重、t=1离散bin、时间sum/mean、像素分母、score条件平均及clip边界；真实A12/A09/A10算术接入，不假称模型效果。d325a9/8fe3b4全文作者复读。421dc3静态v2通过229公式53显示/7表/7来源/1正文内链/零warning。当前候选research/reading/multimodal-image-diffusion-course-candidate.md为40564B/SHA55663a9ae03160c1366ec694f15f1dfa056ae3f5355b0142930292cc2bc7ca97，原1—3读者正文保持。
>
> DDPM正式12页+补充13页仍沿用完整图文阅读；代码1e0dceb3b3495bbe19116a5e1b3596cd0706c543为8全文1279行+TPU wrapper1—235/390—515共361行，合计1640含README/requirements。另一个diffusion_utils.py299行仍未读。没有根LICENSE，不vendor原代码。原16资产100147764B/53派生/25阅读辅助保持，原默认编码失败保留。新论文/Datawhale全文计数本轮0；旧两Notebook图片附件视觉缺口仍在，不抹掉。
>
> 1611及七交互见video-integration-acceptance-v1.json，正式文件166378B/SHAbf4875fcbb63031c62f9db364af27d7594429f688315e01d73b701196def8de2不变。旧Lab106/107和失败不重跑，D114模型作业仍未执行；Qwen视频报告保持20/42页。HANDOFF历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2不改。
>
> 潜空间/流匹配、图像视频生成、统一多模态、综合证据、17编、家族、原文带读、真实Datawhale阅读及完整首版公开范围均保持。旧1503—1514代理授权不外推16编，本批无新代理。持续私有commit/push，完整验收后才公开，Goal active。

'''
p.write_bytes(top.encode('utf-8')+marker+suffix)

changed=['HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md',candidate,
 'research/reading/multimodal-image-diffusion-intake-design-v1.md','research/reading/multimodal-image-diffusion-a-runtime-v1.md',
 'labs/108-image-diffusion/schema.py','labs/108-image-diffusion/core.py','labs/108-image-diffusion/verify.py','labs/108-image-diffusion/run.py',
 'labs/108-image-diffusion/A_IMPLEMENTATION_V1.md','labs/108-image-diffusion/README.md',
 'research/check-image-diffusion-a-cli-v1.py','research/check-image-diffusion-a-saved-v1.py','research/check-image-diffusion-candidate-v2.mjs',
 'research/image-diffusion-a-implementation-freeze-v1.json','research/image-diffusion-a-saved-validation-v1.json',
 'research/image-diffusion-candidate-static-v2.json','research/accept-image-diffusion-a-run-v1.py']
changed+=sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/'labs/108-image-diffusion/results').rglob('*') if p.is_file())
prior_preserved=[r for r in prior['files'] if r['path'] not in set(changed)]
for r in prior_preserved:verify(r)
assert not subprocess.check_output(['git','diff','--name-only','HEAD','--','docs','labs/106-speech-generation','labs/107-video-time-evidence'],cwd=ROOT)
receipt={'scope':'Lab108 A1 finite CPU arithmetic and1612 section4 author draft review, not a model, wholechapter, independent-agent or public-site acceptance',
 'created_at':datetime.now(timezone.utc).isoformat(),'parent':parent,'previous_goal_turn_classification':'progress','goal_status':'active','published':False,
 'private_repository_evidence':'260b6b PRIVATE/main','pre_execution_freeze':ident('research/image-diffusion-a-implementation-freeze-v1.json'),
 'first_run':{'tool':'cf680c','exit_code':0,'report':ident(run_path+'/report.json'),'normal_passed':12,'rejections_passed':17,'field_numeric_structure_checks':1199,'files':23},
 'CLI_guards':{'tool':'961c50','checks':10,'all_exit2':True,'report':ident(guard_path+'/report.json'),'first_run_files_unchanged':23},
 'saved_result_validation':{'tool':'6ec319','report':ident('research/image-diffusion-a-saved-validation-v1.json'),'interior_quadrature_bins':254,'max_absolute_difference':saved['quadrature_max_absolute_difference'],'calculator_rerun':False},
 'candidate':static['candidate'],'static':static,'reader_sections1to3_preserved':True,'new_section4_author_reads':['d325a9','8fe3b4'],
 'wholechapter_complete':False,'formal1612_exists':False,'site_pages':{'content':236,'navigation':7},'site_build_or_browser_this_turn':False,
 'new_paper_or_Datawhale_full_readings':0,'new_agents':0,'model_weights_downloads_training_cloud_spending':False,
 'prior_intake_acceptance':ident('research/image-diffusion-intake-acceptance-v1.json'),'prior_bound_files_preserved':prior_preserved,
 'frozen_A_files_unchanged':frozen['files'],'formal1611_unchanged':ident('docs/zh-cn/course/16-multimodal/video-time-evidence.md'),
 'handoff_history':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},
 'next':['Write1612 section5 network/time embedding/shape/budget explanations','Read adopted DDIM and further training/sampling sources; finish B/C/D designs, sections6-8, six answers and interactions',
         'Keep all remaining multimodal/part17/families/guided-readings/Datawhale/fullbook/public-site requirements'],
 'files':[ident(p) for p in changed],'staged_validation':{'expected_files_with_receipt':len(changed)+1,'require_index_exact_bytes':True,'exclude_upstream_snapshots_dependencies_credentials':True}}
with out.open('x',encoding='utf-8') as f:json.dump(receipt,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'stage_files':len(changed)+1,'prior_bound_files_preserved':len(prior_preserved),'normal':12,'rejections':17,'CLI_guards':10,'candidate_bytes':static['candidate']['bytes'],'goal':'active'}))
