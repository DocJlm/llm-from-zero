"""Accept DiT sections2-4 and accurately bounded component evidence, retaining the failed run."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PARENT='a9712ca87c6f099d7add7848e90f2c26dbb19445'
OUT=ROOT/'research/dit-section4-acceptance-v1.json'
CANDIDATE='research/reading/multimodal-dit-course-candidate.md'
assert not OUT.exists()
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def ident(p):
    b=(ROOT/p).read_bytes();return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def verify(r):assert ident(r['path'])=={k:r[k] for k in ('path','bytes','sha256')},r['path']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==PARENT
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT)
static=read('research/dit-section4-static-v1.json');verify(static['candidate'])
assert (static['completed_sections'],static['subsections'],static['math'],static['display_math'])==(4,49,303,52)
assert static['sources']==8 and not static['warnings'] and static['formal_page_absent']
old=subprocess.check_output(['git','show',PARENT+':'+CANDIDATE],cwd=ROOT).decode('utf-8')
new=(ROOT/CANDIDATE).read_text(encoding='utf-8')
oldfirst=old.split('\n## 1.',1)[1].rstrip('\n')
newfirst=new.split('\n## 1.',1)[1].split('\n## 2.',1)[0].rstrip('\n')
before='但数组在内存中的排列不同。';after='但各轴的含义和读取顺序不同。'
assert oldfirst.count(before)==1 and oldfirst.replace(before,after,1)==newfirst
ledger=read('research/reading/multimodal-dit-timm-ledger-v1.json');verify(ledger['note'])
assert (ledger['full_files'],ledger['full_lines'],ledger['partial_files'],ledger['partial_lines'])==(7,1001,2,325)
for row in ledger['files']:
    verify(row['source']);lines=(ROOT/row['source']['path']).read_text(encoding='utf-8').splitlines(keepends=True)
    frag=''.join(lines[row['line_start']-1:row['line_end']]).encode('utf-8')
    assert hashlib.sha256(frag).hexdigest()==row['read_fragment_sha256'] and row['observation']
failed=read('research/dit-components-check-v1.json')
assert not failed['passed'] and len(failed['checks'])==10 and all(c['passed'] for c in failed['checks'])
assert failed['illustrative_updates']==0 and len(failed['failures'])==1
assert 'Float and Double' in failed['failures'][0]['error']
done=read('research/dit-gradient-cfg-check-v1.json')
assert done['passed'] and len(done['checks'])==2 and all(c['passed'] for c in done['checks'])
assert done['illustrative_updates']==3 and done['full_training_runs']==0 and not done['gpu_used']
assert done['previous_failure']['sha256']==ident(done['previous_failure']['path'])['sha256']
assert failed['tiny_dit_instances']+done['tiny_dit_instances']==2
mutable={'HANDOFF.md','research/implementation-log.md','research/curriculum-multimodal.md',
         CANDIDATE,'research/reading/multimodal-dit-intake-v1.md','labs/110-diffusion-transformer/README.md'}
prior_name='research/dit-intake-acceptance-v1.json';prior=read(prior_name)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[ident(prior_name)] if r['path'] not in mutable}
for r in preserved.values():verify(r)
marker='下方保留历史迁移记录。'.encode('utf-8')
suffix=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
assert not (ROOT/'docs/zh-cn/course/16-multimodal/diffusion-transformer.md').exists()
lab=ROOT/'labs/110-diffusion-transformer/README.md'
for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)',lab.read_text(encoding='utf-8')):
    if not link.startswith('https://'):assert (lab.parent/link).exists(),link

top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，1614 DiT前四节）**：Goal active；父a9712ca87c6f099d7add7848e90f2c26dbb19445，5500af洁净。上轮起步与本轮前四节均progress。接收research/dit-section4-acceptance-v1.json；整书未完成/未公开。
>
> **下一步从1614第5节继续**：计算/参数/同预算比较、作者实际训练采样第6节、评价第7节；随后冻结Lab110 B/C/D完整设计与原创材料，完成第8/六答案/六交互/全章复读/正式站点验收。已读DiT25页和已通过旧13组/新12组不重跑来增加次数。flow matching分后续单元；视频生成、统一多模态、17编、家族、论文博客、Datawhale逐篇阅读与全首版公开全部保留。
>
> 候选reading/multimodal-dit-course-candidate.md前四节49小节，52756B/SHA6c1d3625789ce3632e7b2f0f02bffae9f173b93b3a40a8f3769a4d3aa3baa7ed；a50353严格303公式/52显示式/3表/8来源通过。6807a1/437caa/2b5768新增第2—4节全文作者复读。第一节只改1.3轴顺序措辞，避免把view等同内存复制；数值/其他正文保持。正式1614仍无，站点238内容+7导航。
>
> 当前采用timm1.0.22官方commit78c3724f4545c0067d0b4d2f7df6337196be01ce，03b89a核7个已装Python文件与官方字节相同，不是作者历史lock。新增7全文1001行含LICENSE/本地trace_utils13行，2局部325行（vision_transformer1–175，patch_embed1–150），325d24 ledger。attention231/mlp290/config165/helpers43/format58/Apache许可201全文；未读部分与其他导入模块不计。
>
> check-dit-components-v1.py在34ffbb exit1：前10项已过，整网double测试碰到时间嵌入固定float32，Float/Double失败报告原样保留。check-dit-gradient-cfg-v1.py只补两项，851db5 exit0，原FP32路径下3次固定数组SGD验证头→门→分支；未重跑前10项。共构造2微型DiT（失败例0更新/成功例3更新），不是完整图像训练；无权重/数据/GPU。细节reading/multimodal-dit-timm-v1.md，结果f302b7完整读回。
>
> 新检查要点：5/p2严格尺寸仍可floor丢边，Lab应构造前验证整除；实际投影/双头3/4和81/82/SDPA/LN/MLP/位置/时钟/空类/逆重排通过；小模型15104trainable+64固定位置。原CFG wrapper硬写前三通道，只按C4控制回调核验，不可直接用于小C2并称历史协议。原DiT源码/依赖未修改。源缓存.references/multimodal-dit保持不提交。
>
> 前批DiT正式11+supp14全部文字/页图、固定ed81ce2229091fd4ecc9a223645f95cf379d582b的12文本2650行/Notebook7单元已读；8原创算术+5扩散辅助核对原样保持。新论文/Datawhale全文信用0；原作者README两样本图、未采用timestep_sampler、diffusers实际依赖、weights/data未读/未下载。完整B/C/D尚未冻结，别把Lab109未运行权重当现成输入。
>
> 1613正式189535B/SHAb300c6d3272366c667cedea2312ebc7cfc9f4260d08574f5fa8835bbffa54d51，8节141主小节/6答案/6交互、旧768公式/154显示与构建/24图审等验收保持。本轮未改docs前端，无全站重建/新浏览器服务。1503–1514独立审阅已关闭，不重派、不扩16xx授权。
>
> Lab109 B163/C35/D250、Lab108 B60/C28/D102均未启动/null/runtimefalse；旧失败保留。持续私有commit/push，完整首版验收后才公开仓库与Pages。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2不变。

'''
(ROOT/'HANDOFF.md').write_bytes(top.encode('utf-8')+marker+suffix)
p=ROOT/'research/curriculum-multimodal.md';b=p.read_bytes();anchor='> 2026-10-18 1614 DiT起步：'.encode('utf-8');assert b.count(anchor)==1
prefix='> 2026-10-18 1614前四节：49小节/303公式/52显示式/8来源；新增timm7全文1001行与2局部325行，组件前10项通过+FP64类型失败保留、FP32只补2项与3次固定数组SGD。见dit-section4-acceptance-v1.json。下一步第5—7节与Lab110完整B/C/D/材料，再第8/答案/交互/正式验收；正式238+7不变。\n>\n'.encode('utf-8')
p.write_bytes(b.replace(anchor,prefix+anchor,1))
p=ROOT/'research/implementation-log.md'
entry='''

## 2026-10-18：1614 DiT第2—4节与实际依赖/梯度核查

父a9712ca87c6f099d7add7848e90f2c26dbb19445，5500af洁净，上轮为progress。03b89a冻结当前timm1.0.22官方78c3724，7个已装Python文件字节相同；325d24新增7全文1001行/2局部325行真实阅读，原25页不重读、无新Datawhale信用。

组件check-v1在34ffbb exit1，前10项通过，整网double与时间嵌入float32冲突；保留原脚本/失败。851db5只补余下2项FP32，3次固定数组SGD证实头/门/分支梯度阶段；不是完整训练，无权重/数据/GPU。累计新12项有限检查，不重跑旧13项。采用实现没有修改。

候选前四节49小节52756B/SHA6c1d3625789ce3632e7b2f0f02bffae9f173b93b3a40a8f3769a4d3aa3baa7ed。a50353严格303数学/52显示/3表/8来源；6807a1/437caa/2b5768第2—4节作者全文复读，第一节只修1.3轴/内存措辞，其他保持。接收dit-section4-acceptance-v1.json。下一步第5—7节与Lab110完整设计/原创材料，再第8/六解答/交互/正式验收。站点238+7、旧全部计划/失败保持，持续私有push，Goal active。
'''
p.write_bytes(p.read_bytes()+entry.encode('utf-8'))
files=sorted(mutable|{
'research/acquire-dit-timm-v1.py','research/manifests/multimodal-dit-timm-v1.json',
'research/check-dit-components-v1.py','research/dit-components-check-v1.json',
'research/check-dit-gradient-cfg-v1.py','research/dit-gradient-cfg-check-v1.json',
'research/check-dit-section4-v1.mjs','research/dit-section4-static-v1.json',
'research/reading/multimodal-dit-timm-v1.md','research/reading/multimodal-dit-timm-ledger-v1.json',
'research/record-dit-timm-reading-v1.py','research/accept-dit-section4-v1.py'})
review=[]
for section,tool in [(2,'6807a1'),(3,'437caa'),(4,'2b5768')]:
    chunk=new.split(f'\n## {section}.',1)[1]
    if section<4:chunk=chunk.split(f'\n## {section+1}.',1)[0]
    review.append({'section':section,'tool':tool,'fragment_sha256':hashlib.sha256(chunk.encode()).hexdigest()})
report={'created_at':datetime.now(timezone.utc).isoformat(),'parent':PARENT,'goal_status':'active',
        'previous_goal_turn_classification':'progress','scope':'DiT sections1-4 candidate and finite component evidence',
        'candidate':static['candidate'],'static':ident('research/dit-section4-static-v1.json'),
        'reading':ident('research/reading/multimodal-dit-timm-ledger-v1.json'),
        'author_review':review,'independent_review':False,
        'prior_section_narrow_correction':{'before':before,'after':after,'all_other_section1_text_preserved':True},
        'finite_checks':{'first_attempt_passed':10,'first_attempt_terminal_failure_retained':True,
                         'followup_passed':2,'old_checks_rerun':False,'tiny_dit_instances':2,'illustrative_updates':3},
        'full_model_training':False,'new_GPU_run':False,'new_datawhale_credit':False,'new_pdf_reading':False,
        'formal_1614':False,'site_content_pages':238,'site_navigation_pages':7,'public_release':False,
        'pending':['sections5-8','full Lab110 B/C/D designs and original inputs','six answers and interactions',
                   'full chapter author review and formal site acceptance','remaining book and public release'],
        'handoff_history':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},
        'prior_bound_files_preserved':list(preserved.values()),'files':[ident(p) for p in files],
        'staged_validation':{'expected_files_with_receipt':len(files)+1,'require_index_exact_bytes':True}}
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'accepted':True,'prior_files_preserved':len(preserved),'files_including_receipt':len(files)+1,
                  'candidate':static['candidate']},ensure_ascii=False))
