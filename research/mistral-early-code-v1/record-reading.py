from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references/mistral-early-code-v1'
def rec(p):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
notes={
 'mistral7b-release':{
  'LICENSE':'201行Apache2.0全文及附录已读；保留许可、来源、修改标记与不背书要求。本批源快照不提交，研究脚本通过路径读取所核原件。',
  'README.md':'95行全部文字/命令/示例/引用已读，5幅正文图另看；示例输出是上游展示，不计本书运行。传播示意不证明无限长正确性。安装命令未执行。',
  'main.py':'137行全读。生成每batch按块填充，所有当前块须非空；不按EOS提前结束，max_tokens是额外步数。跨块下一token分数用前块末logits。interactive参数temperature未传给generate；不照抄作新教程。',
  'mistral/cache.py':'213行全读。绝对positions与取模cache_positions分开，先interleave旧KV再写当前末W；decode可用物理槽顺序。矩形cache最大batch与有效batch分开，reset只清逻辑长度。三种mask构造交给未固定版本xformers。',
  'mistral/model.py':'223行全读。GQA连续重复KV头；RoPE先加在K再写缓存；SwiGLU、RMSNorm浮点提升与残差顺序。Transformer构造把128000位置频率表放CUDA，不能直接声称原包CPU可跑。',
  'mistral/rope.py':'22行全读。相邻偶奇坐标转复数，theta默认10000，float32构造频率，再转回输入dtype；绝对位置不取cache模。',
  'mistral/tokenizer.py':'36行全读。SentencePiece包装与BOS插入，EOS/PAD只暴露ID；未下载tokenizer.model或执行SentencePiece，不能据包装验证词表行为。',
  'one_file_ref.py':'365行全读。预填充triu(diagonal=-W)含当前W+1个位置，但cache只W；prefill仅取当前块，不能当通用后续分块实现。CUDA硬编码、贪心与prompt补齐流程均保留；只在有限AST入口核算术。',
  'requirements.txt':'4行全读：fire/sentencepiece/torch/xformers均未固定版本，不能复原作者当时依赖或当前可安装性。',
  'test_generate.py':'94行全读。原测试需要CUDA和xformers；对比logprob用zip未先逐条验证长度。测试存在不等于本批执行或全面覆盖。'
 },
 'mixtral-initial-support':{
  'README.md':'176行全读。新增MoE及逐层PP说明，明示无microbatching，PP不是EP。云部署/衍生应用只读链接，不跟随扩大课程。8幅独立assets实际查看，未执行任何安装/下载权重命令。',
  'main.py':'167行全读。sliding_window=None时cache按最长prompt+max_tokens覆盖整段；仍总是建cache。temperature变为必填，新增PP演示；本批不运行通信。原非空分块与EOS行为仍保留。',
  'mistral/model.py':'369行全读。可选MoE/滑窗；无滑窗theta默认1e6，显式参数优先。cache=None时attention bias传None且flatten跨样本，因此该入口不能直接当因果生成参照。meta构造/按层PP切片/按rank筛state_dict/mmap读取只按采用范围说明。',
  'mistral/moe.py':'34行全读。2D token输入topk后以float32 softmax再转回dtype，逐专家累加；空专家仍收到空tensor。没有训练、aux loss或expert-parallel路由实现。',
  'mistral/rope.py':'22行全读，与7B内容仅theta必填的接口区别；频率选择由调用者完成，不凭函数名认定同一模型位置配置。',
  'moe_one_file_ref.py':'541行全读（1–280、281–541）。支持B×T×D的MoE展平/还原，完整因果prefill与惰性KV。max_tokens在range(min_prompt_len,max_tokens)中是总位置终点，不同于模块化generate的新token预算。后续多token块没有读取旧cache，不能直接泛化。',
  'requirements.txt':'5行全读，torch>=2.1.0，其余xformers/simple-parsing等未固定。未安装，不把from_folder的mmap/assign路径称为已验证。',
  'test_generate.py':'96行全读。仍调用generate而不传新增必填temperature；与当前同提交main签名不一致。原CUDA测试未运行，后续只做签名/受控调用核查。'
 }}
rows=json.loads((D/'acquired-code.json').read_bytes());journal=[];canonical={}
for row in rows:
    sha=row['sha256'];key=(row['label'],row['repository_path'])
    duplicate=sha in canonical
    if duplicate:
        observation='与已读'+canonical[sha]+'字节相同；以Git blob与SHA256映射复用，不另记内容阅读。'
    else:
        observation=notes[row['label']][row['repository_path']];canonical[sha]=row['label']+'/'+row['repository_path']
    journal.append({'source':row['repository_path'],'label':row['label'],'commit':row['commit'],'file':rec(R/row['path']),
        'state':'duplicate_content_reused' if duplicate else 'full_file_text_read','total_lines':row['lines'],
        'ranges':[[1,row['lines']]],'canonical_content':canonical[sha],'observation':observation})
