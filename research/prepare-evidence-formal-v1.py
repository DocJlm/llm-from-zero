"""Promote the audited chapter and map actual bytes to local site downloads."""
from pathlib import Path
import hashlib,json,re,zipfile
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/114-multimodal-evidence'
sha=lambda b:hashlib.sha256(b).hexdigest()
def new(path,body):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(body.encode('utf-8') if isinstance(body,str) else body)
def replace(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)
candidate=ROOT/'research/reading/multimodal-evidence-assistant-course-candidate.md'
original=candidate.read_bytes()
assert sha(original)=='fffb0aed825ceb1dce33413335b29813fa3b1e3899ab4348dd38fcf5dc591ce3'
out=ROOT/'research/evidence-formal-audit-v1';out.mkdir(exist_ok=False)
new(out/'candidate-before.md',original)
text=original.decode('utf-8');changes=[]
def edit(old,new,reason):
    global text
    text=replace(text,old,new);changes.append({'before':old,'after':new,'reason':reason})
edit('Lab114这一层已经构造并核对真实PNG载荷；它使用内部model-input合同，还没有把该对象直接交给某个厂商模型。记录中的model_execution=not_started和token_count=null保留这个边界。后续适配器要把内部对象转换为具体处理器/消息格式，并保留转换后的身份。','Lab114的材料准备层构造并核对真实PNG载荷，使用内部model-input合同；准备材料本身不执行模型。这个阶段记录的model_execution=not_started和token_count=null保留这一边界。第7节的Qwen适配器再把内部对象转换为实际处理器输入，并保留转换后的身份。','区分准备层与已实现的处理器适配')
edit('当前材料包入口接受operator_note和authored_control，其他生产者先拒绝。将origin随手写成asr，不会变成一次ASR运行；接入真实转写时，需要由实际适配器保存相应原始产物，而不是借改字段跳过这一工作。','普通文字可登记为operator_note或authored_control。持久工作库还接受asr_model和明确模拟的asr_control，但必须通过同库的转写来源核查：运行已经产生可用转写，派生记录与已保存记录一致，文字与原始响应一致，响应摘要和当前声音窗口也相符。只改origin字段不能通过这一检查。asr_model说明文字来自已记录的实际转写路径，不保证转写正确；asr_control仍然只是作者控制。','packet_v4与workspace_asr_v1实际派生合同')
edit('这不是要求模型计算文件摘要。当前CLI接收的是操作者提交的候选信封，里面带实际packet_sha256；后端接入时，可信运行层应把已发请求的包身份与实际响应关联，并保留模型原始响应字节。','这不是要求模型计算文件摘要。工作库CLI接收操作者提交的候选信封，里面带实际packet_sha256；已实现的模型运行层则在程序侧关联已准备材料与本次响应，并保留模型原始响应字节。两条入口都不能让候选任意声称自己看过另一份材料。','区分操作者信封与已有模型运行层')
edit('这条路径可以用作者给定候选实际走通，且明确标operator_supplied。以后接模型时，再由真实后端提供原始响应，不用把目前的作者文字改名成“模型实测”。','这条路径可以用作者给定候选实际走通，且明确标operator_supplied。模型入口由后端提供原始响应并记录运行身份；检查时使用的模拟响应仍标为作者控制。已有作者文字不会因接入模型入口就改名成“模型实测”。','已有后端实现不等于真实生成成绩')
edit('创建尝试时，原件记录state=prepared。','创建尝试时，尝试记录state=prepared。','修正记录对象')
edit('直接换一个operation_id再次提交，可能制造重复笔记或多一次修订。','若连笔记ID也换掉后重新提交，可能制造重复笔记；若读取了新的修订号后再作为新操作保存，可能多出一次修订。仅换operation_id、仍用同一笔记和旧预期修订号，会遇到版本冲突。','与实际CAS及8.19四种重试情况一致')
edit('完整比较计划另设控制器300秒上限与最多两次尝试；控制器尚未接入的入口不能声称自己已经提供这个保障。','完整比较计划另设每题300秒上限与最多两次尝试。现有Web后台对自己启动的单个模型子进程设置300秒等待上限，超时或关闭时尝试停止该进程树；直接运行模型或ASR的CLI不因此获得这个控制器。多副本、双卡切分的调度和两次尝试策略仍属于比较设计，需要相应实现与终止行为验证。','单Web子进程与多卡控制器范围分开')
edit('  - course-delivering-a-debuggable-assistant','  - lab-multimodal-evidence-assistant\r\n  - course-delivering-a-debuggable-assistant','课程与实验互链')
edit('  - title: Accelerate big model inference','  - title: 原生Whisper转写源码\r\n    url: https://github.com/openai/whisper/blob/31243bad24cc746f07d4c8bfdd2d974872cb1803/whisper/transcribe.py\r\n    version: 固定提交，采用转写参数与返回字段段落；入口关闭词时间，非全文件阅读\r\n  - title: Accelerate big model inference','补充ASR来源且不扩张阅读信用')
edit('MODEL_EXPERIMENT_DESIGN_V1.md','MODEL_EXPERIMENT_DESIGN_V2.md','链接修订设计，保留v1')
text=re.sub(r'^> 制作状态：[^\r\n]*', '> 制作状态：第1—8节已逐段审校，修正来源状态、记录对象和重试边界；正式1618、Lab114和下载入口在本批接入。构建与浏览器验收以独立记录为准。完整权重推理未执行，B音频听核与再分发审计仍待；不是整书验收。',text,flags=re.M)
candidate.write_bytes(text.encode('utf-8'))
new(out/'changes.json',json.dumps(changes,ensure_ascii=False,indent=2)+'\n')

