from pathlib import Path
import datetime,difflib,hashlib,json,importlib.metadata
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/seed-oss-primary-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf8',newline='\n') as f:f.write(data if isinstance(data,str) else json.dumps(data,ensure_ascii=False,indent=2)+'\n')
acq=json.loads((D/'acquisition.json').read_text(encoding='utf8'));files=acq['files'][:]
for name in ['README.md','LICENSE']:
    p=R/'.references/seed-intake-v1/repos/seed-oss'/name
    files.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size,'url':'https://github.com/ByteDance-Seed/seed-oss/blob/98e12be7c784c46ea98a4f816babb09965899ae0/'+name,'kind':'reused_locked_file'})
p=C/'context7-generation-excerpts.json'
files.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size,'url':'https://github.com/huggingface/transformers/blob/v4.57.3/docs/source/en/llm_tutorial.md','kind':'Context7_returned_excerpts'})
repo_notes={
'README.md':('full_text_read_by_union','当前补181–618行，前1–180行沿用seed-intake阅读；重读1–80核身份。woSyn仅合成指令数据；80Q/8KV/128head不同于hidden5120。RULER表128K，512K是上下文宣称；SWE评测框架、复测与引用值、缺失格分开。',[[1,180],[181,618]]),
'LICENSE':('full_text_read','201行Apache2.0文本；保留通知/修改说明/来源要求；末尾版权主体仍占位，按原文保留。仅记录许可身份，不添加法律推论。',None),
'MODEL_CARD.md':('full_text_read','52行；主要优化/评测英语，12T数据来源类别与2024-07知识截止；安全措施为开发方陈述，未给重建训练配方。Use列表与末段不修改许可的原文并存，不替作者作法律解释。',None),
'generate.py':('full_text_read','thinking_budget只进apply_chat_template；generate明确do_sample=False、max_new_tokens、use_cache；完整解码含输入。type=bool不能以字符串False关缓存；4/8bit与flash_attn只是未执行的配置入口。',None),
'vllm_chat.py':('full_text_read','localhost4321，extra_body.chat_template_kwargs传预算，max_tokens另限生成；T1.1/top_p.95。只读客户端，无服务或API调用。',None),
'vllm_tool_call.py':('full_text_read','本地get_weather演示及JSON参数；单次请求后parse_output，不构成完整工具回合。未联系天气服务。',None),
'vllm_output_parser.py':('full_text_read','流与非流路径都只取tool_calls[0]；流累积字符串、最后按工具名执行。仅用惰性本地假调用验证非流首项，未运行真实服务或声称流式全验证。',None),
'vllm_serve.sh':('full_text_read','localhost、TP8、BF16、seed_oss工具解析器与显式chat_template；只是启动示例，未运行或验证vLLM/GPU。',None),
'requirements.txt':('full_text_read','transformers>=4.55.0与README>=4.56.1不一致；accelerate/flash_attn下限仅记录，未照此安装。',None),
'thinking_budget.png':('image_viewed','实际看1图（三面板），工具显示缩放2048×562，原5353×1470。IFEval各档非单调，AIME24/LCB V6展示档位上升；Unlimited为条件名，不是无限输出；作者曲线未作本书实测。',None)}
rows=[]
for f in files:
    p=R/f['path'];assert sha(p)==f['sha256'];name=p.name
    row={k:v for k,v in f.items() if k!='reading_status_at_acquisition'}
    row.update(date='2026-10-26',new_full_paper_credit=0,new_Datawhale_credit=0)
    if '/repo/' in f['path'] or 'seed-intake-v1/repos/seed-oss' in f['path']:
        status,note,ranges=repo_notes[name];row.update(status=status,observation=note)
        if ranges:row['line_ranges']=ranges
    elif '/hf/' in f['path']:
        if name=='README.md':
            row.update(status='duplicate_body_mapped_and_all_differences_read',observation='630行正文复用仓库618行；新增YAML/型号提示及旧安装说明均读diff。HF仍指transformers提交56d68c6与vLLM>=0.10.0/nightly，仓库已更新。Instruct提示写Base-Instruct，保存此命名差异，不创造第四模型。')
        elif name in ['MODEL_CARD.md','LICENSE.txt']:
            canonical=C/'repo/MODEL_CARD.md' if name=='MODEL_CARD.md' else R/'.references/seed-intake-v1/repos/seed-oss/LICENSE'
            assert sha(p)==sha(canonical);row.update(status='byte_identical_duplicate_of_read_source',duplicate_of=canonical.relative_to(R).as_posix(),observation='SHA256与已读原件相同；三HF副本不重复增加全文信用。')
        elif name=='config.json':
            row.update(status='full_configuration_read_duplicate_mapped',observation='33行三份字节相同。query80/KV8/head128/hidden5120；attention_bias真、O/MLP无bias、embedding不绑、64层、27648FFN、155136词、524288上下文、RoPE1e7。',line_ranges=[[1,33]])
        elif name=='chat_template.jinja':
            row.update(status='full_template_read_duplicate_mapped',observation='171行三份相同；预算档位、-1省略、0预填、正值系统提示及roles/tools逐段读。number和integer映为int，JSON模式保留number；工具arguments应为字典。异常预算未充分验证。',line_ranges=[[1,171]])
        elif name=='generation_config.json':
            row.update(status='full_configuration_read',observation='woSyn只有tokenID/版本，Instruct另有T1.1/top_p.95，但两者未设置do_sample。Base文件不存在，不虚构。')
        elif name=='special_tokens_map.json':
            row.update(status='full_configuration_read_duplicate_mapped',observation='23行三份相同，仅BOS/EOS/PAD对象；不能从标签外观推断特殊token删除行为。')
        elif name=='tokenizer_config.json':
            row.update(status='selected_fields_read_duplicate_mapped',observation='读取非decoder字段及added_tokens_decoder IDs0–8；0–2 special真，3–8假，model_max_length约1e30是哨兵；无内嵌chat_template键，运行采用独立jinja。9–127占位条目未逐项语义通读。')
        elif name=='model.safetensors.index.json':
            row.update(status='structure_and_metadata_validated_not_weight_reading',observation='解析total_parameters/total_size、771键与15分片；meta参数名集合交叉一致。只列首尾示例，无任何权重分片下载/内容验证。')
        elif name=='tokenizer.json':
            row.update(status='loaded_by_tokenizer_not_full_vocabulary_reading',observation='11883696字节词表文件按LFS SHA核验并离线加载；实际19预算输入与标签/工具模板检查，未逐词或逐merge语义通读。')
        else:raise AssertionError(name)
    elif '/transformers-4.57.3/' in f['path']:
        if name=='configuration_seed_oss.py':row.update(status='full_file_read',observation='配置类默认hidden4096/RoPE10000不等于固定HF配置；head_dim显式或None时才由hidden/heads求值；参数并行计划仅阅读。')
        elif name=='modeling_seed_oss.py':row.update(status='selected_causal_LM_path_read',line_ranges=[[1,493]],observation='RMSNorm/SwiGLU/显式QKV/O形状、repeat_kv、RoPE、causal mask、DynamicCache、CausalLM与loss路径已读。末尾分类/问答包装未读，不冒称全transformers或vLLM审计。')
        else:row.update(status='cached_not_read',observation='modular生成源仅缓存；本阶段采用并阅读安装版本modeling实现，未给modular源码阅读信用。')
    elif name=='context7-generation-excerpts.json':
        row.update(status='returned_API_excerpts_read',observation='只读返回的max_new_tokens、do_sample、因果生成含输入与GenerationConfig片段；不是文档整页通读。此前一次组合输出被截断，未计读；后续有界调用已读。')
    else:row.update(status='identity_and_file_metadata_fields_inspected',observation='仅仓库版本、提交身份、选中文件blob/LFS与大小字段，用于固定快照和去重，不给技术全文阅读信用。')
    rows.append(row)
