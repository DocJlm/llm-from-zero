from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/seed-rl-adoption-v1'
sys.path.insert(0,str(R/'labs/157-warehouse-route'))
from route_io import write_json,write_jsonl
def info(path):return {'path':path.relative_to(R).as_posix(),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
notes=[
'图1横轴梯度更新步，AIME avg@32；60.4不是墙钟效率。arXiv4月11日与PDF印刷4月14日分别保留；摘要Primal与正文Proximal用词差异。',
'critic细粒度估计伴随偏差/额外成本，作者稳定性结论限定实验条件。',
'VAPO未引入SFT数据，不混用Seed-Thinking SFT400k；MDP token动作与EOS终止。',
'GAE TD误差权重、γ1；式2最大化，式6后负号最小化；EOS奖励模型与前缀value目的不同。',
'固定policy采样MC进行value warmup；value loss和explained variance均降到低值的表述有疑点，不采用为停止规则。',
'critic λ1/policy另设；λ=1−1/(αL)，有限几何和不等于无限和；token loss不等于过程奖励。',
'Clip-Higher来自DAPO；正例NLL按正例token分母、μ加权；group sampling不是动态过滤。',
'原图纠正抽取错位表1：5/47/50/11/33/45/46/53/54/55/60；50warmup、α.05、clip .2/.28、μ.1、512×16、top-p.7/T1；消融不可相加。',
'图2长度/奖励/熵原图已看；更长并非自动更正确，未从图推算费用或曲线方差。',
'低熵探索权衡；结论七项novel与正文借鉴说明并存，教学分别追源。',
'贡献和机构页读完，贡献分工不构成性能独立验证。',
'文献1–18元数据已读，17/18同一InstructGPT条目；被引用论文不获得正文信用。',
'文献19–30元数据已读，VC-PPO/DAPO关系清楚；博客书目年份不直接采用为历史日期。']
image_pages={1,4,6,7,8,9};pdf=info(C/'2504.05118v3.pdf');records=[]
for i,note in enumerate(notes,1):
    row={'source':'VAPO','version':'2504.05118v3','url':'https://arxiv.org/abs/2504.05118v3',
         'pdf_sha256':pdf['sha256'],'page':i,'date':'2026-10-26','text':info(C/'text'/f'page-{i:03d}.txt'),
         'status':'full_page_text_read','observation':note,'rendered_image_read':i in image_pages}
    if i in image_pages:row['image']=info(C/'images'/f'page-{i:02d}.png')
    records.append(row)
core=R/'.references/dapo-primary/code/4f80e465c2ec79ab9c3c30ec74b9745de61d0490/verl/trainer/ppo/core_algos.py'
assert info(core)['sha256']=='94a5ef8f0e9257817ec0b78443493526aa29420ba570138ff8bb9a37052ebfca'
records.append({'source':'verl historical DAPO reproduction','commit':'4f80e465c2ec79ab9c3c30ec74b9745de61d0490',
 'file':info(core),'new_read_ranges':[[56,107],[364,442]],'prior_read_ranges':[[108,152],[269,363]],'status':'partial_file_read',
 'observation':'GAE no_grad reverse recurrence; returns before masked whitening; mask not in recurrence. Actual callers not audited; clipped value loss takes max errors then masked mean. Not a verified VAPO implementation.'})
write_jsonl(R/'research/reading/seed-rl-adoption-v1.jsonl',records)
sources=[info(p) for p in sorted(C.rglob('*')) if p.is_file()]
write_json(R/'research/manifests/seed-rl-adoption-v1.json',{'primary':pdf,'sources_and_derived_files':sources,
  'external_reused_code':info(core),'text_pages_read':13,'rendered_pages':13,'image_pages_read':sorted(image_pages),
  'new_full_paper_reading_credit':1,'new_full_code_file_reading_credit':0,'new_Datawhale_credit':0,
  'upstream_snapshots_committed':False})
mapped=[]
for rel,scope in [
 ('research/reading/dapo-primary-handoff.md','Prior 23-page conference paper and exact reading scope reused; no new full credit'),
 ('research/reading/dapo-primary-reading-ledger.json','Prior full/partial file scopes queried; not read anew as full ledger'),
 ('research/reading/dapo-primary-freeze-v2.json','Current verify: 103 sources,21 products including17 historical products'),
 ('research/reading/rl-resources-course-reading.md','Existing engine docs/full and async/correction/source partial scopes reused'),
 ('research/reading/sao-v1-pages.jsonl','Records for pages7 and12: VAPO comparison/EV and reference entry, not VAPO report reading')]:
    mapped.append({'file':info(R/rel),'adopted_scope':scope,'new_reading_credit':0})
write_json(D/'existing-reading-map.json',{'records':mapped,'VAPO_new_full_credit':1,'systems_full_papers_added':0})
print({'VAPO_text_pages':13,'visual_pages':6,'new_partial_code_file':1,'sources_and_derived':len(sources)})
