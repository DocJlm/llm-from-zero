"""Serialize manually authored reading observations with exact source identities.
This script hashes records; it does not perform or certify semantic reading.
"""
from pathlib import Path
from hashlib import sha256
import json

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/dapo-primary'
COMMIT='4f80e465c2ec79ab9c3c30ec74b9745de61d0490'
def ident(p):
    raw=p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(raw).hexdigest(),'bytes':len(raw)}

OBSERVATIONS=[
('标题、作者、摘要、图1', '图1分avg@32/pass@32/cons@32；横轴gradient update steps。50分与引用47分及约一半步数不等于一半GPU小时。看全页PNG，未数字化曲线。'),
('引言、四项技巧、PPO/GAE式1–3', '作者从朴素GRPO30分出发；四项分别影响探索、组采样、长度归一化和截断奖励。PPO比率clip不是强制KL或概率投影，GAE背景不是DAPO使用value critic的证明。'),
('图2、GRPO式4–6、§2.3、式7', '图2准确率/生成熵对照。GRPO同回答各token共用组优势，原式有逐序列长度平均及reference KL；规则reward为±1。论文std没有指定sample/population/epsilon。'),
('DAPO式8–10、Clip-Higher正文', '显示目标内分母sum_i|o_i|，域是同题G响应、混合正确组；r是同前缀token比率。0.9×1.2=1.08说明不可将示意界读成合法概率投影。低界保持，高界放宽。'),
('图3两panel、Dynamic Sampling式11、Token-level Loss开头', '图3a统计上触clip token概率，3b展示全对组增多。过滤整问题组并补充采样，不只留下正确响应。同步生成longtail的时间论证为条件性经验解释。'),
('图4两panel、式12–13、Overlong、数据开头', 'token-level仍用outcome优势，非过程奖励。式13软惩罚区间从Lmax−Lcache开始，到hardcap为−1；与截断loss masking不同。图4是长度/熵稳定性观察。'),
('图5、算法1、数据转换、训练细节', '图5图例为overlong filtering，caption说reward shaping，应保留层次。算法buffer按qualified组补齐；文本17K整数答案、512题×16响应、512响应小批→16更新；16384+4096=20480。'),
('图6、表1、评测细节、主结果', '图6横轴实际Step而非墙钟；不能由文字收敛时间推断秒数。表1递進30/36/38/41/42/50。temperature1/top_p.7是评测；avg@32为重复生成平均，不等于pass。'),
('图7四panel、表2、结论', '长度、reward、entropy、meanprob同时监控。表2ε_high=.2/.25/.28/.3/.4→28.4/30.3/41.8/40.3/37.2，约3K步，.28非单调越大越好；未见训练seed误差条。'),
('References 1–19', '实际读各引用条目，定位Qwen2.5、DeepSeekR1、RL推理相关入口；不把阅读引文清单当作读过所引论文，也不从引文标签年份推模型完整发展史。'),
('References 20–37', 'verl/HybridFlow、PPO、GAE、InstructGPT以及reward hacking/代码反馈等入口。reward hacking文献被引用不等于本文完成全部安全评测。'),
('References 38–39', 'GRPO来源DeepSeekMath与AdamW出处；本次DAPO研究不重复扩到两篇全文。余页留白，无隐藏图表。'),
('Appendix A、Appendix B说明', '附录明确训练集reward与验证正确率关联可能很弱，长度不是只升不降。改题流程四步且有few-shot指导；未提供完整改题质量统计。'),
('Appendix B 原题/改题/完整示例框', '原式常数113，配平方半径平方72，min x=11−6√2；文中11−2√6不对，但两种系数和恰好都是19。PNG核了数字与根号，独立算术复核，不估整库错误率。'),
('Appendix C表3、Appendix D限制', '表3为摘选几何回答反思片段，不含完整验证记录，不能证明模式此前不存在。作者承认仅单轮RL、数字答案数学，未覆盖多轮/证明。'),
('表4完整片段', '900居民例显示模型先得54.75，随后重想计数，文本主动省略若干步骤和最终答案；只可作为回溯文本案例，不是最终解正确的完整证据。'),
('Checklist 1–3开头', '作者自评主张与范围、限制，指向图1表1及AppendixD。自评不是独立可复现确认；与正文实际范围合读。'),
('Checklist 3–5开头', 'Theory标NA：本文无理论保证。复现自评Yes并指向§3/4/AppendixB与开放代码，不能据此声称每次实验配置已逐项确定。'),
('Checklist 5–7', '开放数据代码自评Yes；统计项以avg@32/pass/cons论证。32生成trial不能替代32训练seed，也没有直接展示置信区间。'),
('Checklist 7后半、8–10', '计算资源明确No，承认没有提供原实验计算资源信息；这是限制GPU小时结论的重要原页。伦理/影响自评不作为本项目审计结论。'),
('Checklist 10后半、11–12', '资产许可说明具体只提verl Apache2.0；不能将其推广到所有爬取题目授权。作者对风险的自评也不代替产品安全验证。'),
('Checklist 12后半、13–15', '新资产为开放训练集；人工对象/IRB项NA。论文提人工标注与此处无需众包声明并不提供完整数据生产账目。'),
('Checklist 15后半、16', 'LLM使用声明Yes，理由是提出LLM RL算法；附录B还具体展示LLM改题。这是最终页，全文23页实际完成。'),
]
pages=[]
for n,(scope,note) in enumerate(OBSERVATIONS,1):
    pages.append({'physical_page':n,'printed_page':n,'status':'read_complete_text_and_full_page_png',
                  'scope':scope,'observation':note,
                  'txt':ident(BASE/f'neurips-2025/page-{n:03}.txt'),'png':ident(BASE/f'neurips-2025/page-{n:03}.png')})

