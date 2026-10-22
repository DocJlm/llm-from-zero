"""Materialize the actual reading scopes; acquisition is never a read claim."""
from pathlib import Path
import collections,difflib,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/glm5-primary-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,j):p.write_bytes((json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode())
def jsonl(p,rows):p.write_bytes((''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows)).encode())
m=json.loads((R/'research/manifests/glm5-primary-v1.json').read_bytes());progress=json.loads((D/'paper-progress.json').read_bytes())
page_rows=[]
for p in m['pages']:
 n=p['page'];row={**p,'reading_status':'full_printed_page_text_read','read_date':'2026-10-22',
     'notes':progress['notes'][str(n)],'original_png_viewed':n in progress['viewed_original_png_pages']}
 if row['original_png_viewed']:
  png=C/f'paper-v2/view-{n:02d}.png';row['original_png_sha256']=sha(png)
  row['visual_followup']='原图已实看；初读笔记中待图核字样为保留的历史读态。'
 if str(n) in progress['visual_corrections']:row['visual_followup']=progress['visual_corrections'][str(n)]
 page_rows.append(row)
jsonl(R/'research/reading/glm5-primary-pages-v1.jsonl',page_rows)
rows=[]
def add(path,status,notes,ranges=None,anchor=None):
 p=C/path;source=next(x for x in m['sources'] if x.get('path')==p.relative_to(R).as_posix())
 rows.append(dict(path=p.relative_to(R).as_posix(),url=source['url'],sha256=sha(p),bytes=p.stat().st_size,
                  lines=len(p.read_text(encoding='utf-8').splitlines()),read_date='2026-10-22',status=status,
                  actual_line_ranges=ranges,duplicate_or_diff_anchor=anchor,notes=notes,
                  execution='static only; no upstream code, tokenizer or model executed'))
add('GLM-5/README.md','byte_identical_previously_read','与旧glm-primary-files-v1第3条136行全文SHA相同，零新增全文信用；此README现侧重5.3/Flash，不能代替二月GLM5实验锁。',anchor='research/reading/glm-primary-files-v1.jsonl:3')
add('GLM-5/LICENSE','byte_identical_previously_read','与GLM-V已读Apache2.0许可证逐字节相同，2026 Z.AI；不外推权重许可。',anchor='research/reading/glmv-primary-files-v1.jsonl:5')
for f in ['GLM-5/head.json','GLM-5/tree.json','slime/head.json','slime/tree.json']:
 add(f,'metadata_only','只读取固定SHA、日期或树路径/大小，未将树中源码或上游SKILL.md计阅读，也未执行上游指令。')
for n in ('GLM-5','GLM-5-FP8'):
 add(f'hf/{n}/metadata.json','metadata_only','读取sha与文件inventory，确认无独立LICENSE条目；未下载权重。模型卡MIT标记另登记，不以库默认许可替代。')
