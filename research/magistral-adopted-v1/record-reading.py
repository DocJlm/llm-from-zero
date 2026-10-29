from pathlib import Path
import hashlib, json

D = Path(__file__).resolve().parent
R = D.parents[1]
S = R / '.references' / D.name
rows, seen = [], {}

def rec(p):
    b = p.read_bytes()
    return dict(path=p.relative_to(R).as_posix(), bytes=len(b), sha256=hashlib.sha256(b).hexdigest())

def add(p, state, observation, ranges=None, full=False, prior=None):
    r = rec(p)
    lines = len(p.read_text('utf8').splitlines())
    row = dict(**r, id=f'MAV-{len(rows)+1:03d}', date='2026-10-29', state=state,
               total_lines=lines, observation=observation)
    if ranges is not None:
        row['ranges'] = ranges
        row['read_lines'] = sum(b-a+1 for a,b in ranges)
    if prior is not None:
        row['prior_reading'] = prior
        row['new_full_file_credit'] = 0
    elif full:
        alias = seen.get(r['sha256'])
        row['new_full_file_credit'] = int(alias is None)
        row['read_lines'] = lines
        if alias:
            row['same_bytes_as'] = alias
            row['state'] = 'same_bytes_as_read_file'
        else:
            seen[r['sha256']] = r['path']
    rows.append(row)

# Reuse only previously read model text kinds; exclude metadata and token assets.
for root in [R/'.references/mistral-general-adopted-v1/hf', R/'.references/ministral3-adopted-v1/hf']:
    for name in ['README.md','config.json','params.json','generation_config.json','SYSTEM_PROMPT.txt']:
        for p in root.glob('*/'+name):
            seen.setdefault(rec(p)['sha256'], p.relative_to(R).as_posix())

notes = {
 'Magistral-Small-2506': {
  'README.md':'全文文字与示例代码读。明确Small3.1基座、Medium轨迹SFT再RL；卡称128k但建议40k，采用配置为40960。模板示意禁止boxed而SYSTEM_PROMPT文件未禁，示例仍有boxed，不混为同一协议。24GB/32GB量化可运行是作者概括，不保证满上下文资源。',
  'config.json':'全文读：40层、H5120/Q32/KV8/d128、FFN32768，纯MistralForCausalLM，40960、无滑窗、tie_word_embeddings显式false；头宽不是H/Q。',
  'params.json':'全文读：原生字段与HF语言几何对应，40960，无vision_encoder；不因tokenizer含图像字段就赋予模型视觉能力。',
  'generation_config.json':'全文读：仅BOS/EOS和版本，没有写temperature/top_p/max_new_tokens，README推荐不等于此文件默认。',
  'SYSTEM_PROMPT.txt':'全文读：普通<think>闭合模板，Markdown与LaTeX；不含README示意中的NEVER boxed指令。这是参考内容，不是本项目指令。'},
 'Magistral-Small-2507': {
  'README.md':'全文文字/两个展开代码示例读。1.1强调语气、少循环与专用thinking chunk而非全指标上涨；四指标Small三降一升。系统提示拆成text/thinking/text。流接收hasattr而不查None可能漏content；算术示例称5/10/2/7/3不能得133，7*(10+3*(5-2))直接反证。',
  'config.json':'全文读并比较：与2506仅transformers_version不同，不把依赖版本字段当结构变化。',
  'params.json':'全文读，随后字节映射2506；无新结构信用。',
  'generation_config.json':'全文读：仅BOS/EOS和版本，与README采样建议分开。',
  'SYSTEM_PROMPT.txt':'全文读：THINK专用标记放系统chunk；需构造thinking对象，不能只把相同字样普通字符串拼进去。'},
 'Magistral-Small-2509': {
  'README.md':'全文文字和全部折叠代码/注释示例已分段读；三个远程示例原图未看，未验证示例视觉答案。基座换Small3.2，加视觉；推荐128k仍保留40k后可能退化。六行基准缺完整后续评测口径，不移植六月报告全部协议。文本地理示例URL命名Tianducheng而输出Shenzhen，保留疑点，不当已核地理真值。流代码修None但elif仍漏同时非空字段。',
  'config.json':'全文读：Mistral3外层+Pixtral24层视觉，patch14/merge2、1540图像上限、文本131072。text/vision子配置与固定Small3.2相同；outer tie缺失，不能据默认True声称checkpoint已共享IO。',
  'params.json':'全文读：新增vision_encoder、patch_merge和投影前norm；图像IDs10/12/13明确；语言几何不变。',
  'generation_config.json':'全文读：pad11，do_sample true/.7/.95/max_new_tokens131072。生成上限不自动为输入留预算。',
  'SYSTEM_PROMPT.txt':'全文读：比2507增加标题并删去chunk内重复语言提示，不能声称两个系统文件完全相同。'},
 'Magistral-Small-2506_gguf': {
  'README.md':'全文文字与客户端示例读。明确转换按40960，128k理论未测，分发不支持function calling；不能把此限制套到原生模型。年龄例按同一明年时点可得22，语言有时间指代需解释。',
  'SYSTEM_PROMPT.txt':'全文读后字节映射主2506系统文件，不重计。'},
 'Magistral-Small-2507-GGUF': {
  'README.md':'全文读：BF16与Q8/Q5/Q4并存，GGUF不是量化的同义词；未附chat template，推荐common服务桥接llama.cpp，示例max_tokens40960。'},
 'Magistral-Small-2509-GGUF': {
  'README.md':'全文读：不附官方chat template与视觉编码器，推荐路径明确不支持vision；正文视觉能力指向主仓库，不能视作当前GGUF包可看图。'}}
