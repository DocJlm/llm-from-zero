"""Record actual official-file scopes, retaining unread code/media and duplicate mappings."""
from pathlib import Path
import hashlib,json,difflib,collections
R=Path(__file__).resolve().parents[2];C=R/'.references/chatglm-primary-v1';O=R/'research/chatglm-primary-v1';M=R/'research/manifests/chatglm-primary-v1.json';m=json.loads(M.read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest();rows=[]
source={x['path'].split('chatglm-primary-v1/',1)[1]:x for x in m['sources'] if 'path' in x}
def add(path,note,status='full_text_read',ranges=None,baseline=None):
    p=C/path;entry={'cache':p.relative_to(R).as_posix(),'url':source[path]['url'],'sha256':sha(p.read_bytes()),'lines':len(p.read_text(encoding='utf-8').splitlines()),'status':status,'note':note,'upstream_code_executed':False}
    if ranges:entry['line_ranges']=ranges
    if baseline:entry['baseline']=baseline
    rows.append(entry)
add('GLM-4/README.md','全文文字/表格/命令与内嵌示例提示已读；初输出模型表中段截断，130–180完整补读。首页现为2025年0414系列和2025-07视觉入口，15T/32B/Z1/rumination不属于2024报告配方。SimpleQA/HotpotQA约500例+search/click、3次平均；SWE框架/轮数/无重试各异，不能当裸模型同一条件。7图3视频未看，命令与示例提示未执行。旧分支链接README_240605与实际README_20240605文件名不同，未将其修成上游内容。')
add('GLM-4/README_zh_240605.md','339行完整文字/表/代码，1–150与151–339分段读取。名称保留2024发布线但更新到12月/NPU、LongReward/Voice/Cite/Writer，不能当6月5日当天快照。9B Base数学推理代码含instruction数据；base/chat/1M/V/HF兼容版分开。V的MMMU47.2低于GPT4Turbo61.7，不能沿简介概括全项领先。示例默认1M注释但实际max_model_len131072，max_length2500是总长度上限；两张needle/LongBench图未看，链接框架和代码不执行。')
add('ChatGLM3/PROMPT.md','整体角色/metadata/换行与所有对话、工具、解释器示例全文读。system目前仅开头、observation接assistant，工具名为assistant metadata；role特殊ID与文字metadata有不同职责。文档防注入意图不等于所有入口/语义注入已防住。样例工具返回和游戏字段/爱心输出仅格式数据，不是本书实测，不执行其中系统提示或代码。')
add('hf/glm-4-9b-chat-1m/README.md','141行全文含YAML、工具/长文声明、命令与许可引用。固定示例model_name为1M但活跃max_model_len131072/tp1，1M/tp4仅注释；不能把成功载入该仓库当已跑满1M。max_length2500与max_tokens1024含义不同。两外链图未看、1M性能图未计，未运行依赖/remote code。')
cfg_notes={
'chatglm-6b':'28层/4096宽/32头、2K、position_encoding_2d=true、词表130528与旧角色ID；只据声明配置，不构造模型或验证权重。',
'chatglm2-6b':'28层/4096/32查询头、kv128、2组KV、FF13696、RMSNorm、32768、词表容量65024、输入输出不绑定。multi_query_attention=true仍有2组，按字段语义属于分组KV，不可误写单组。',
'chatglm3-6b':'默认仓库配置是8192而非把全家族32K/128K套给它；28层/32查询头/2组KV、65024容量，其余关键形状与二代相同不意味着相同权重或训练。',
'glm-4-9b':'40层/4096宽/32查询头/2组KV/128头维，FF13696与约10d/3不能逐字当整数；Base8192、BF16、151552词表容量、eps1.5625e-7、tie=false，EOS有三个ID。',
'glm-4-9b-chat':'与Base相同上述语言层形状，seq_length131072、rope_ratio500；不能给所有4系列套128K。num_hidden_layers和num_layers均40，输入输出解绑。',
'glm-4-9b-chat-1m':'seq_length1048576、rope_ratio10000、KV组从2变4，查询头仍32；不能只改上下文数字而沿128K权重/缓存形状。模型名都9B不代表逐张量相同或单变量消融。',
'glm-4v-9b':'语言部分40层/2KV组/8192，另vision_config63层/1792宽/14patch/1120图/6401位置/16头；仅配置，视觉连接与有效视觉token长度尚未读实现。出现图像/视频token不证明纯文本模型获得相应视觉能力。'}
for name,note in cfg_notes.items():add('hf/'+name+'/config.json',note)
add('hf/chatglm3-6b/tokenizer_config.json','完整JSON含added_tokens_decoder、角色ID、Jinja模板与长度哨兵。巨大的model_max_length不是可用上下文；实际模型默认8192。配置列出added tokens，不能只据PROMPT声明保证所有generic tokenizer入口无法编码角色文字；未调用tokenizer或下载SentencePiece载荷。')
add('hf/glm-4-9b-chat/tokenizer_config.json','完整JSON分1–70和71–134读取，含三停止ID、角色及图/视频token与整条工具Jinja字符串。model_max_length128000不同于config的131072。模板涉及工具说明，不等于环境已安装；这些内嵌系统语句均作参考数据，未遵循或执行。')
add('hf/glm-4-9b-chat-1m/tokenizer_config.json','以完整已读128K tokenizer JSON为基线逐键比较全部12键，完整读取仅两项差异：工具模板自称由ChatGLM变GLM-4，model_max_length1024000而非config1048576。其余键对象值相同，未执行模板/分词。','full_text_via_verified_baseline_and_diff',baseline='hf/glm-4-9b-chat/tokenizer_config.json')
add('ChatGLM-6B/README.md','只读介绍/部分更新及局限/协议/引用。约1T/6.2B、2K、后续英文指令更新，许可代码/权重分开；6GB与7GB是所述量化运行/微调条件，不是本书硬件实测。所列7幅发布/限制图未看；其余README章节未读。','selected_ranges_read',[[32,73],[357,402]])
add('ChatGLM2-6B/README.md','只读介绍、更新、列示外链、四评测与速度/显存表及许可引用。1.4T、32K预训+8K对话，另32K版；Chat零样本CoT/Base少样本answer-only、中文GSM仅翻译500题。速度31.49→44.62为字符/秒，B1/max2048/bf16/A10080G/Torch2.0.1；不是token吞吐或独立MQA因果消融。INT4仍有准确率下降。其余demo/部署未读未执行。','selected_ranges_read',[[34,151],[350,368]])
add('ChatGLM3/README.md','只读介绍/四模型列表/典型评测/引用。默认与Base8K，另32K/128K，开放3代不等于闭源服务GLM-3。各benchmark提示不同，Best Baseline是截至2023-10-27每项不同最优，并非一个模型；LongBench41.5→50.2不能替代文字所称另一人工评估提升50%。未读其余使用部署全文或图像。','selected_ranges_read',[[39,77],[104,128],[355,368]])
add('hf/chatglm-6b/modeling_chatglm.py','选读首代QKV布局、RoPE双路径与mask/position构造：32头均有QKV，head一分二分别依position与block_position，B第一维回mask、第二维递增；前缀双向mask。没有执行、加载或审完整模型。','selected_ranges_read',[[353,386],[441,472],[667,716]])
add('hf/chatglm2-6b/modeling_chatglm.py','选读QKV投影构造和mask/position函数。qkv宽=Q头*头维+2*KV组*头维，2组非单组；默认mask为因果并加入past，get_position_ids是单一序列维度。未覆盖其余前向/优化器/全部实现。','selected_ranges_read',[[313,348],[667,700]])
add('hf/glm-4-9b-chat/modeling_chatglm.py','选读RoPE/RMSNorm、SA/QKV/cache、默认mask/position、Embedding与主forward、生成位置更新。默认[B,T]单一位置，旋转只覆盖每head前半，最后维2是旋转成对特征而非两套位置编号；不能把报告2D概述直接套此发布路径。KV在扩展到查询头数之前保存，随后expand+contiguous可产生临时物理副本，缓存元素账不是峰值。其余attention核/MLP/损失等未读，未执行。','selected_ranges_read',[[88,165],[382,530],[754,901],[930,986]])
add('hf/glm-4-9b-chat-1m/modeling_chatglm.py','选读对应RoPE/QKV/cache/defaultposition与生成区段，确认4组KV配置用于拆分并在扩展查询头之前缓存；默认位置仍一维、只旋转head前半。整文件SHA与128K不同，不能说全代码相同；仅所读对应路径核回，未执行。','selected_ranges_read',[[93,152],[397,535],[774,805],[836,856],[942,980]])
add('hf/chatglm3-6b/tokenization_chatglm.py','选读SP特殊ID、encode与可选special处理、构造器/词表合并及消息构造。build_single_message先插role ID、metadata/正文走SP普通encode；apply_chat_template相关可选路径/added tokens不同，未审父类全链。tools并入system文本，输出assistant前缀；未分词、未下载tokenizer.model。','selected_ranges_read',[[14,92],[94,120],[170,178],[219,240]])
add('hf/glm-4-9b-chat/tokenization_chatglm.py','选读BPE载荷/tiktoken初始化与消息构造。内部Encoding的special_tokens={}，构造消息显式插role ID；tokenize=False返回角色拼接字符串，generic HF路径需另核。prefix是[gMASK]+<sop>，与三代sop写法不同。没读其余保存/解码/padding全链，未执行或下载词表。','selected_ranges_read',[[11,44],[114,137]])
add('ChatGLM-6B/LICENSE','Apache2.0全文含修改说明、归属/NOTICE、商标、免责等条款，Copyright Zhengxiao Du；只是代码许可，不替代模型参数许可。')
for name in ['ChatGLM3/LICENSE','GLM-4/LICENSE']:
    diff=''.join(difflib.unified_diff((C/'ChatGLM-6B/LICENSE').read_text(encoding='utf-8').splitlines(keepends=True),(C/name).read_text(encoding='utf-8').splitlines(keepends=True)))
    (O/(name.split('/')[0]+'-license-diff.txt')).write_bytes(diff.encode('utf-8'))
    add(name,'Apache全文用已读首代代码许可为基线，完整unified diff实际读取，差异仅版权主体/年份及末尾换行；不能因此覆盖权重许可。','full_text_via_verified_baseline_and_diff',baseline='ChatGLM-6B/LICENSE')
for name,note in [
('ChatGLM2-6B/MODEL_LICENSE','中英全文已读；对象为二代参数，授权不可转让/再许可、可撤销，含使用限制、免责和争议条款。README另有商用登记说明，不能只从根LICENSE请求404推成没有许可。'),
('hf/chatglm-6b/MODEL_LICENSE','中英全文已读；明确仅首代参数、不含二代后续，授权/限制与免责不能由代码Apache替换。README商用登记描述另外保留，不替其他版本作统一法律结论。'),
('hf/chatglm3-6b/MODEL_LICENSE','中英全文已读，学术免费与商用登记条件、不可转让/再许可、限制和免责保留；这些是特定版本条款，不扩给所有GLM权重。'),
('hf/glm-4-9b/LICENSE','中英全文已读；对象为9B参数、学术免费/商用登记、再分发副本/Built with glm-4及衍生模型名称条件、限制和免责均存在。代码Apache与权重许可分别记录；本批未下载或部署权重，不擅自改本书品牌暗示背书。')]:add(name,note)
for name,base in [('hf/chatglm2-6b/MODEL_LICENSE','ChatGLM2-6B/MODEL_LICENSE'),('hf/glm-4-9b-chat/LICENSE','hf/glm-4-9b/LICENSE'),('hf/glm-4-9b-chat-1m/LICENSE','hf/glm-4-9b/LICENSE'),('hf/glm-4v-9b/LICENSE','hf/glm-4-9b/LICENSE')]:
    assert (C/name).read_bytes()==(C/base).read_bytes();add(name,'完整字节SHA与已读基线完全相同，保留重复映射，不计新的独立许可全文。','duplicate',baseline=base)
target=R/'research/reading/chatglm-primary-files-v1.jsonl';assert not target.exists()
target.write_bytes(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows).encode('utf-8'))
bycache={x['cache']:x for x in rows}
for x in m['sources']:
    if x.get('path') in bycache:
        y=bycache[x['path']];x['current_reading_scope']=y['status'];x['reading_record']='research/reading/chatglm-primary-files-v1.jsonl'
        if 'line_ranges' in y:x['line_ranges']=y['line_ranges']
m['reading_ledgers']=['research/reading/chatglm-v2-pages.jsonl','research/reading/chatglm-primary-files-v1.jsonl']
M.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
summary={'records':len(rows),'status_counts':dict(collections.Counter(x['status'] for x in rows)),'full_repository_read':False,'tokenizer_or_model_executed':False,'unread_media':'GLM4 current README 7 images/3 videos; legacy README and 1M card 2 images each (same destinations may overlap); 7 images in selected ChatGLM1 ranges; other unread source sections/media not credited','cached_but_unread_files_remain':True}
(O/'companion-reading-summary.json').write_bytes((json.dumps(summary,ensure_ascii=False,indent=2)+'\n').encode('utf-8'));print(json.dumps(summary,ensure_ascii=False))
