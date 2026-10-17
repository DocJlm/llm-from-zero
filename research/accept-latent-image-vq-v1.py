"""Receive VQ primary reading, finite gradient checks, and candidate section2."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PARENT = '438dc84710f269d0df256299a66e3de69509cd20'
OUT = 'research/latent-image-vq-acceptance-v1.json'
LEDGER = 'research/reading/multimodal-latent-image-vq-v1-ledger.json'


def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))


def ident(p):
    b=(ROOT/p).read_bytes()
    return dict(path=p,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def verify(r):assert ident(r['path'])=={k:r[k] for k in ('path','bytes','sha256')},r['path']


def dump(p,r):(ROOT/p).write_bytes((json.dumps(r,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))


assert not (ROOT/OUT).exists() and not (ROOT/LEDGER).exists()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==PARENT
assert not subprocess.check_output(['git','diff','--name-only','HEAD','--','docs','labs'],cwd=ROOT)
assert not any((ROOT/'labs').glob('109-*'))
manifest_path='research/manifests/multimodal-latent-image-vq-primary-v1.json'
m=read(manifest_path);assert m['complete'] and not m['failures'] and sum(m['page_counts'].values())==47
for row in m['files']+m['derived']:verify(row)
index={r['path']:r for r in m['files']+m['derived']}
note_path='research/reading/multimodal-latent-image-vq-v1.md'
note=(ROOT/note_path).read_text(encoding='utf-8')
sources=[]
for title,next_title,stem,count in [
 ('VQ-VAE 10页逐页观察','VQGAN正式11页逐页观察','vqvae-nips2017',10),
 ('VQGAN正式11页逐页观察','VQGAN补充26页逐页观察','vqgan-cvpr2021',11),
 ('VQGAN补充26页逐页观察','本章采用与接续','vqgan-cvpr2021-supp',26)]:
    block=note.split('## '+title,1)[1].split('## '+next_title,1)[0]
    rows=re.findall(r'^\| (\d+) \| (.+) \|$',block,re.M)
    assert [int(n) for n,_ in rows]==list(range(1,count+1))
    base='.references/multimodal-latent-image/vq-primary-v1/'+stem
    pages=[]
    for n,observation in rows:
        assert len(observation)>30
        pages.append(dict(page=int(n),text=index[base+f'/page-{int(n):02}.txt'],rendered_image=index[base+f'/page-{int(n):02}.png'],
            status='text_and_page_image_actually_read',observation=observation))
    sources.append(dict(source=index[base+'.pdf'],status='full_text_and_all_page_images_read',pages=pages))
dump(LEDGER,dict(created_at=datetime.now(timezone.utc).isoformat(),reader='root',human_observations=ident(note_path),acquisition=ident(manifest_path),
    sources=sources,new_pdf_pages_read=47,new_page_images_viewed=47,works=2,pdfs=3,
    author_code_read_or_executed=False,external_audio_video_played=False,lpips_primary_read=False,new_datawhale_credit=False,cited_papers_counted_as_read=False))
finite_path='research/latent-image-vq-check-v1.json';finite=read(finite_path);verify(finite['source'])
assert finite['passed'] and finite['check_count']==28 and all(c['passed'] for c in finite['checks'])
static_path='research/latent-image-section2-static-v2.json';static=read(static_path);verify(static['candidate'])
assert static['math']==225 and static['display_math']==48 and static['subsections']==35 and static['completed_sections']==2
assert not static['warnings'] and static['section1_body_preserved'] and static['formal_page_absent']
candidate=static['candidate']['path']
mutable={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md','research/reading/multimodal-latent-image-intake-v1.md',candidate}
prior_path='research/latent-image-vae-cfg-acceptance-v1.json';prior=read(prior_path)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[ident(prior_path)] if r['path'] not in mutable}
for row in preserved.values():verify(row)
for letter,count in [('b',60),('c',28),('d',102)]:
    jobs=read(f'labs/108-image-diffusion/{letter}-plan-v1.json')['jobs']
    assert len(jobs)==count and all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
assert read('labs/108-image-diffusion/d-bindings-v1.json')['runtime_satisfied'] is False

intake_path='research/reading/multimodal-latent-image-intake-v1.md';f=ROOT/intake_path;s=f.read_bytes().decode('utf-8')
current='最新状态（2026-10-18，父438dc847）：VQ-VAE10页、VQGAN正式11+补充26共47页全部实际图文阅读，28项CPU固定张量/解析核对通过。候选第1—2节共35小节，225公式/48显示式严格静态通过；第1节正文保持。第3—8节、六答案、Lab109完整设计、交互与正式页仍待完成。接收`../latent-image-vq-acceptance-v1.json`；LPIPS独立原文及作者代码/许可接着核，Goal active。'
s,n=re.subn(r'^最新状态[^\n]+',current,s,count=1,flags=re.M);assert n==1
s=s.replace('最新阅读以`multimodal-latent-image-vae-cfg-v1.md`及ledger为准。','最新阅读以`multimodal-latent-image-vae-cfg-v1.md`、`multimodal-latent-image-vq-v1.md`及各自ledger为准。',1)
s=s.replace('八节结构保留；当前第1节已形成候选，其余待写，不计正式全书覆盖数。','八节结构保留；当前第1—2节已形成候选，其余待写，不计正式全书覆盖数。',1)
s=s.replace('1. 先核采用的VQ/感知-对抗表示原文，并写第2节完整VAE/VQ解释；VAE/CFG固定全文已读，不重复计阅读信用。','1. 核采用的LPIPS独立原文和固定作者实现的表示损失、量化/连续潜编码解码路径及许可；VQ-VAE/VQGAN完整固定论文已读，不重复记信用。',1)
s=s.replace('2. 固定LDM最小源码路径，记录许可与论文/实现的区别，尤其缩放、量化、cross-attention、空条件和guidance；后续配置以源码证据冻结。','2. 依据LDM最小源码路径推进第3节潜扩散训练/采样，再条件/cross-attention/CFG；固定缩放、抽样、量化、冻结与空条件合同，记录论文和代码区别。',1)
f.write_bytes(s.encode('utf-8'))

summary='''## 2026-10-18：VQ原文47页、28项梯度核对与1613第二节

父438dc84710f269d0df256299a66e3de69509cd20，484f8b洁净，上轮VAE/CFG第一节为progress。取得并实际逐页阅读VQ-VAE NeurIPS2017正式10页、VQGAN CVPR2021正式11+补充26，共两工作/三PDF/47页全部文字与图表。获取068455→c98717，实际阅读见reading/multimodal-latent-image-vq-v1.md及ledger，外部音频/视频未播放、作者代码/LPIPS独立原文未读，未新增Datawhale通读信用。上游快照不提交。

核清连续编码/离散编号/码向量、直通替代梯度、码本与commitment分工、常数KL与另训先验、感知/局部对抗重建；原文损失符号、因果遮罩方向、梯度比缺范数、图表方向/尺寸/设置差别保留，不当已核作者代码错误。重建FID下界断言用固定decoder、两码均被使用的有限矩距离反例纠正。

a48357首次28项通过：CPU float64小张量自动微分与独立算术，验证重建/码本/commitment的梯度分工、硬量化真实有限差分、等距/编号、KL/bit/困惑度、似然界、均值重建/特征与局部盲区、矩距离反例。Python3.13.7/Torch2.9.1+cpu仅记录现环境；没有优化器步、模型训练或权重/图集/GPU。旧24项、27项和Lab108检查不重跑。

候选增加第2节23小节，前两节35小节。首次文字回读35d6f9是stdout编码乱码，不计已复读；b47eaa改用PowerShell UTF8完整读完第二节。随后补完成平方和负ELBO显式式子，澄清零起编号对应码本行；12c0cc完整读研究笔记。ecdaaf初静态225公式/46显示式，最终12c0cc为225公式/48显示式/3表/7来源零warning。候选43130B/SHA767a396ab7e0182c09739daeed618c4d67088b5f4391d9ee5e070f9128205177，第一节正文保持。不是全章或浏览器验收。

接收latent-image-vq-acceptance-v1.json。正式1613/Lab109/交互仍无，docs/labs未改，237内容+7导航保持；无新构建/浏览器/代理/云费/公开。Lab108 B60/C28/D102作业未启动、C实际门槛false保持。下一步LPIPS及固定作者源码/许可，再第3—8节、六答案、完整实验设计与交互/正式页。其他多模态/17编/家族/精读/Datawhale和完整首版公开范围不缩，Goal active，持续私有commit/push。
'''
f=ROOT/'research/implementation-log.md';f.write_bytes(f.read_bytes()+('\n\n'+summary.strip()+'\n').encode('utf-8'))
f=ROOT/'research/curriculum-multimodal.md';b=f.read_bytes();anchor='> 2026-10-18 1613第一节：'.encode('utf-8');assert b.count(anchor)==1
prefix='> 2026-10-18 1613第二节：VQ-VAE/VQGAN三PDF47页图文全部已读，28项CPU固定张量/解析核对通过；前两节35小节候选、225公式/48显示式严格静态，第一节正文保持。见latent-image-vq-acceptance-v1.json。接着核LPIPS与作者源码，再第3—8节/六答案/Lab109/交互与正式验收，完整后续范围保留。\n>\n'.encode('utf-8')
f.write_bytes(b.replace(anchor,prefix+anchor,1))
f=ROOT/'HANDOFF.md';marker='下方保留历史迁移记录。'.encode('utf-8');suffix=f.read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，VQ原文与1613第二节）**：Goal active。父438dc84710f269d0df256299a66e3de69509cd20，484f8b洁净，上轮第一节为progress。最新接收research/latent-image-vq-acceptance-v1.json；候选前两节35小节，正式目录仍237内容+7导航，整书未完成/未公开。
>
> **下一步**读research/reading/multimodal-latent-image-vq-v1.md及ledger、multimodal-latent-image-course-candidate.md和intake-v1。VQ-VAE10/VQGAN正式11+补充26共47页实际图文全读，身份在research/manifests/multimodal-latent-image-vq-primary-v1.json，缓存.references/multimodal-latent-image/vq-primary-v1/。此前LDM47、VAE14、CFG14也保持完整阅读记录；这些论文不用重新获取/渲染。接着核LPIPS独立原文、LDM及必要依赖的固定源码/许可，尤其连续潜编码解码/抽样/缩放、量化beta/EMA、感知-对抗损失，然后推进第3节训练/采样及余下全章。
>
> a48357首次28项CPU float64小张量/解析检查通过，research/check-latent-image-vq-v1.py及latent-image-vq-check-v1.json已冻结。直接核直通/码本/commitment各梯度路径与硬量化零局部导数，另核编号重命名、bit/困惑度、条件均值/特征盲区、重建分数下界反例。没有优化器步/模型训练。重建矩距离2.5-1.25sqrt3而同decoder换先验后0，是解析特征反例，不是Inception FID实测。旧24/27项与Lab108旧结果不重跑。
>
> 候选现43130B/SHA767a396ab7e0182c09739daeed618c4d67088b5f4391d9ee5e070f9128205177；第1节12+第2节23小节，第1节正文保持。35d6f9读回乱码未计阅读，b47eaaUTF8全文读第二节，随后补完成平方/负ELBO显式推导与编号措辞；12c0cc读研究笔记并最终静态225公式/48显示式/3表/7来源零warning。第3—8节、六题答案、Lab109完整设计/目录、交互与正式1613仍待完成。具体LPIPS与作者源码未读，不把一般特征距离/论文说明当实际实现已核。
>
> VQ原文Eq3最小化损失符号、其他码likelihood未必零、VQGAN因果遮罩方向/梯度比缺范数/重建FID下界等疑点分别记录，不能冒称作者代码已有同样bug。补充图文和参考全部读过，但外链音视频未播放，所引论文不新增全文信用，Datawhale本轮没有新通读。Python3.13.7/Torch2.9.1+cpu为实际小检查环境，不是全套新安装配方。
>
> 正式1612与Lab108保持research/image-diffusion-formal-acceptance-v1.json等旧验收：1612仍168249B/SHA74ae489a67ee6437e33107b82f35de8794a3ff2fa35fcd7eb9c8a8057fb63e70，八节109主小节/六答案/七交互，既有最终构建307.57秒及整页验收有效；侧栏修补/原失败保留。浏览器/预览已停止，本轮docs/labs未改，无新build/browser。Lab108 B60/C28/D102未启动，C runtime_satisfied=false；C既有随机初始化CPU前向不是权重/训练验证。Lab106/107含Gloo失败、Lab107 D114未执行等保持，别重跑。
>
> DiT/flow、图像视频生成、统一多模态及综合项目从1614起按依赖顺延，17编/模型家族/原文带读/相关Datawhale真实逐篇阅读和完整首版公开全部保留。无新代理、权重/图集/GPU/云费或公开，1503—1514旧代理授权不扩到16xx。持续私有commit/push，完整首版验收后才公开仓库/Pages。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。

'''
f.write_bytes(top.encode('utf-8')+marker+suffix)
files=sorted(mutable|{manifest_path,note_path,LEDGER,finite_path,static_path,
    'research/acquire-latent-image-vq-primary-v1.py','research/check-latent-image-vq-v1.py',
    'research/check-latent-image-section2-v1.mjs','research/latent-image-section2-static-v1.json','research/accept-latent-image-vq-v1.py'})
receipt=dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',previous_goal_turn_classification='progress',
    scope='VQ47-page primary reading and 1613 candidate section2; full chapter pending',reading=ident(LEDGER),acquisition=ident(manifest_path),finite=ident(finite_path),static=ident(static_path),candidate=ident(candidate),
    first_check_tool='a48357',static_tool='12c0cc',author_review=dict(encoding_display_failure='35d6f9',complete_section2_read='b47eaa',complete_research_note_read='12c0cc',targeted_corrections='Added square completion/negative ELBO expression; explicit zero-based code row'),
    counts=dict(new_primary_pages=47,new_finite_checks=28,candidate_sections=2,subsections=35,math=225,display_math=48,exercises_completed=0),
    section1_body_preserved=True,full_chapter_accepted=False,formal1613=False,lab109_created=False,optimizer_steps=0,new_image_model_execution=False,new_build_or_browser=False,new_agents=False,public_release=False,
    pending=['LPIPS adopted primary reading','fixed author code and licenses','sections3-8 and six answers','Lab109 complete design','interactions and formal acceptance','remaining book and public launch'],
    handoff_history=dict(bytes=len(suffix),sha256=hashlib.sha256(suffix).hexdigest()),prior_bound_files_preserved=list(preserved.values()),
    files=[ident(p) for p in files],staged_validation=dict(expected_files_with_receipt=len(files)+1,require_index_exact_bytes=True))
dump(OUT,receipt)
print(json.dumps(dict(receipt=ident(OUT),preserved=len(preserved),files_with_receipt=len(files)+1)))