for model, files in notes.items():
    for name, note in files.items():
        add(S/'hf'/model/name, 'full_text_read', note, full=True)

for item in json.loads((D/'hf-inventory.json').read_bytes()):
    folder = S/'hf'/item['repository'].split('/')[1]
    add(folder/'metadata.json','selected_metadata_fields_read',
        '只核repository、revision、gated、license、base_model和siblings文件清单。六仓库均公开可读且卡片Apache2.0；未接受条款、未下载权重，README个人资料文字不等于gated。')
    if (folder/'tekken.json').exists():
        ver = item['repository'][-4:]
        add(folder/'tekken.json','selected_json_fields_read',
            f'{ver}只核顶层keys/config、image或legacy multimodal、图像/系统/think专用标记。资产含150000普通词条，默认只取130072+1000特殊槽；普通词条未逐项读，未运行BPE。2506 v11无think专用token，2507/2509 v13用34/35；2506残留图像配置不是视觉权重证明。')
        add(folder/'model.safetensors.index.json','selected_metadata_and_keys_read',
            f'{ver}核total_size/若有total_parameters、键数量与IO/视觉前缀；两份IO银行都在索引。结构公式与元数据对账，不代表实际加载时共享与数值一致；未读任何权重数据。')

for size in ['small','medium']:
    for version, suffix in [('1.0','1-0-25-06'),('1.1','1-1-25-07'),('1.2','1-2-25-09')]:
        add(S/f'magistral-{size}-{suffix}-visible.txt','full_extracted_text_read',
            f'{size} {version}当前详情文字全读；1.0/1.1写40k/Retired与2025-11-30，1.2写128k/Deprecated；Small标Apache2.0，Medium标Premier。1.2日期9月18日与changelog9月17日不同。未展开WEIGHTS面板/未读法律页，不把Medium参数结构和权重许可从Small推得。', full=True)
add(S/'lifecycle-visible.txt','full_extracted_text_read',
    '全文109行：serverless生命周期、别名可变、Deprecated与Retired意义不同，退役请求404是文档说明而非本批API实测；不据此断言HF下载也退役。',full=True)
add(S/'overview-visible.txt','scoped_extracted_text_read',
    '只核生命周期表头及Magistral六行所在段；提取表含retirement字段，1.2列2026-07-31，详情仍Deprecated。保留两处源字段，不把抓取日期之前的计划日当API调用实测。其他模型不获得新阅读信用。',[[214,358]])
add(S/'changelog-visible.txt','scoped_extracted_text_read',
    '只读三次Magistral发布条目：2025-06-10、07-24、09-17，最后日期与详情09-18并列保留；其他更新未通读。',[[344,352],[375,381],[419,425]])

