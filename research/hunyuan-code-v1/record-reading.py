from pathlib import Path
import json,hashlib,ast
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;OLD=R/'.references/hunyuan-intake-v1/large/repo';NEW=R/'.references/hunyuan-code-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def row(p,status,scope,note):return {'path':p.relative_to(R).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size,'status':status,'read_scope':scope,'note':note,'new_Datawhale_credit':False}
rows=[]
p=OLD/'models/modeling_hunyuan.py';rows.append(row(p,'cumulative_full_text_read',{'this_batch':[[228,393],[500,511],[719,1339],[1401,1715]],'inherited':[[1,227],[394,499],[512,718],[1340,1400]],'total_lines':1715},'补读1114行后累计全部；Flash/SDPA与普通分支逐层缓存，SDPA回退漏kv_states；LM仅CE且MoE丢弃辅助loss；分类分支仅静态读，未运行。'))
for name,note in {
 'models/tokenization_hy.py':'343行全读；行序重编rank、127957普通/209特殊、NFC、默认允许特殊符号，get_vocab不含特殊项；实际基础编码与字典回存通过。',
 'models/test.py':'35行全部；只打印编码解码和模板，不含正确性断言；未直接执行脚本的相对路径AutoTokenizer下载入口。',
 'train/train.sh':'所有行；两节点IP/模型路径占位、配置外推值和已有权重分支的参数优先级分开；未执行。',
 'examples/README.md':'123行含全部保存日志与脚本链接；作者历史实体抽取日志不是本书测量，图像/外链未看；引用train/README.md不在固定树。',
 'LICENSE.txt':'77行含社区协议与AUP全文；保留来源名称和适用边界记录，上游模型代码/词表不随本书再分发，不提供法律意见。',
 'Notice':'78行全文；社区协议与第三方VLLM Apache文本分开，不因为训练文件有Apache头就把整个模型许可等同Apache。'
}.items():
 p=OLD/name;rows.append(row(p,'full_text_read',f"1-{len(p.read_text(encoding='utf8').splitlines())}",note))
p=OLD/'train/train.py';rows.append(row(p,'cumulative_full_text_read',{'this_batch':[[1,230]],'inherited':[[231,381]],'total_lines':381},'补齐参数、Dataset和collator；zip对齐extra0/eos缺schema验证，截断可零目标；普通Trainer微调入口不包含专家LR专组或原预训练配方。'))
for name,note in {
 'github/train/requirements.txt':'全部固定Transformers4.41.2/DeepSpeed0.15.1与未固定peft；未安装。',
 'github/train/ds_zero3_offload_no_auto.json':'所有JSON字段；BF16、ZeRO3优化器CPUoffload，无单独专家学习率定义；未执行DeepSpeed。',
 'transformers-v4.57.3/cache_explanation.md':'官方说明全文；采用Cache.update/序列位置/legacy转换范围，示例模型不下载不运行。'
}.items():
 p=NEW/name;rows.append(row(p,'full_text_read',f"1-{len(p.read_text(encoding='utf8').splitlines())}",note))
p=NEW/'transformers-v4.41.2/cache_utils.py';rows.append(row(p,'partial_text_read',[[1,188]],'只读Cache与DynamicCache；按层append/cat、seen_tokens仅layer0更新，旧get_usable_length接口。Sink/Static未读未执行。'))
p=R/'.venv-dense/Lib/site-packages/transformers/trainer.py';rows.append(row(p,'partial_text_read',[[1210,1325]],'仅读取当前4.57.3默认优化器接口及decay/no_decay分组开头；未运行Trainer或宣称其全部优化器/DeepSpeed行为已验证。'))
# Exact executable-body deduplication; comments/headers remain distinct source provenance.
dedup=[]
for variant in ['Hunyuan-A52B-Pretrain','Hunyuan-A52B-Instruct','Hunyuan-A52B-Instruct-FP8']:
 for name in ['modeling_hunyuan.py','tokenization_hy.py']:
  p=NEW/'hf'/variant/name;original=OLD/'models'/name
  assert ast.dump(ast.parse(p.read_text(encoding='utf8')),include_attributes=False)==ast.dump(ast.parse(original.read_text(encoding='utf8')),include_attributes=False)
  dedup.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'maps_to':original.relative_to(R).as_posix(),'AST_identical':True,'difference':'license header only; FP8 tokenizer also one blankline','new_full_body_read_credit':False})
 for name in ['tokenizer_config.json','generation_config.json']:
  p=NEW/'hf'/variant/name;json.loads(p.read_bytes());rows.append(row(p,'full_text_read','entire JSON','模板first-role条件与GitHub不同；空system含dict.update；三个生成配置stop和pad按产物记录，配置上限不是能力测量。'))
for p in [NEW/'github/models/hy.tiktoken']+[NEW/'hf'/v/'hy.tiktoken' for v in ['Hunyuan-A52B-Pretrain','Hunyuan-A52B-Instruct','Hunyuan-A52B-Instruct-FP8']]:
 rows.append(row(p,'machine_dictionary_verified_not_prose_read','127957 rows uniqueness/rank order/byte identity','四份同字节；逐行机器解析不等于人工读完每个token。'))
(R/'research/reading/hunyuan-large-code-files-v1.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf8')
(D/'source-deduplication.json').write_text(json.dumps({'code_bodies':dedup,'four_vocabs_identical':True,'old_paper_reading_credit_unchanged':True},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print({'records':len(rows),'deduplicated_bodies':len(dedup),'modeling_cumulative_lines':1715,'new_modeling_lines':1114,'train_cumulative_lines':381})