# Preserve the old design and explicitly update the implemented scope.
design=(LAB/'MODEL_EXPERIMENT_DESIGN_V1.md').read_text(encoding='utf-8')
design=replace(design,'# Lab114 D：把回答、证据和保存一起比较','# Lab114 D：把回答、证据和保存一起比较（修订2）')
design=replace(design,'Whisper派生记录、多副本调度、模型切分、原创语音素材和完整新版应用仍按下列协议接续实现。','Whisper派生记录、原创四张讲义与两段本地TTS、新版Vue界面及独立安装基础流程已有实现和有限检查。B音频仍待听核与公开再分发审计；多副本调度和模型切分仍是可选执行设计。v1保留，本修订更新状态和A01的单位判断，不改旧运行结果。')
design=replace(design,'按全页表头、行号及单位逐项核；不能把DETAIL列当VALUE','VALUE为18；原页没有标单位，应明确未知，不能补造。不能把DETAIL的81当VALUE')
design=replace(design,'B新增原创小课“学习记录中的分母”，计划三张讲义页和一段真实可听语音。','B原创小课“学习记录中的分母”已有四张讲义页与两段本地Microsoft Huihui Desktop TTS。以下保留内容设计：')
design=replace(design,'当前B素材没有已冻结文件身份，不能称其可运行数据集。','当前图页身份已列在material-b-v1/images-manifest.json，图文参考已核。两段WAV也有身份和格式记录，但听核尚未完成；B05/B06不能据预定脚本填入听觉参考答案。B包不能称为全部审定的测评数据集。')
design=replace(design,'真正音频适配和派生schema扩展在后续实现；当前Qwen视觉入口不能直接听WAV。','whisper_adapter_v1、workspace_asr_v1与packet_v4已实现这条派生路径及来源核查；现有检查含作者控制和真实缺依赖失败，没有完整ASR转写成功结果。当前Qwen视觉入口不能直接听WAV。')
design=replace(design,'第一次失败的时长仍计入端到端成本；','现有Web单子进程已有300秒等待与终止请求，已检查受控睡眠父子进程关闭；直接CLI与多副本/切分条件不继承此保障，也没有真实模型跑满300秒的证据。第一次失败的时长仍计入端到端成本；')
new(LAB/'MODEL_EXPERIMENT_DESIGN_V2.md',design)

public=ROOT/'docs/public/labs/114-evidence';public.mkdir(parents=True,exist_ok=False)
mapping=[]
def copy(src,name):
    src=ROOT/src;data=src.read_bytes();new(public/name,data)
    mapping.append({'source':src.relative_to(ROOT).as_posix(),'site':'/labs/114-evidence/'+name,'bytes':len(data),'sha256':sha(data)})