diffs=[]
orig=(R/'.references/seed-intake-v1/repos/seed-oss/README.md').read_text(encoding='utf8').splitlines()
for model in ['Seed-OSS-36B-Base','Seed-OSS-36B-Base-woSyn','Seed-OSS-36B-Instruct']:
    p=C/'hf'/model/'README.md'
    diffs.append('\n'.join(difflib.unified_diff(orig,p.read_text(encoding='utf8').splitlines(),fromfile='GitHub-fixed-README',tofile=model+'/README.md',n=2)))
write(D/'readme-differences.txt','\n\n'.join(diffs)+'\n')
runtime={n:importlib.metadata.version(n) for n in ['torch','transformers','tokenizers','jinja2','numpy','huggingface-hub']}
write(D/'runtime.json',runtime)
write(R/'research/reading/seed-oss-primary-v1.jsonl',''.join(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n' for x in rows))
manifest={'checked_at':acq['checked_at'],'github':acq['github'],'HF_repositories':acq['HF_repositories'],'sources':rows,'source_file_count':len(rows),'new_cached_files':43,'reused_old_files':2,'new_full_paper_credit':0,'new_Datawhale_credit':0,'upstream_weight_files_downloaded':0,'dependency_installs':0,'upstream_snapshots_committed':False,'runtime':runtime}
write(R/'research/manifests/seed-oss-primary-v1.json',manifest)
print({'source_files':len(rows),'runtime':runtime,'new_full_paper_credit':0,'Datawhale':0})
