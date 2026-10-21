"""Record actual page-by-page text and figure/table reading, not inferred from acquisition."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];C=R/'.references/chatglm-primary-v1/paper-v2';O=R/'research/chatglm-primary-v1'
sha=lambda b:hashlib.sha256(b).hexdigest()
notes={
1:'完整标题、摘要、团队作者与字母排序脚注。报告对象主要是2024 GLM-4/GLM-4-Air/9B；约10T训练token、24种额外语言、多阶段SFT/RLHF与All Tools均是作者声明，不是本书模型结果。年份/版本不能随当前仓库首页更新。',
2:'图1时间线原图完整查看，区分API、开放LLM、VLM与agent四列；文本提取将日期和模型排错，按原图理解。正文记录130B于2022年7月完成400B、8月公开，2023-03-14上线对齐ChatGLM-130B。图中130B标[54]而参考[54]实际OPT，不能沿错号误读；GLM-130B报告为[53]。',
3:'图2是浏览器找人口再用Python算CAGR的示意，不是本书检索事实或实际运行。首代6.2B约1T中英、2K上下文、主要SFT；第二/三代从头预训练。所称MMLU23%/GSM571%等改善需保留原比较条件，不与表1后来各列直接套同一分母。GLM-4服务0116/0520/Air0605和All Tools分开。',
4:'表1全部15任务与四版本原图已读，ChatGLM3列明确Base；GLM-4-9B MMLU74.7、PIQA79.1低于前代80.1，不能每项均改善。正文GLM-4服务83.3不能移给9B。9B约10T、8K预训练，128K/1M是聊天扩展；1M称experimental，约200万中文字不是普适token换算。',
5:'图3原图已读，大系列GLM-2/3 MMLU66.6/71.0不是表1公开6B45.2/61.4。数据含精确/模糊去重、网页过滤、中文与多语BPE合cl100k_base到约150k、源重加权；网页去source code不等于全部语料排除代码。架构声明QKV以外无bias、RMSNorm/SwiGLU、二维RoPE、GQA及FFN10d/3；具体发布配置/代码还须核对，不能用报告自动替代每个变体。',
6:'上下文扩展同时包含位置外推、长文续训及长文对齐，FlashAttention效率本身不证明理解长文。SFT真实人类交互与第三方私有标注、偏好多维评分只有概述，未公开可重建的全训练配方。LongAlign、Math、RLHF/PPO/DPO、Self-Contrast、AgentTuning、APAR及多个benchmark是后续原文入口，未因被引用获得全文信用。',
7:'图4原图的计划/工具执行/反馈/记忆是系统流程，工具能力不自动把执行环境装进权重。评测主要GLM-4 0520与Air0605、BF16；基线混合原报告与API，正文GPT-4(0603)与其他页版本写法不同。MMLU字母选择，GSM8K/MATH使用CoT；文中GSM8K测试数1000但未给逐题清单，不能由概述恢复精确评测集合。',
8:'表2/3原图完整核行，防止提取错位。83.3/86.4约96.4%不是GLM自身正确率96.3%；9B-Chat MMLU72.4、MATH50.6与表1Base74.7/30.4不同。IFEval541提示25类规则，Prompt/Instruction与Strict/Loose四口径；中文翻译并删不适用大小写规则。9B一行中英四列原样完全相同，未有逐题账支持跨语言等价推断。',
9:'表4原图核到GLM-4 0520总体8.00与GPT-4 Turbo同为8.00，数学7.89低于8.32；不能把作者outperforms写成每列独胜。AlignBench-v1.1的683问/8类、GPT-4裁判、66.5%知识题补人工网页证据，版本改变导致多数旧分降低。LongBench-Chat10–100k分中英、多次裁判平均但未列次数/方差，不等于128K所有位置或1M通用能力证明。',
10:'表5/6原图已读。LongBench-Chat服务0520英87.3/中84.0，9B76.8/79.0；不同语言/模型不能互换。NCB包含Python/Java×中英，GLM服务整体47.1低于Claude3Opus48.3及GPT4各版，不能由HumanEval高分外推真实提示编码领先。BFCL约2k任务，AST、API执行、相关性检测三列衡量不同环节。',
11:'表7/8原图完整查看。BFCL ChatGLM3相关性5.42并非总能力5.42；9B总81.00略高Air80.94，执行84.40却低85.93，列与overall权重不可简单平均。服务总81.76与GPT4Turbo81.24、GPT4o82.94保留版本。AgentBench只跑7/8环境，排除Digital Card Game，采用原按环境权重；总3.79不是成功率3.79%，OS/知识图/推理仍有落后列。',
12:'表9/10原图核读。All Tools比较Web0116与GPT4Web0110，Python GSM8K91.59/92.72、MATH63.60/65.00、Math23K88.50/88.40、浏览信息78.08/67.12；不是0520纯文本基座的同条件消融。SafetyBench中文子集移除易触发屏蔽的敏感问题，七维选择题得分不能推出部署风险全覆盖；GLM总体87.2、偏差66.0，作者风险缓解流程不等于独立安全证明。',
13:'结论与致谢完整读取，开放发布和下一步愿景不是精确性能证据。参考1–7定位LongAlign与LongBench两个不同来源，不能把Chat评测和普通LongBench当同一集合；GPT3/HumanEval/位置插值/PaLM/GSM论文仅书目范围。',
14:'参考8–24全文读取：FlashAttention为IO精确注意力，原GLM/GLM-130B与ChatGLM-6B发布入口区分；LongAlign/RLHF/AutoWebGLM/APAR/WebGLM/AlignBench/Self-Contrast可作后续线索。正文AlignBench偶写[1]而本表对应[23]，沿题名核源；未计这些论文已读。',
15:'参考25–40前段全文读取。BFCL之外还列AgentBench、Llama3发布博客、tiktoken代码、GPT4报告、RLHF、ALiBi、GPQA、BLOOM、BPE、MQA、GLU、BIGbench、RoFormer与CoT；类型各异，书目存在不证明正文训练使用细节。Gemini第40条开始长作者列表。',
16:'第40条Gemini书目作者列表续页全部文本读取；仅扩展参考条目的作者范围，本页没有新增GLM训练设置、参数或评测。不能因为这一长页已读而把Gemini报告标为全文已读。',
17:'第40条作者列表继续并以Gemini题名结束，随后第41条Llama与第42条Llama2作者开头；这些仍为本报告参考书目，不增加另外三份报告通读信用。没有从作者名单推断训练贡献或比较方法。',
18:'第42条Llama2续项及43–57全文读取；GLM-130B为[53]、OPT为[54]，核回图1错号；SafetyBench题名明确multiple choice，支持限制安全分解释。BFCL、NCB、长上下文、ChatGLM-Math、ReAct/AgentTuning仅作后续入口。Attention文献年份写2023不可据此重写历史。',
19:'末尾58–62书目全文读取，CodeGeeX/HumanEval-X、CogView3、LIMA、CharacterGLM和IFEval分别为编码、多模态、对齐、角色与可核指令入口。本PDF止于参考文献，没有另藏训练超参附录；不能把缺失数据配方补猜为已披露。'
}
visual={2,3,4,5,7,8,9,10,11,12};rows=[];images=[]
for page,note in notes.items():
    p=C/f'page-{page:02}.txt';r={'source':'ChatGLM family report','version':'2406.12793v2','url':'https://arxiv.org/abs/2406.12793v2','page':page,'status':'full_text_read','read_scope':'complete extracted page text including references; numbered figures/tables visually inspected on the listed pages','extracted_text_sha256':sha(p.read_bytes()),'png_actually_viewed':page in visual,'note':note}
    if page in visual:
        image=C/f'view-{page:02}.png';r['viewed_images']=[image.relative_to(R).as_posix()];images.append({'page':page,'path':r['viewed_images'][0],'bytes':image.stat().st_size,'sha256':sha(image.read_bytes()),'actually_viewed':True})
    rows.append(r)
assert len(rows)==19 and len(images)==10
(R/'research/reading/chatglm-v2-pages.jsonl').write_bytes(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows).encode('utf-8'))
(O/'visual-reading.json').write_bytes((json.dumps(images,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
M=R/'research/manifests/chatglm-primary-v1.json';m=json.loads(M.read_bytes());(O/'manifest-before-paper-reading.json').write_bytes(M.read_bytes())
for r in m['pages']:r['state_when_acquired']=r.pop('reading_status');r['current_reading_status']='full_text_read';r['png_actually_viewed']=r['page'] in visual
for r in m['sources']:
    if r['path'].endswith('paper-v2/paper.pdf'):r['current_reading_scope']='full_19_pages_and_all_4_numbered_figures_10_tables'
    if r['path'].endswith('paper-v2/abstract.html'):r['current_reading_scope']='title_author_version_abstract_license_fields'
m['paper_license_url']='http://creativecommons.org/licenses/by/4.0/'
M.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
old=json.loads((R/'research/glm-primary-intake-v1/historical-reading-reconciliation.json').read_bytes())
selected=[x for x in old['records'] if any(k in x['path'].lower() for k in ['chatglm','glm4','glm-4'])]
(O/'prior-reading-reconciliation.json').write_bytes((json.dumps({'scope':'prior metadata only, not a new read of those source files','source':'research/glm-primary-intake-v1/historical-reading-reconciliation.json','source_sha256':sha((R/'research/glm-primary-intake-v1/historical-reading-reconciliation.json').read_bytes()),'records':selected,'record_count':len(selected),'new_full_reading_credit':0},ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps({'paper_pages':19,'figures':4,'tables':10,'visual_pages':10,'prior_records':len(selected)}))
