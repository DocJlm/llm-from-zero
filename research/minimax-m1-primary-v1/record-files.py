from pathlib import Path
from fractions import Fraction as F
import hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m1-primary-v1';mf=R/'research/manifests/minimax-m1-primary-v1.json';m=json.loads(mf.read_bytes());rows=[]
def row(name,status,note,ranges=None,anchor=None):
 p=C/name;b=p.read_bytes();sources=[x for x in m['sources'] if x['path']==p.relative_to(R).as_posix()]
 x={'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'url':sources[0]['url'] if sources else None,'status':status,'actual_ranges':ranges,'note':note,'duplicate_anchor':anchor,'new_Datawhale_credit':False,'upstream_executed':False}
 if p.suffix in ['.py','.md','.json'] or name.endswith('LICENSE'):x['lines']=len(b.decode('utf8').splitlines())
 rows.append(x)
row('github/README.md','body_read','45—203技术正文/代码/表格全文；1—44品牌与长dataURI不计全文。486任务分母与14排除ID、温度/top-p和条件模板逐项读；模板是研究数据非本项目指令。',[[45,203]])
row('github/figures/TextBench.png','image_viewed','一张五组比较柱图已查看；M1数字86.0/65.0/56.0/62.8/73.4。TAU聚合不替代airline/retail分项。')
row('github/config.json','full_json_read','80层70线性10softmax、6144宽/64头128维/8KV、32专家top2、10,240,000配置上限不等于能力评测。',[[1,len((C/'github/config.json').read_text().splitlines())]])
row('github/configuration_minimax_m1.py','full_read_plus_rename_mapping','152行全文；默认配置与发布config不同。与旧Text01配置经两个命名替换完全相同，不计独立新算法。',[[1,152]],'.references/minimax01-primary-v1/hf-text/configuration_minimax_text_01.py')
row('github/modeling_minimax_m1.py','rename_equivalent_to_previously_read_source_plus_selected_reread','1701行整体在两个名字替换后与已全文读旧Text01完全相同。此轮直接复看1—115与1471—1521；末尾logits.float不证明LM头乘法本身FP32。旧有数值/接口风险可继承静态解释，不冒称跑了M1权重。',[[1,115],[1471,1521]],'.references/minimax01-primary-v1/hf-text/modeling_minimax_text_01.py')
row('github/main.py','full_read','106行；显式device_map分层、int8排除lm_head/embed/router/coefficient，8GPU等条件属于示例限制；默认20新token示例不是长上下文成绩。未运行。',[[1,106]])
for doc,end,note in [('transformers_deployment_guide.md',97,'安装/20token示例及Flash路径逐段读；不把旧无固定版本命令推荐为当前环境。'),('vllm_deployment_guide.md',161,'0.9.2下界与0.8.3镜像重编译为当时说明；2M/5M容纳声明、4096服务上限、1M任务评测不是同一口径。'),('function_call_guide.md',424,'手工JSON逐行解析与工具返回协议全文含示例代码；Python块2缺逗号且required位置需审，AST失败保留，不执行服务/天气或模型。')]:row('github/docs/'+doc,'full_text_and_code_read',note,[[1,end]])
row('github/LICENSE','full_read','Apache2.0及MiniMax2025声明完整；和HF两文件字节相同。论文arXiv非独占分发/正文all rights reserved另列，不把代码许可套给论文图。',[[1,len((C/'github/LICENSE').read_text().splitlines())]])
for version in ['40k','80k']:
 row(f'hf-{version}/README.md','metadata_and_body_duplicate_or_diff','1—7元数据已读；66—224技术正文以GitHub45—203为锚，40k字节相同，80k仅增加vLLM<0.9.2精度警告完整diff已读；SVG/logo不计全文。',[[1,7]],'github/README.md:45-203')
 for name in ['config.json','configuration_minimax_m1.py','modeling_minimax_m1.py','LICENSE']:row(f'hf-{version}/'+name,'byte_identical_release_mapping','SHA完全同GitHub对应文件，不重复计全文或运行信用。',anchor='github/'+name)
 row(f'hf-{version}-meta.json','selected_metadata','核sha、siblings文件清单、模型卡许可；未逐字段读全部服务元数据。')
row('github-head.json','selected_metadata','固定2abb4f45，committer2025-07-07；提交元数据不是README/代码全文。')
row('github-tree.json','complete_filename_inventory','27个blob路径核；仅配置/模型/main三个Python文件，没有CISPO训练器；目录清单本身不计源码通读。')
row('github/MiniMax_M1_tech_report.pdf','text_diff_inspected_not_independent_full_read','字节不同；去空白/arXiv边条后74行词序diff已读，仅见图轴/换行和式3抽取顺序差异。未另逐页视觉比对，不宣称二次全文或像素完全相同。',anchor='paper.pdf')
row('vllm-pr19592.json','PR_metadata_body_read','June13合并a24cb916；目的为LM头与cache精度，非完整框架验证。')
row('vllm-pr19592-files.json','full_returned_patch_read','唯一文件3hunk/6变动：线性state缓存FP32、lm_head.float、hidden_states.float；不推断所有softmaxK/V转FP32。')
row('vllm-merged-minimax.py','selected_sections_read','Apache头与导入、线性层缓存形状、LM头构造/compute_logits；未执行vLLM或阅读全部算子实现。',[[1,78],[821,887],[988,1062]])
for lang in ['cn','pt-br']:
 for doc in ['transformers_deployment_guide','vllm_deployment_guide','function_call_guide']:row(f'github/docs/{doc}_{lang}.md','acquired_unread_translation_candidate','语言版本已获取、未逐篇读，不自动视作英文语义重复。')
(R/'research/reading/minimax-m1-files-v1.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf8')
bench=[]
for line in (C/'github/README.md').read_text(encoding='utf8').splitlines():
 cells=[x.strip() for x in line.strip().strip('|').split('|')]
 if not line.startswith('|') or len(cells)!=11:continue
 try:new=F(cells[2].replace('\\*',''));old=F(cells[3].replace('\\*',''))
 except (ValueError,ZeroDivisionError):continue
 bench.append({'task':cells[1],'M1_40k':str(old),'M1_80k':str(new),'delta_percentage_points':str(new-old)})
assert len(bench)==17
report={'tasks':bench,'improved':sum(F(x['delta_percentage_points'])>0 for x in bench),'declined':sum(F(x['delta_percentage_points'])<0 for x in bench),'same':sum(F(x['delta_percentage_points'])==0 for x in bench),'not_budget_controlled_same_checkpoint':True,'SWE_denominator':486,'HLE_star_text_subset':True}
assert [report[x] for x in ['improved','declined','same']]==[13,3,1]
(D/'benchmark-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'file_records':len(rows),'benchmark_tasks':17,'improved':13,'declined':3,'same':1},ensure_ascii=False))
