from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/148-rule-drafts'
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
p=D/'model-candidate.md';s=p.read_text(encoding='utf8');s=s.replace('原生服务全链路和原创Lab148实现待续','原创Lab148核心已实现，训练与完整推测恢复/评分待续')
s=s.replace('## 8. 六个自查问题','原创[Lab148核心](../../labs/148-rule-drafts/README.md)已经把这些约定落成可检查的小模型：四个主层、一个共享嵌入/输出的MTP，总395632参数。512个规则世界的3072题经独立解释器重算，三模式共9216目标。模型的数值、梯度和缓存检查通过，仍没有训练质量或加速结论；完整训练与推测恢复另行接续。\n\n## 8. 六个自查问题');p.write_text(s,encoding='utf8')
p=D/'paper-candidate.md';s=p.read_text(encoding='utf8');s=s.replace('先证明计算和恢复，再研究学习效果；不会复制这张作者曲线当自己的运行结果。','先证明计算和恢复，再研究学习效果；不会复制这张作者曲线当自己的运行结果。当前[Lab148核心](../../labs/148-rule-drafts/README.md)已完成原创数据、模型和数值检查；MTP中间padding位置缺口的实际失败与修复也保留，训练与完整恢复仍未完成。');p.write_text(s,encoding='utf8')
p=D/'experiment-design.md';s=p.read_text(encoding='utf8');s=s.replace('> 实施设计，尚无Lab148模型、数据包、训练或性能结果。Hy3采用骨干、分词和数据边界已有有限CPU检查；MTP监督、完整恢复等仍须在原创实现中验收。这里的数值是明确的原创实验配置，不是Hy3训练配方。','> 完整实施设计。Lab148原创数据、协议、四主层/单MTP与核心CPU检查已完成，主312832加MTP82800共395632参数；尚无训练、完整生成恢复或性能结果。完整流程按下列计划接续，不把核心通过当实验全验收。')
s=s.replace('参数总数由实际张量清点后发布，当前不虚构一个未实现模型的精确参数数。','实际张量清点总395632参数，其中主312832、MTP新增82800；冻结专家偏置32元素另列。FP32/64参考及14坐标有限差分已核。当前完整提示+目标最长263，目标最长50，不截断，保留1024上下文/256输出预算。')
s=s.replace('MTP神经块/监督/拒绝全链路、RL参数单位及剩余采用指南继续核查；任何差异修订设计并记录版本，不补出闭源训练过程。','随后62项纯函数合同核清采用RL/工具路径。原创Lab148现有284模型/18目标检查已核MTP神经块、监督、梯度与基本缓存；完整训练、拒绝采样/恢复、评分仍待接续。中间padding导致MTP消费位置缺口的失败已修为保留实际位置，不重编号；任何差异均留版本，不补出闭源训练过程。');p.write_text(s,encoding='utf8')
lab_design=s.replace('先读[Hy3专题候选](model-candidate.md)和[带读候选](paper-candidate.md)。','固定原文与实现差异见[SOURCES.md](SOURCES.md)。').replace('../../labs/49-moe-mtp/README.md','../49-moe-mtp/README.md').replace('../../labs/78-speculative-probability/README.md','../78-speculative-probability/README.md')
(L/'training-design.md').write_text(lab_design+'\n本核心包不包含其他Lab；上面的Lab49/78链接用于整书仓库中的互读，固定上游来源列在SOURCES.md。\n',encoding='utf8')
(D/'adoption-next.md').write_text('''# Lab148核心已成，直接接完整流程

当前labs/148-rule-drafts采用data-v1、model-v3、targets-v3。512世界/3072题/9216模式目标独立核算，训练5760/验证1152；最长prompt218/target50/total263。模型总395632（主312832/MTP82800），core-v3保留MTP消费位置缺口，EOS与零监督明确拒绝。284模型检查+18目标检查，0训练更新/质量结果。

1. 接训练/验证CLI、优化器与完整payload检查点，先6与2+4，batch2题×3模式，第3/6步有限验证。绑定数据、源码、模型、计划、mask分母、RNG、游标、验证历史与Adam状态；恢复不能只验文件SHA。完整三seed1000步是设计，不默认运行。
2. 接目标逐词元与MTP单/双候选完整生成。首步主分布，草稿递推复用同一层；标准greedy输出等价、随机条件树精确分布、首次拒绝/bonus/EOS/预算边界。核心两次draft调用不是已实现完整投机采样。
3. 缓存已保存ID/valid/docs/positions/KV及请求/权重/配置/源码，但完整生成检查点还要保存候选、已提交长度、每请求RNG与验证阶段。特别核候选尚未验证时暂停/恢复，不能换标签复用旧权重缓存。
4. 真实子进程读隔离、独立冻结输出评分、失败分母、六任务三模式、计时边界、完整包外运行。核心包只含当前功能，不能当完整Lab。
5. 完整后接Hy3模型/带读/实验三正式页和交互下载，导航/搜索/公式/移动端/进度书签等验收。HY2缺口、Hy4及其余混元多模态、其他家族、Datawhale/整书公开范围继续；持续私有push，首版验收后公开。

当前源码/原文采用范围已够，不继续把未采用的整个框架审计当作实现前置条件。0依赖安装、上游权重、GPU/API/代理/云费，无browser或preview。旧B音频/旧审阅授权不扩用。
''',encoding='utf8')
put(L/'source-contracts.json',{'implementation':'original-rule-drafts148-core-v3','model':'Four main layers with dense first, three8Top2+shared MoE; one additional MTP','upstream_weights_or_code_imported':False,'source_references':[{'repo':'huggingface/transformers','commit':'3e80155a968c1080f11b2710e8b31741ac5ab0ed','path':'src/transformers/models/hy_v3/modeling_hy_v3.py','license':'Apache-2.0'},{'repo':'vllm-project/vllm','commit':'1a1540480dd202a14067cac3eb5c2449f6fd38ef','path':'vllm/model_executor/models/hy_v3_mtp.py','license':'Apache-2.0'}],'differences':['Original byte codec/data/certificates and small architecture; not checkpoint-compatible','Stable tie-breaking for experts; frozen router correction buffer','FP64 tests retain FP64 normalization, lower-precision accumulatesFP32','Explicit causal document masks, ownership-bound cloned reference caches','MTP actual consumed positions retained over invalid adjacent-pair gaps'],'status':'core verified; full training/speculative recovery/scoring pending'})
put(L/'runtime-source-v3.json',{'version':'rule-drafts148-core-v3','files':[{'name':p.name,'sha256':rec(p)['sha256']} for p in sorted(L.glob('*.py'))]})
s=(R/'research/hunyuan-hy3-integration-v1/check-candidates.mjs').read_text(encoding='utf8').replace('hunyuan-hy3-integration-v1','rule-drafts-core-v1').replace('Lab148_implemented:false','Lab148_core_implemented:true,Lab148_complete:false');(D/'check-candidates.mjs').write_text(s,encoding='utf8')
print({'prepared':True,'runtime_modules':len(list(L.glob('*.py'))),'core_complete':True,'complete_lab':False})
