from pathlib import Path
from urllib.parse import urljoin
import hashlib, json, subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
S = R/'.references/mistral-intake-v1'

def rec(p):
    b=p.read_bytes()
    return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}

def save(p,x):
    with p.open('x',encoding='utf8',newline='\n') as f:
        json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')

p=subprocess.run(['rg','--json','-n','-i','-g','*.md','mistral|mixtral|ministral',
    'research/reading','docs/zh-cn'],cwd=R,capture_output=True,check=True)
matches=[]
for line in p.stdout.decode('utf8').splitlines():
    obj=json.loads(line)
    if obj['type']=='match':
        d=obj['data'];matches.append({'path':d['path']['text'].replace('\\','/'),
            'line':d['line_number'],'text':d['lines']['text'].rstrip()})
save(D/'existing-mentions.json',{'scope':'Markdown files only; occurrence discovery, not full-file reading',
    'files':len({x['path'] for x in matches}),'matches':matches})
mapping=[
 ('research/reading/language-progress34.md','line3','Datawhale教材对Mixtral图形的观察；该记录明示引用原论文入口不算阅读全文。'),
 ('research/reading/training-systems-expert-parallel-reading.md','继承/新读官方页面及限定实现范围','采用Megatron专家派发与Mixtral映射实例，非Mixtral原报告或完整模型阅读。'),
 ('research/reading/rl-resources-course-reading.md','15–22与51附近采用范围','verl固定文档与worker片段已读，HybridFlow/AReaL全文未读；不用同一概念重新计读。'),
 ('research/reading/seed-rl-adoption-v1.md','33–35','已有Seed系统对账明确ByteCheckpoint实现未读；本批不改变这一事实。'),
 ('research/reading/training-systems-sharding-offload-checkpoint-notes.md','62附近DCP合同','重分片/恢复讨论采用PyTorch来源，不需要凭Seed参考文献加入ByteCheckpoint性能结论。'),
 ('research/reading/evaluation-refusal-xstest-primary.md','约26–64','Mistral v0.1是XSTest评测配置，有独立标签/失败与历史限制；后续家族页可链接既有1407式拒答边界，不重复通读XSTest。'),
 ('research/reading/inference-quantization-awq-notes.md','82–89','Mistral/Mixtral是AWQ表格的限定评测对象，不意味着家族报告已读。'),
 ('research/reading/gemma1-primary.md','11–12','Mistral作为Gemma比较基线，协议/版本限制沿用原笔记。'),
 ('docs/zh-cn/course/11-reinforcement/rl-resource-costs.md','116–129','正文职责分工已明确引用固定verl worker接口，未采用HybridFlow/ByteCheckpoint命名性能结论。'),
 ('docs/zh-cn/course/12-training-systems/training-plan-and-recovery.md','313–334','正文重分片恢复引用PyTorch DCP加载接口；保留拓扑/RNG/样本顺序边界。')]
save(D/'existing-reading-map.json',{'new_upstream_reading_credit_from_this_reconciliation':0,
    'selected_observations':[{'file':rec(R/p),'inspected_scope':scope,'observation':note} for p,scope,note in mapping],
    'Seed_decision':'Selected existing Seed branches are locally integrated. Systems cues remain unread where marked; no adopted factual gap here requires a full framework audit before Mistral.',
    'Seed_unread_cues':['HybridFlow original paper','ByteCheckpoint implementation','Charon','MegaScale-Omni','EdgeBench','TaskMem','KV compression','Recycler'],
    'Seed_discovery_only_outside_current_teaching':['GR-RL robotics','Protenix biology'],
    'no_family_or_release_completion_claim':True})

news=json.loads((S/'news-links.json').read_bytes())['links']
research=json.loads((S/'research-links.json').read_bytes())['links']
models=[urljoin('https://docs.mistral.ai',x['href']) for x in json.loads((S/'models-link-labels.json').read_bytes())]
observed=set(news+research+models)
queue=[]
def branch(name,state,teaching,urls,next_action):
    assert all(u in observed or u in ['https://arxiv.org/abs/2310.06825v1','https://arxiv.org/abs/2401.04088v1'] for u in urls),(name,urls)
    queue.append({'name':name,'state':state,'teaching_relevance':teaching,'discovery_sources':urls,'next':next_action})
branch('Mistral7B与Mixtral早期开放路线','two_fixed_reports_and_blog_texts_read_code_and_formal_pending',
    'GQA/SWA/循环cache到每层Top2稀疏FFN；分清算术、驻留和真实速度。',
    ['https://arxiv.org/abs/2310.06825v1','https://arxiv.org/abs/2401.04088v1','https://mistral.ai/news/announcing-mistral-7b/','https://mistral.ai/news/mixtral-of-experts/'],
    '固定相关历史参考实现与模型配置，核实际窗口边界、cache/mask/路由与参数账，再制作历史专题和原创实验设计。')
branch('7B后续版本与Mixtral8x22B','official_links_discovered_unread',
    '模型名相近仍可能改变词表、上下文、指令协议及计算规模。',
    ['https://docs.mistral.ai/models/mistral-7b-0-2','https://docs.mistral.ai/models/mistral-7b-0-3','https://mistral.ai/news/mixtral-8x22b/'],
    '实际读发布/固定卡片和采用配置后再比较；API退役不当作权重消失。')
branch('NeMo、Ministral2410与Ministral3','official_links_and_Ministral3_abstract_discovered_full_report_unread',
    '多语小模型、边缘预算、视觉输入和级联剪枝蒸馏的演进。',
    ['https://mistral.ai/news/mistral-nemo/','https://mistral.ai/news/ministraux/','https://mistral.ai/news/mistral-3/','https://arxiv.org/abs/2601.08584'],
    '固定并通读Ministral3原报告，核前代公开范围与实际卡片许可；不只依赖摘要。')