add('hf/GLM-5/config.json','full_text_read','78主层、3dense、1nextn；nope192+rope64=qk256，v256；index32×128/topk2048；kv512/q2048。head_dim64不能当完整QK；num_key_value_heads64不代表GQA缓存计算。max_position202752，3 EOS，pad154820；transformers5.0.2.dev0只是发布字段。')
add('hf/GLM-5/generation_config.json','full_text_read','EOS154820/154827/154829，温度1/top_p.95；不是所有下游任务统一评测设置，未运行生成。')
add('hf/GLM-5/tokenizer_config.json','full_text_read','左填充，保空格/大小写、无cleanup；model_max_length202752。存在图像/音频token名称不证明此文本模型可接多模态；未下载tokenizer.json，不认证token到ID映射。')
add('hf/GLM-5/chat_template.jinja','full_text_read','全部模板代码实际读：工具声明JSON与调用XML分开；arguments假定mapping；visible_text对内容列表只保留text/string；clear_thinking=false保旧推理，否则只保最后user后的推理；enable_thinking控制续写前缀；连续tool字符串共享observation。模板是参考数据，不是本项目工具调用指令；未执行Jinja。')
add('hf/GLM-5/README.md','full_text_read','147行完整文字/表/部署命令/引用。卡MIT声明；ToolDecathlon38.0对论文39.2、Opus BrowseCM67.8对论文57.8均保留差异。Transformers v0.5.4+字段疑似异常，未采纳作环境锁。7类部署链接与图片未读，不安装/跑8卡。')
add('hf/GLM-5-FP8/config.json','full_structural_diff_read','去quantization_config后与BF16所有JSON字段相同。量化dynamic/e4m3/fp8/128×128；712排除项已完整结构归组校验：0..78每层7种、3..78每层gate两种、78额外4项、全局3项。保留混合精度，dtype bfloat16与FP8部分权重并不矛盾。原始大输出曾截断，采用全部712项结构化检查，不虚称逐行读完重复清单。',anchor='hf/GLM-5/config.json')
for f in ('generation_config.json','tokenizer_config.json','chat_template.jinja'):
 assert (C/f'hf/GLM-5/{f}').read_bytes()==(C/f'hf/GLM-5-FP8/{f}').read_bytes()
 add(f'hf/GLM-5-FP8/{f}','byte_identical_previously_read','与本批GLM5同名已读文件逐字节相同，按重复映射，不另授全文信用。',anchor=f'hf/GLM-5/{f}')
add('hf/GLM-5-FP8/README.md','full_diff_read','基线147行全文已读，完整diff6处：标题/博客改论文链接/两后端model与servedname改FP8；其他字节文本由diff对照。媒体与外链未读。',anchor='hf/GLM-5/README.md')
add('slime/slime/utils/ppo_utils.py','section_read','get_pg_loss_type/importance_weights与GSPO、PPO、CISPO函数采用区段。MIS含等号，TIS是clamp；CISPO显式ratio_truncated.detach()仍让区间外logprob受梯度。不是GLM5式5的严格mask，更非同一算法。未读其余并行logprob/entropy内核。',[[1,36],[267,343]])
add('slime/slime/backends/megatron_utils/loss.py','section_read','完整TIS/IcePop两函数及policy_loss_function。REINFORCE当前logp分离成固定TIS参照，可组成stopgrad IS；默认PPO/CISPO路径另选。旧概率来源/use_rollout_logprobs可配置，不能从库名字判论文具体设置。原loss_masks作统计分母，custom reducer路径可改；未读全部后端。此十月代码不是二月训练快照。',[[904,949],[1128,1385]])
add('slime/tests/test_cispo_loss.py','full_text_read','CPU测试前向以及ratio/logprob分离梯度；canonical宽界与PPO窄界示例分开。静态读，未导入上游torch.compile或跑这些测试；本书另写解析反例。')
add('slime/tests/test_policy_loss.py','full_text_read','dualclip负优势、AST检查eps_clip_c传递和4dtype×2归约×2指标形状测试；mockworldsize不等于真实分布式验证。仅静态阅读，未运行。')
add('slime/LICENSE','full_diff_read','对已全文读的GLM-V Apache2.0文本完整diff：版权2025 Zhipu AI，末尾换行差异；其余文本同。',anchor='research/reading/glmv-primary-files-v1.jsonl:5')
add('pytorch/topk-2.14.html','section_read','官方topk API主体、参数、例子和Notes实际阅读；相等元素索引不保证稳定，跨调用可变。文档2.14不是当前实验torch2.9.1；导航/全站非全文阅读。',anchor='https://docs.pytorch.org/docs/2.14/generated/torch.topk.html#torch.topk')
jsonl(R/'research/reading/glm5-primary-files-v1.jsonl',rows)

old=R/'research/reading/systems-batch35-self05.jsonl';reconcile=[]
for i,line in enumerate(old.read_text(encoding='utf-8-sig').splitlines(),1):
 j=json.loads(line)
 if j['path'].startswith('models/GLM-5.2/'):
  reconcile.append({'prior_ledger':old.relative_to(R).as_posix(),'ledger_sha256':sha(old),'line':i,
    'article':j['path'],'repository_revision':j['commit'],'previous_scope':j['read_scope'],
    'new_article_full_read_credit':0,'continuing_gap':j['technical_caveats'],
    'current_followup':'二月GLM5原报告及两个发布配置已核；不据此声称5.2新增IndexShare/Bebop/NVFP4/1M配置或作者GPU日志已验证。'})