hf=[json.loads(s) for s in (D/'hf-acquired.jsonl').read_text('utf8').splitlines()]
hfnotes={
 'Mistral-7B-v0.1/README.md':'48行全文。基座模型卡称GQA/SWA/byte-fallbackBPE，未等同实际检查tokenizer；原all-benchmarks说法仍受上一批NQ反例限制。当前卡片不当作2023发布原件。',
 'Mistral-7B-v0.1/config.json':'24行全文。window4096、max_position32768、theta10000、无共享embedding、BF16；config容量不等于报告8192训练长度，缺训练token总量仍未知。',
 'Mistral-7B-v0.1/generation_config.json':'6行全文。BOS1/EOS2与4.34.0.dev0元数据，不代表本批安装该版本或核过tokenizer模型。',
 'Mixtral-8x7B-v0.1/README.md':'117行全文含折叠代码。说明HF与原torrent的名字/格式不同；“尚不能HF实例化”与后文HF示例并存，不直接照抄兼容/精度承诺。所有代码未执行。',
 'Mixtral-8x7B-v0.1/config.json':'29行全文。8专家选2、无滑窗、32768位置、theta1e6；router_aux_loss_coef=.02是此配置字段，不证明原始预训练损失配方。',
 'Mixtral-8x7B-v0.1/generation_config.json':'6行全文。BOS1/EOS2与4.36.0.dev0；采样/停止行为还由调用入口决定。'}
for row in hf:
    p=R/row['path'];short=row['repository'].split('/')[-1]
    if row['kind']=='model_metadata':
        journal.append({'source':row['repository'],'file':rec(p),'state':'metadata_fields_inspected',
          'scope':['sha','siblings.rfilename'],'observation':'仅固定当前仓库revision和允许取得的文本清单；不是完整模型元数据或检查点阅读。'})
    else:
        count=len(p.read_text('utf8').splitlines())
        journal.append({'source':row['repository']+'/'+p.name,'commit':row['commit'],'file':rec(p),
            'state':'full_file_text_read','total_lines':count,'ranges':[[1,count]],'observation':hfnotes[short+'/'+p.name]})
image_notes={
 'full_attention.png':'下三角含自身；右上角不可见，完整attention也必须保持因果。',
 'sliding_attention.png':'图中W3每行最多3个1，包含自身，与one_file_ref的-W下界不同。',
 'attention_through_layers.png':'层间可达范围示意，不是128K检索成绩或已分配KV长度。',
 'rolling_cache.png':'多条序列在固定槽中各自增长/回绕，物理槽号与绝对词序不同。',
 'chunking.png':'第三块4×12可见掩码，每行4个1，旧缓存和当前块联合遮蔽。',
 'kv_padding.png':'各batch的KV预留区间等宽，实际query长度不一；空白区域不能混入有效attention。',
 'padding.png':'无跨样本可见性的分块局部因果图；非零输入长度只决定各块边界。',
 'smoe.png':'两个专家输出按门权汇合，路由不是挑选一整台独立聊天模型。'}
for row in json.loads((D/'acquired-images.json').read_bytes()):
    journal.append({'source':row['repository_path'],'commit':row['commit'],'file':rec(R/row['path']),
        'state':'original_image_viewed','observation':image_notes[Path(row['path']).name]})
with (R/'research/reading/mistral-early-code-v1.jsonl').open('x',encoding='utf8',newline='\n') as f:
    for row in journal:f.write(json.dumps(row,ensure_ascii=False)+'\n')
summary={'journal_records':len(journal),'repository_mapped_files':22,'repository_distinct_texts_read':18,
    'repository_mapped_lines':3615,'repository_distinct_lines_read':2800,'HF_full_text_files':6,'HF_text_lines':230,
    'unique_full_text_files_read':24,'unique_full_text_lines_read':3030,'original_images_viewed':8,
    'metadata_records_scoped':2,'alias_records':4,'new_paper_credit':0,'new_Datawhale_credit':0}
assert len(journal)==38
with (D/'reading-counts.json').open('x',encoding='utf8',newline='\n') as f:json.dump(summary,f,indent=2);f.write('\n')
print(json.dumps(summary))