for src,name in [
('results/bundle-v1/assets/page-01.png','page-01.png'),('results/bundle-v1/assets/page-02.png','page-02.png'),
('results/bundle-v1/views/page-01-context.png','page-01-context.png'),('results/bundle-v1/views/page-01-number.png','page-01-number.png'),
('material-b-v1/page-summary.png','page-summary.png'),('material-b-v1/page-correction.png','page-correction.png'),
('results/llm-evidence-assistant-0.1.0.dev1-local.zip','llm-evidence-assistant-0.1.0.dev1-local.zip'),
('results/standalone-release-v1/INSTALL.md','INSTALL.txt'),('MODEL_EXPERIMENT_DESIGN_V2.md','MODEL_EXPERIMENT_DESIGN_V2.txt')]:copy('labs/114-multimodal-evidence/'+src,name)
new(public/'ORIGIN.txt','本目录为《零基础入门大模型》Lab114的本地预览资源。原创练习图与脚本沿用CC BY-NC-SA 4.0，完整许可与来源见练习包LICENSE.md和THIRD_PARTY_NOTICES.md。图页是作者设定，不是模型成绩。安装ZIP保留原包与许可。没有分发TTS声音、引擎、字体或模型权重。\n')
example=public/'version-walkthrough-v2.zip'
members=['labs/114-multimodal-evidence/version_walkthrough_v2.py','labs/114-multimodal-evidence/material-b-v1/page-summary.png','labs/114-multimodal-evidence/material-b-v1/page-correction.png','LICENSE.md','THIRD_PARTY_NOTICES.md']
with zipfile.ZipFile(example,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for name in members:z.writestr(name,(ROOT/name).read_bytes())
    z.writestr('README.txt','先安装Lab114应用，再在本包解压根目录按课程8.12运行。保持labs目录结构，使用已安装应用的Python绝对路径。全部候选为作者控制；不运行模型。输入图片来自原创分母练习，没有音频或字体文件。\n')
with zipfile.ZipFile(example) as z:
    for name in members:assert z.read(name)==(ROOT/name).read_bytes()
mapping.append({'source_members':members,'site':'/labs/114-evidence/version-walkthrough-v2.zip','bytes':example.stat().st_size,'sha256':sha(example.read_bytes())})
new(public/'SHA256SUMS.txt',''.join(x['sha256']+'  '+x['site'].split('/')[-1]+'\n' for x in mapping))
new(out/'site-assets.json',json.dumps(mapping,ensure_ascii=False,indent=2)+'\n')

formal=re.sub(r'^> 制作状态：[^\r\n]*\r?\n\r?\n','',text,flags=re.M)
transforms=[]
def convert(old,new):
    global formal
    formal=replace(formal,old,new);transforms.append([old,new])
for item in mapping:
    if 'source' in item:convert('../../'+item['source'],item['site']) if '../../'+item['source'] in formal else None
convert('[版本带做脚本](../../labs/114-multimodal-evidence/version_walkthrough_v2.py)','[版本带做练习包](/labs/114-evidence/version-walkthrough-v2.zip)')
convert('在仓库根目录运行时，将','解压练习包并保持labs目录结构，在解压根目录运行时，将')
convert('先用分母小课的`page-summary.png`练习','先下载分母小课的[page-summary.png](/labs/114-evidence/page-summary.png)练习')
new(ROOT/'docs/zh-cn/course/16-multimodal/multimodal-evidence-assistant.md',formal)
new(out/'formal-transform.json',json.dumps(transforms,ensure_ascii=False,indent=2)+'\n')

previous=ROOT/'docs/zh-cn/course/16-multimodal/unified-multimodal.md'
raw=previous.read_bytes();s=raw.decode('utf-8');s=replace(s,'related:\r\n','related:\r\n  - course-multimodal-evidence-assistant\r\n') if '\r\n' in s else replace(s,'related:\n','related:\n  - course-multimodal-evidence-assistant\n');previous.write_bytes(s.encode('utf-8'))
idx=ROOT/'docs/zh-cn/labs/index.md';raw=idx.read_bytes();s=raw.decode('utf-8');s=replace(s,'<ContentDirectory kind="lab" />','把图像与声音接回学习任务时，继续做[可以回看原件的证据笔记](./multimodal-evidence-assistant)，从安装和逐句审核走到换版、撤权与原保存回执。\r\n\r\n<ContentDirectory kind="lab" />');idx.write_bytes(s.encode('utf-8'))
print(json.dumps({'candidate_bytes':len(text.encode('utf-8')),'changes':len(changes),'assets':len(mapping),'formal_bytes':len(formal.encode('utf-8'))}))