FULL={
'recipe/dapo/README.md':'完整读取旧checkout说明、复现52/50/44表、无overlong filtering注释与四项机制示例。',
'recipe/dapo/run_dapo_qwen2.5_32b.sh':'完整调用及覆盖参数；512保留题/1536生成题/G16，minibatch32题，dualclip10，epochs1。',
'recipe/dapo/run_dapo_early_qwen2.5_32b.sh':'完整早期配方；seq-mean-token-mean，无dynamic groups，不混称full。',
'recipe/dapo/run_dapo_wo_ds_qwen2.5_32b.sh':'完整无DS配方；token mean保留，生成批由默认train_batch设置。',
'recipe/dapo/prepare_dapo_data.sh':'仅两个官方floating HF文件下载命令；未执行。',
'recipe/dapo/src/main_dapo.py':'完整reward manager/worker选择和Hydra入口；初始role含RefPolicy，不能由零KL断言不分配。',
'recipe/dapo/src/dapo_ray_trainer.py':'完整reward→按uid过滤→补批/crop→重算old logprob→优势→actor更新；失败上限与buffer清空。',
'recipe/dapo/src/config/dapo_trainer.yaml':'完整默认配置；与shell override合读，不将默认gae/entropy系数等当实际DAPO。',
'verl/workers/actor/dp_actor.py':'完整348行；shift、有效response mask、r/clip、微批loss尺度、optimizer边界；没有运行。',
'verl/workers/reward_manager/dapo.py':'完整135行；acc/score在length shaping前保存，最终奖写末有效位置。',
'verl/utils/reward_score/math_dapo.py':'完整290行；末300字符、最后Answer行、字符串规范化、非默认strict boxed区别。',
'verl/utils/reward_score/__init__.py':'完整54行；math_dapo数据源dispatch，未阅读其余被引用grader实现。',
}
PART={
'verl/trainer/ppo/core_algos.py':([(108,152),(269,363)],'GRPO整段与agg_loss/compute_policy_loss整段；std、epsilon、额外dualclip。其他优势/值损失/完整KL实现未读。'),
'verl/utils/torch_functional.py':([(108,130),(150,170),(185,220)],'masked_mean含1e−8；完整get_response_mask包含首EOS；185–220是定位时读到的collective片段，未宣称完成分布式审校。'),
'verl/trainer/ppo/ray_trainer.py':([(193,228),(295,320),(452,525),(554,660)],'response mask/GRPO调用、usecritic/ref判定、dataloader边界及验证主体；最后读到init_workers入口，未审其完整实现。'),
'verl/workers/fsdp_workers.py':([(76,133)],'actor初始化与mini batch乘G/除DP份数的尺度；不是完整worker/显存验证。'),
}
code=[]
for name,note in FULL.items():
    p=BASE/'code'/COMMIT/name;lines=len(p.read_text(encoding='utf-8').splitlines())
    code.append({**ident(p),'upstream_url':f'https://github.com/verl-project/verl/blob/{COMMIT}/{name}',
                 'status':'full_file_read','line_count':lines,'read_ranges':[[1,lines]],'observation':note})