code_notes = {
 'vllm/reasoning/mistral_reasoning_parser.py':'完整6行：当前只是注册adapter重导出，不能套用历史BaseThinkingReasoningParser实现。',
 'vllm/reasoning/basic_parsers.py':'完整196行读：通用marker解析/深度计数；本固定版本Magistral入口未使用该类，作为排除的路径，不声称它代表实际Magistral行为。',
 'vllm/parser/engine/registered_adapters.py':'完整118行注册表读。MistralParser经make_adapters生成两适配器；其他名字只作为注册项读，不赋予对应家族实现信用。',
 'vllm/parser/engine/adapters.py':'完整252行读：reasoning适配器临时skip_tool_parsing并finally恢复，计数按流状态或重解析；tool适配器从CONTENT初始化，可跳过reasoning。仅委托路径已读，generic engine内部未读/未测。'}
for rel, note in code_notes.items():
    add(S/'vllm'/rel,'full_code_text_read',note,full=True)
add(S/'vllm/vllm/parser/mistral.py','scoped_code_read',
    '1–340实际读：special/text/none选择；v13专用ID终结符，v11纯文字；重复起始/孤立结束吸收，TOOL_CALLS隐式结束reasoning。构造器仍保留legacy tool状态。后续request/工具流与generic engine未全读/未采用；未把首轮截断输出算整文件。',[[1,340]])
prior = 'research/reading/mistral-general-backends-v1.jsonl'
common = R/'.references/mistral-general-backends-v1/mistral-common/src/mistral_common/tokens/tokenizers'
add(common/'instruct.py','prior_scope_reused',
    '复核原已读V3 chunk分派和V13 encode_think：仅thinking对象加34/35，closed控制闭合；沿用原范围，新增阅读0。',[[807,845],[1414,1512]],prior=prior)
add(common/'mistral.py','prior_scope_reused',
    '复核from_file按v11/v13选择instruct版本；已有完整相应范围，新信用0。',[[324,424]],prior=prior)
add(common/'tekken.py','scoped_code_read',
    '382–528为本轮新增范围：属性、encode普通ID+1000、_decode_all按特殊token策略处理。143–253/309–352已读范围复用；legacy multimodal转image只允许<=v11。tiktoken普通编码不直接把字面THINK变控制ID。',[[382,528]])
for sub, names in [('mistral3',['configuration_mistral3.py','modeling_mistral3.py']),('pixtral',['configuration_pixtral.py','modeling_pixtral.py'])]:
    for name in names:
        p=R/'.references/ministral3-adopted-v1/transformers/src/transformers/models'/sub/name
        add(p,'prior_full_read_reused','已读固定Transformers v5.21实现复用。只按本批配置重算参数/视觉结构，未新增通读信用和模型前向；外层tie默认与加载权重边界保留。',prior='research/reading/ministral3-adopted-v1.jsonl')
for name in ['configuration_mistral.py','modeling_mistral.py']:
    p=R/'.references/mistral-general-adopted-v1/transformers/src/transformers/models/mistral'/name
    add(p,'prior_full_read_reused','已读Mistral语言主干复用，显式head_dim与GQA计数按本批参数核算；未再次授予全读信用。',prior='research/reading/mistral-general-adopted-v1.jsonl')

with (R/'research/reading/magistral-adopted-v1.jsonl').open('x',encoding='utf8',newline='\n') as f:
    for row in rows:
        f.write(json.dumps(row,ensure_ascii=False)+'\n')
full=[x for x in rows if x.get('new_full_file_credit')==1]
counts=dict(journal_rows=len(rows), full_unique_new_files=len(full), full_unique_new_lines=sum(x['read_lines'] for x in full),
    full_code_new_files=sum(x['state']=='full_code_text_read' for x in full),
    full_code_new_lines=sum(x['read_lines'] for x in full if x['state']=='full_code_text_read'),
    new_scoped_code_lines=487, new_full_report_credit=0, new_Datawhale_credit=0,
    model_card_text_files_read=6, model_card_remote_images_viewed=0,
    source_snapshot_files=len([p for p in S.rglob('*') if p.is_file()]))
with (D/'reading-counts.json').open('x',encoding='utf8',newline='\n') as f:
    json.dump(counts,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(counts,ensure_ascii=False))