branch('Small、Medium、Large通用与混合推理路线','official_indexes_only_full_sources_pending',
    'dense/MoE、统一instruct/reasoning/coding、多模态、开放范围与版本身份。',
    ['https://mistral.ai/news/mistral-large/','https://mistral.ai/news/mistral-large-2407/','https://mistral.ai/news/mistral-small-3/','https://mistral.ai/news/mistral-small-3-1/',
     'https://mistral.ai/news/mistral-medium-3/','https://mistral.ai/news/vibe-remote-agents-mistral-medium-3-5/',
     'https://mistral.ai/news/mistral-small-4/','https://mistral.ai/news/mistral-3/','https://mistral.ai/news/mistral-large-4/'],
    '按关键机制逐篇读取；26.10 Large4仅登记当前线索，未公开细节不补写。')
branch('Magistral推理','official_index_links_only_report_unread',
    '推理强化学习、多语推理及后续视觉/统一模型关系。',
    ['https://arxiv.org/abs/2506.10910','https://mistral.ai/news/magistral/'],
    '报告全文与采用算法/评测核读，链接本书RL和已有Seed推理分支。')
branch('Codestral、Devstral、Mathstral、Leanstral','official_index_links_only_sources_unread',
    '代码补全、软件工程代理、数学与形式化证明不是同一种能力。',
    ['https://mistral.ai/news/codestral/','https://mistral.ai/news/codestral-mamba/','https://mistral.ai/news/codestral-25-08/',
     'https://arxiv.org/abs/2509.25193','https://mistral.ai/news/devstral-2-vibe-cli/','https://mistral.ai/news/mathstral/','https://mistral.ai/news/leanstral/','https://mistral.ai/news/leanstral-1-5/'],
    '优先机制与可复用评测原文，产品CLI只是配套线索，不做全产品操作教程。')
branch('Pixtral、OCR与视觉适配','official_index_links_only_reports_unread',
    '自然分辨率图像、文档解析与语言模型联合理解。',
    ['https://arxiv.org/abs/2410.07073','https://mistral.ai/news/pixtral-large/','https://mistral.ai/news/mistral-ocr/','https://mistral.ai/news/mistral-ocr-3/','https://mistral.ai/news/ocr-4/','https://arxiv.org/abs/2605.10391'],
    '读原报告与披露边界，OCR服务未公开架构不推断成现有视觉模型实现。')
branch('Voxtral理解、实时、TTS及后续','official_index_links_only_reports_and_media_unread',
    '音频理解、识别、实时延迟与合成可分别连接既有音频Lab。',
    ['https://arxiv.org/abs/2507.13264','https://arxiv.org/abs/2602.11298','https://arxiv.org/abs/2603.25551','https://mistral.ai/news/voxtral-3/'],
    '先原报告/实际结构，再设计实验；媒体观看/试听独立记账。')
branch('Embedding、Moderation与Shieldstral','official_index_links_only_sources_unread',
    '专用表征/检索与可配置多模态安全分类。',
    ['https://mistral.ai/news/codestral-embed/','https://mistral.ai/news/mistral-moderation/','https://arxiv.org/abs/2607.25857'],
    '与全书专用模型方向排重；分类输出不当作通用安全保证。')
branch('Timestral、物理AI与Robostral','discovery_only_relevance_gate',
    '时间序列可作小模型拓展；物理模拟与机器人按主线需要选择。',
    ['https://mistral.ai/news/timestral/','https://mistral.ai/news/physics-ai-research/','https://arxiv.org/abs/2607.20785'],
    '暂不扩为全面机器人/CFD课程；采用任何结论前另行实读。')
save(D/'family-queue.json', {'snapshot_date':'2026-10-27','branches':queue,'family_complete':False,
    'distinctions':['Mistral own models versus third-party Z.ai hosting','Historical aliases versus versioned models','API retirement versus downloadable weights','Index label versus actual license terms'],
    'index_scope_only':True})

readme=json.loads((S/'readme-lines-1-32.json').read_bytes())['structuredContent']
repo=json.loads((S/'repository-metadata.json').read_bytes())['structuredContent']
assert repo['repository_full_name']=='mistralai/mistral-inference' and repo['archived'] is True
row={'source':'mistralai/mistral-inference README','read_date':'2026-10-27','state':'partial_read',
    'scope':'lines1–32 from default main; no implementation or full README read',
    'returned_full_blob_sha':readme['sha'],'response_snapshot':rec(S/'readme-lines-1-32.json'),
    'observation':'论文mistral-src入口现解析为已归档mistral-inference；README前段亦声明不再维护。后续固定历史实现，不能把当前main当作2023训练源码或直接照抄安装命令。',
    'new_code_execution':0,'full_document_credit':0}
with (R/'research/reading/mistral-intake-v1.jsonl').open('a',encoding='utf8',newline='\n') as f:
    f.write(json.dumps(row,ensure_ascii=False)+'\n')
save(D/'repository-discovery.json', {'requested':'mistralai/mistral-src','canonical':repo['repository_full_name'],
    'id':repo['id'],'archived':True,'readme_scope':[1,32],'full_blob_sha_returned':readme['sha'],
    'historical_commit_pinned':False,'implementation_read':False,'installations':0})
print(json.dumps({'family_branches':len(queue),'reading_records':28,'existing_mention_files':len({x['path'] for x in matches}),
                  'Seed_systems_unread_boundaries_preserved':True}))