for name,(ranges,note) in PART.items():
    p=BASE/'code'/COMMIT/name
    code.append({**ident(p),'upstream_url':f'https://github.com/verl-project/verl/blob/{COMMIT}/{name}',
                 'status':'partial_file_read','line_count':len(p.read_text(encoding='utf-8').splitlines()),'read_ranges':ranges,'observation':note})
extra_full={
'official-repo-README.md':'官方项目README全文，包含推理与评测示例，未运行其中环境安装或API。',
'supplement/DAPO-main/README.md':'正式补充包README完整；环境安装、数据和训练说明只读。',
'supplement/DAPO-main/eval/eval_aime24.py':'完整评测脚本；按输入每行一次API调用，打印mean@32本身不能认证重复数；未运行。',
'supplement/DAPO-main/verl/recipe/dapo/run_dapo_qwen2.5_32b.sh':'全文；与固定commit配方唯一差异epochs100对1已byte diff。',
'supplement/DAPO-main/verl/recipe/dapo/runtime_env.yaml':'全文；两环境变量与working_dir声明，未启动Ray。',
}
for name,note in extra_full.items():
    p=BASE/name;lines=len(p.read_text(encoding='utf-8').splitlines())
    code.append({**ident(p),'status':'full_file_read','line_count':lines,'read_ranges':[[1,lines]],'observation':note})
duplicates=[]
for entry in code[:16]:
    rel=Path(entry['path']).relative_to(Path('.references/dapo-primary/code')/COMMIT)
    p=BASE/'supplement/DAPO-main/verl'/rel
    if p.exists() and p.read_bytes()==(ROOT/entry['path']).read_bytes():
        duplicates.append({**ident(p),'same_bytes_as':entry['path'],'mapped_read_status':entry['status'],'mapped_ranges':entry['read_ranges'],
                           'note':'字节同一份实现映射；不计额外全文阅读，也不扩大局部读取范围。'})
web=[
{'path':'.references/dapo-primary/arxiv-latest.html','scope':'官方摘要/版本历史；确认latest v2。','status':'entry_metadata_read'},
{'path':'.references/dapo-primary/arxiv-v2.html','scope':'明确v2条目版本信息；不是v2 PDF全文。','status':'entry_metadata_read'},
{'path':'.references/dapo-primary/neurips-2025.html','scope':'正式版摘要、PDF/补充包链接。','status':'entry_metadata_read'},
{'path':'.references/dapo-primary/project.html','scope':'公开项目页渲染正文完整读；单独远程图片资产未另下，方法图表以正式PDF逐页核。','status':'rendered_body_read'},
{'path':'.references/dapo-primary/verl-dapo-docs.html','scope':'DAPO文档渲染全文、复现表/FAQ/代码段；原始HTML脚本及站点侧栏不算方法阅读。','status':'rendered_body_read'},
]
for e in web:e.update(ident(ROOT/e['path']))
payload={'date':'2026-09-20','reader':'/root/olmo_lab_review','paper':ident(BASE/'neurips-2025/source.pdf'),
         'paper_pages':pages,'code_files':code,'identical_supplement_mappings':duplicates,'web_entries':web,
         'not_read':[{'path':'.references/dapo-primary/arxiv-v2/source.pdf','scope':'保存/提取16页及机器文本相似度比较，未逐页通读；不计入23页已读总数。'},
                     {'path':'.references/dapo-primary/code/'+COMMIT+'/verl/trainer/config/ppo_trainer.yaml','scope':'获取但未读；实际recipe使用src/config/dapo_trainer.yaml。'},
                     {'path':'.references/dapo-primary/neurips-supplement.zip','scope':'未读整个库；原数据parquet仅hash，不解析内容，其他文件仅inventory。'}],
         'limits':['Original 23 pages read, not 39 pages.','Downloaded source count is not read-file count.','No upstream execution/model/reward quality audit.']}
out=ROOT/'research/reading/dapo-primary-reading-ledger.json'
with out.open('x',encoding='utf-8') as f:json.dump(payload,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'paper_pages':len(pages),'full_code_text_files':sum(e['status']=='full_file_read' for e in code),'partial_code_files':sum(e['status']=='partial_file_read' for e in code),'duplicate_mappings':len(duplicates)},ensure_ascii=False))
