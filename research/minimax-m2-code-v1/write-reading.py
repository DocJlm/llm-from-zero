"""Persist actual bounded reading observations; acquisition records remain historical."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-primary-v1'
def read(p):return json.loads(p.read_bytes())
def put(p,x):
 assert not p.exists()
 p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
runtime=read(D/'runtime.json')
observations={
'hf/modeling_minimax_m2.py':[
'完整707行（原697是最后类的结束行，漏计文件尾__all__）；本批分1–236/237–500/501–707实际读，不倒改旧批次阅读记录。',
'MLP为SiLU(w1*x)*(w3*x)后w2，无偏置；路由先FP32 sigmoid，加e_score_correction_bias只用于top-k选择，混合权重仍用未加bias的sigmoid并在入选项归一化。',
'e_score_correction_bias是无梯度buffer，不是Parameter；仅说明此公开推理路径的保存方式，不否定论文训练中另有更新规则。训练更新规则未在此文件给出。',
'辅助负载函数对logits用softmax且不加correction bias，与实际路由分布不同；可作为另一正则目标，不能把它的top-k图当实际专家流量，也不能只凭不同公式断言作者bug。',
'Q/K RMSNorm作用于拆头前整个投影；完整配置Q6144/K1024，rotary64/每头128；不画成每个头单独norm。每层构造普通attention；sliding_window决定full/SWA，不使用attn_type_list。',
'完整构造/forward没有MTP模块或支路。微型实例开关use_mtp/num_mtp_modules不改变参数schema。结论只限这份HF远程文件，未审vLLM/SGLang后端，不能推广成全平台无MTP。',
'原@check_model_inputs在当前4.57.3前向入口失败；指南指定4.57.1同名函数接口不同。只在新副本加括号适配后8前向/1反向检查通过，原文件未改。',
'logits_to_keep切末端；loss含shift后CE，只有请求router_logits时才加辅助项。微型grad有限不证明真实训练稳定或完整FP8权重可运行。'],
'hf/configuration_minimax_m2.py':[
'200行全文含docstring与构造。默认规格/示例含MiniMax7B、Mistral遗留字样；发布模型应取固定config.json，不能引用类默认值充当发布规格。',
'MTP字段由kwargs保留不代表模块已构造；头数与head_dim独立，use_qk_norm、rotary_dim、sliding_window需沿实际模型路径核对。'],
'hf/chat_template.jinja':[
'165行全文。只处理首system；后续system/developer被忽略。visible_text只拼text项，忽略image项；token表有vision标记不证明本模型视觉通路。',
'用last_user_index界定历史：最新user之后assistant思考保留，同一工具循环仍可用；更早user轮次思考删去。不能笼统说所有历史思考都保留。',
'reasoning_content为字符串时优先走显式分支，空字符串也会绕过嵌入think拆分；多个think块仅保留首reasoning和末content，非无损通用解析器。',
'工具定义需要tool.function包裹，tool_calls.arguments需dict.items；API JSON字符串须先正规化。字符串值不做XML转义。',
'拒绝孤立tool仅基于前面出现call名字，不关联tool_call_id；交换两个结果ID渲染完全相同，插入新user也未重置调用记录。渲染层不能当schema/授权/顺序校验器。'],
'hf/tokenizer_config.json':[
'完整结构化JSON读取，54个added记录与全部顶层字段；495行文件按结构阅读，不另称BPE词表通读。',
'模板bos_token为]~!b[即200034；generation_config bos为角色标记]~b]即200019；EOS[e~[均200020。模板入口和裸生成入口不能重复加错标记。',
'200000–200049 special=true，200050–200053的think/tool标记special=false。tokenizer model_max_length40960000不等config196608的能力声明；未取tokenizer.json、未做BPE编码/解码。'],
'github/docs/tool_calling_guide.md':[
'485行全文含9代码块、手动解析器与示例。7份Python块全局AST审查中的工具指南第2块缺逗号（块从71行开始，报错78行附近）；保留失败，未执行完整示例。',
'示例flat工具schema与模板wrapped schema不一致；必须说明客户端规范化层。天气函数是固定演示回复，不是天气实查。',
'仅提取并执行已读的3个纯解析函数与stdlib imports；14合成输入显示未知函数/参数、缺required、错误类型、重复参数、think内工具标记等仍可能接受。Infinity转int异常会清空整批结果。未执行任何解析出的工具。'],
'hf/docs/transformers_deploy_guide.md':[
'90行全文；指定transformers4.57.1、Linux/Python3.9–3.12、约220GB权重空间。当前检查Python3.13.7/4.57.3是不同环境，不能以当前失败判定原指南指定组合失败，也不能用适配微型结果宣布原部署通过。',
'指南版本的check_model_inputs(func)与安装版工厂接口不同；核官方固定函数，不安装旧版、不装载真实权重。'],
'github/docs/sglang_deploy_guide.md':[
'118行全文；安装v0.5.4.post1而故障段建议>=post3，记录内部版本差异；400K/3M容量示例不能当config192Ki以上单序列质量验证。',
'未执行安装、服务、FP8、GPU、多卡或后端代码；这些是历史部署资料，不作为当前直接安装建议。'],
'github/docs/vllm_deploy_guide.md':[
'116行全文；nightly、triton_kernels3.5.0、推理parser/append_think与PIECEWISE workaround属于此历史版本组合。',
'工具/思考分离与实际请求模板必须配套核验；未运行此后端，不把声明吞吐/长上下文容量当本书实测。'],
'github/docs/mlx_deploy_guide.md':[
'70行全文；社区4bit权重、256GB/M3 Ultra例子是指南环境，不代表本次运行或通用最低规格。',
'只读指南文本和命令，未取得/审阅MLX后端或量化权重，没有Apple设备性能结果。']}
sources=[]
for rel,notes in observations.items():
 p=C/rel;hf=rel.startswith('hf/');base='https://huggingface.co/MiniMaxAI/MiniMax-M2/blob/757303d492a50514c312788b5247a4f696a4c6a3/' if hf else 'https://github.com/MiniMax-AI/MiniMax-M2/blob/2e575efec12773cdc5d811341089512452bfb468/'
 sources.append({'path':p.relative_to(R).as_posix(),'url':base+rel.split('/',1)[1],'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'lines':runtime['source_line_counts'][rel],'read_scope':'entire structured JSON,all top fields and54added records;not BPE tokenizer' if rel.endswith('tokenizer_config.json') else 'complete file including prose/code','observations':notes})
put(D/'source-reading.json',{'sources':sources,'translation_mapping':read(D/'guide-check.json')['translation_mapping'],'CN_prose_credit':0,'new_Datawhale_credit':0,'new_paper_full_read_credit':0,'compatibility_source_scope':{'4.57.1':'Official commit8cb5963cc22174954e7dca2c0a3320b7dc2f4edc generic.py947–1106 check_model_inputs fullfunction actuallyread;rest file notcredited;not installed or executed.','4.57.3':'Installed check_model_inputs fullfunction actuallyread;bounded snapshot local-compat-source.json;whole generic.py notcredited.','template_compiler':'Installed _compile_jinja_template completefunction actuallyread;ImmutableSandboxedEnvironment,tojson override,raise_exception,AssistantTracker andloopcontrols;not entire dependency source.'}})
notes=[
'M2首图为品牌/发布宣传，无定量证据。',
'8面板Bench图与已读GitHub Bench.png字节相同，SHA一致；本批复看，不新增独立实验来源。',
'Artificial Analysis Intelligence Index v3.0、10项任务，M2分61；保留图的历史版本，不作当前排行榜。',
'智能指数对输出价格，横轴16到0为反向；不拿输出价格代表总API账单/输入价格，历史截图非当前报价。',
'输出速度对输出价格，横轴15到0反向，M2约100tok/s；来源标OpenRouter/AA，未给本书独立测量或当前服务保证。',
'Agent对Sonnet4.5胜/平/负27.9/34.9/37.2，图中成本0.55/4.41美元；任务分母/置信区间不足，不自造显著性。',
'Full-stack对Sonnet4.5胜/平/负8/66/26，成本0.93/20.94美元；平局不能计成胜率。',
'Terminal对Sonnet4.5胜/平/负17.1/60/22.9，成本0.13/3.58美元；历史任务/计价口径不能推广。',
'结束品牌图，无技术图表或运行证据。',
'SWE数据流水线：PR过滤、环境、标签、测试、执行一致性、任务变体、多scaffold的RS/RL。不能只下载PR就声称可运行训练数据。',
'图写10,000+repositories及140,000+PRs/commits，与正文10k+runnable PRs/140k+变体任务统计单位不一致；保留差异，未自行消歧。',
'同SWE在ClaudeCode/Droid/mini-swe为M2.1的74.0/71.3/67.0，M2为69.4/68.1/61.0；Multi49.4/36.2，multilingual72.5/56.5。不同scaffold数不能只归因权重；叉号非0。',
'AppDev专家meta-query、rubrics和system prompt接多scaffold、AaaV流水线；生成与验收两个角色不能混为一个模型分数。',
'WebDev CodeArena截图2025-12-30，M2.1preview整体6/open1，1445±10、排名区间5–7；GLM1441±13有重叠，不宣称确定优于或当前第一。',
'WebExplorer从seed经搜索再删改替换线索增加难度；图中DavidSouter传记例句未核、不纳入课程事实。阅读范围不扩成无关人物全面核查。',
'初始QA平均7.9轮/86.6%对演化9.9轮/67.1%，显示题目更难；BrowseComp47.4与有context management的62.0有流程变化，非同条件权重提升。',
'Forge图gateway逐调用记录prompt_ids/response_ids/logprobs，rewardserver接trajectoryconstruction；图agent_preprocess与正文agent_reprocess拼写差异，不冒作可调用SDK。黑盒指代理流程。',
'CISPO图复用M1公式和概率散点0.987319/0.997135，额外TIS/MIS/repeatness/ppl过滤未给阈值；不是本批或新的M2训练日志。',
'CISPO/GSPO/DAPO稳定性曲线注明改编自Meta Art of Scaling RL Compute图5；含FP32 lmhead与GPUhours×10^3/log尺度。不是MiniMax自主新实验；未因此通读被引全文。',
'VIBE五域与AaaV运行/功能/视觉。M2.1均值88.6对M267.5；后端86.7低于Sonnet90.8、simulation87.1低于Gemini89.2，不能说各域全胜。',
'VIBE分三层：编译/构建/启动门槛，交互需求/逻辑/响应，再视觉与布局；示意构建日志与界面不是本书运行记录。启动成功不足以说明需求满足。',
'SWE-Review同时看缺陷召回与幻觉，正确需目标缺陷命中且额外发现有效；OctoBench输入含配置/skills/memory/工具schema，经执行日志与轨迹按checklist评估。CSR按检查项汇总、ISR按每条指令全部项成立，分母不同。图内CLAUDE.md只是被评输入示意，不是本项目指令。',
'SWE-Review M2.1/M2=8.9/3.4，Sonnet10.5、Opus16.2更高；OctoBench ISR18.2/9.8，CSR83.9/80.3。同模型CSR高不表示大多数完整指令成功，x缺测不算0。未取得基准代码/原始输出/复跑。']
acq=read(D/'media-acquisition.json');assert len(acq)==len(notes)==23
rows=[]
for a,n in zip(acq,notes):
 assert hashlib.sha256((R/a['path']).read_bytes()).hexdigest()==a['sha256']
 rows.append({**a,'state':'actually_visually_viewed','observation':n,'new_independent_evidence':a['index'] not in [1,2,9] or a['source']!='m2-launch.html'})
put(D/'media-reading.json',{'count':23,'launch':9,'posttraining':14,'promotional_media':2,'already_read_byte_duplicate':1,'truncation_handling':'Final three images from an entirely truncated response were reopened and actually inspected;no download-only reading credit.','rows':rows})
print('recorded9 complete fixed source files,4 translation-code mappings,23 media observations')