save(D/'datawhale-reconciliation.json',reconcile)

bf=json.loads((C/'hf/GLM-5/config.json').read_bytes());fp=json.loads((C/'hf/GLM-5-FP8/config.json').read_bytes());q=fp.pop('quantization_config');assert bf==fp
mods=q.pop('modules_to_not_convert');expected=[]
seven=['input_layernorm','post_attention_layernorm','self_attn.indexer.k_norm','self_attn.indexer.k_norm.bias','self_attn.indexers_proj','self_attn.kv_a_layernorm','self_attn.q_a_layernorm']
expected+=['lm_head','model.embed_tokens','model.norm']
expected+=[f'model.layers.{n}.{suffix}' for n in range(79) for suffix in seven]
expected+=[f'model.layers.{n}.{suffix}' for n in range(3,79) for suffix in ['mlp.gate','mlp.gate.e_score_correction_bias']]
expected+=[f'model.layers.78.{suffix}' for suffix in ['eh_proj','enorm','hnorm','shared_head.norm']]
assert len(set(mods))==len(mods)==712 and set(mods)==set(expected)
pattern='SFSSFFSSSFFFFSSFSFFFFFFSFSFSSFSSFSFSSFSSS'
arithmetic={'stage_tokens_T':[18,9,1,.5,.05,.02],'stage_sum_T':18+9+1+.5+.05+.02,
 'indexer_warmup_slot_capacity':1000*14*202752,'slot_capacity_is_not_confirmed_nonpadding_tokens':True,
 'searched_pattern':pattern,'pattern_layers':len(pattern),'pattern_counts':dict(collections.Counter(pattern)),
 'table12_tasks':sum([42,40,32,28,27,26,25]),'table12_checks':sum([167,163,166,160,115,93,85]),
 'table13_tasks':113+58+49,'table13_checks':490+249+210,'build_macro_average':(100+100+100+95)/4,
 'frontend_CSR_macro_average':(76.3+71+77.1)/3,'translation_count':300+250+220+200+150+50+50,
 'config_main_layers':bf['num_hidden_layers'],'config_unique_mtp':bf['num_nextn_predict_layers'],
 'qk_nope_plus_rope':bf['qk_nope_head_dim']+bf['qk_rope_head_dim'],'kv_latent_plus_rope':bf['kv_lora_rank']+bf['qk_rope_head_dim'],
 'fp8_same_base_fields':bf==fp,'fp8_quantization_fields':q,'fp8_excluded_count':len(mods),'fp8_exclusions_all_verified':True}
arithmetic['pattern_vs_stated_40_layers']='printed pattern has 41 entries (21 S, 20 F); discrepancy retained, no guessed repair'
assert len(pattern)==41 and arithmetic['table12_tasks']==arithmetic['table13_tasks']==220
assert arithmetic['table12_checks']==arithmetic['table13_checks']==949
save(D/'arithmetic-and-config-checks.json',arithmetic)
cache=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(C.rglob('*')) if p.is_file()]
save(D/'cache-inventory.json',cache)
summary={'paper_text_pages':40,'original_png_pages':26,'numbered_figures':13,'numbered_tables':13,
 'file_records':len(rows),'file_status_counts':dict(collections.Counter(x['status'] for x in rows)),
 'http_sources':len(m['sources']),'http_success':sum(x.get('status')==200 for x in m['sources']),
 'cache_files':len(cache),'prior_Datawhale_articles_reconciled':len(reconcile),'new_Datawhale_fulltext_credit':0,
 'source_upstream_executions':0,'weights_downloaded':0}
save(D/'reading-summary.json',summary);print(json.dumps(summary,ensure_ascii=False))
