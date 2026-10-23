from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/147-state-budget'
def read(p):return json.loads(p.read_bytes())
assert read(L/'recovery-check-v2/results.json')['passed']
score=read(L/'score-v2/results.json');split=read(L/'score-split-v2/results.json');assert score['correct']==score['parseable']==split['correct']==split['parseable']==0
p=L/'README.md';s=p.read_text(encoding='utf8')
old='本目录已实现原创数据、独立解释器、短答/演算/自主协议、纯注意力/纯状态/混合模型和核心检查。训练CLI、训练与生成中途恢复、真实生成的独立评分、答案读取隔离及完整Lab便携包仍待接入；当前检查不等于学会解题，也没有训练结果。完整实施方案见[training-design.md](training-design.md)。'
new='本目录已实现原创数据、独立解释器、三模式协议、五种模型对照、训练/生成与检查点、独立评分和恢复检查。固定CPU短运行完成6次更新；连续6与2+4恢复的完整状态一致。它用于检验实验链条，18次真实生成仍全部未解析成功、未答对，不能声称已经学会解题。完整三seed训练、RL与单至八GPU实验设计见[training-design.md](training-design.md)。'
assert old in s;s=s.replace(old,new)
marker='## 7. 怎样解释状态容量与现有边界'
extra='''先运行下面的小规模训练，再生成并独立评分；每个输出目录都要是新目录。`--batch-questions 2`表示2道题各取3种模式，即每次更新6个样本。

```bash
python labs/147-state-budget/train.py --data labs/147-state-budget/data-v2 --out labs/147-state-budget/my-train --updates 6 --batch-questions 2 --validate-every 3 --validation-questions 2
python labs/147-state-budget/generate.py --data labs/147-state-budget/data-v2 --checkpoint labs/147-state-budget/my-train/checkpoint.pt --out labs/147-state-budget/my-generated --limit 6 --max-new 160
python labs/147-state-budget/evaluate.py --data labs/147-state-budget/data-v2 --samples labs/147-state-budget/my-generated/samples.json --out labs/147-state-budget/my-score
python labs/147-state-budget/estimate.py --out labs/147-state-budget/my-estimate
```

train只读训练和验证文件，generate只读公开题面；实际审计子进程已封锁答案/世界文件，先确认封锁生效，再执行训练与生成且没有触发受保护读取。独立evaluate才读取答案并用oracle重新计算。训练loss先对每样本目标词元平均，再对样本平均，不能让长证书仅凭更长就占更大权重。

训练加`--stop-after 2`在第2次更新后保存；恢复时指定原checkpoint、相同总计划6和其他设置，把输出改到新目录并去掉stop-after。生成加`--stop-after 163`按累计输出词元停下；原运行中此时完成第一个请求、第二个请求生成3词元。加`--resume .../generation.pt`接着跑，冻结输出与连续生成同字节。这里验收的是明确保存边界，未承诺任意断电前最后一个词元都已落盘。

检查点保存模型、优化器、完整计划、游标、RNG和验证历史；生成还保存请求顺序、卷积/SSM/KV、解析器和独立采样RNG。身份或关键状态损坏会拒绝，已核29种训练和25种生成变异。校验还区分可能从未激活的专家与始终参与计算的参数；后者缺失Adam状态不能静默当新优化器。`.pt`留在本地并记录哈希，便携包用确定配方重建，不分发上游权重。

'''
assert marker in s;s=s.replace(marker,extra+marker)
old='当前完成的是核心实现。训练checkpoint、生成中断文件和读隔离尚未实现，不要拿内存中可以续算就宣称磁盘恢复已验收。完整训练、RL和多GPU设计仍保留；默认没有云费用。公开版本仍要等待全书首版验收。'
new='''相同上限160的18请求实际输出1818词元：short638、trace637、auto543；差异预算short32/trace160输出1377：184/621/572。两次均0正确、0可解析，自主模式六次都没有生成合法选择。上限由可见模式决定，坏协议也不从分母删除。差异预算改变了共享随机流消耗，后续请求不保证相同抽样轨迹；这些数字是两个诊断运行，不能归因为纯预算效应或闭源模型能力。

六道题来自同一世界；世界级bootstrap虽有输出，但单世界区间不能代表泛化置信度。timings.json记录实际模型调用和采样分量，不是包含分词/传输/文件加载的端到端首词元延迟；并行诊断进程的耗时不作速度基准。正式速度研究按完整设计控制预热、设备同步、进程与token-ready测点。

当前采用runtime-source-v2：补查发现旧校验允许缺优化器状态、负二阶动量和缺验证历史，修正后重跑；v1原源、权重哈希、输出和日志保留，v1/v2模型与训练日志仍一致。完整三seed学习、RL和多GPU保持完整扩展设计；默认没有云费用。公开版本仍等待全书首版验收。'''
assert old in s;s=s.replace(old,new);p.write_text(s,encoding='utf8',newline='\n')
p=L/'training-design.md';s=p.read_text(encoding='utf8')
old='> 完整实验设计；Lab147核心数据、独立解释器、三模式协议、原创混合模型和必要CPU检查已实现。训练/生成CLI、中途落盘恢复、实际答案读隔离、独立生成评分与完整Lab包仍待接入。当前采用data-v2/bytes147-v2，补齐初始值范围和±100合计边界；0优化更新，没有解题质量结果；多GPU与完整训练保持设计。'
new='> 完整实验设计。CPU单进程训练/生成/断点恢复/独立评分/答案读隔离已实现；采用data-v2、bytes147-v2和runtime-source-v2。6更新诊断与18请求实测均留原始结果，不能替代完整学习实验。完整三seed1000更新、RL及多GPU仍按下文实施设计，不默认付费执行。'
assert old in s;s=s.replace(old,new)
s=s.replace('先固定3个种子147/148/149，各1000更新、全局batch32、','先固定3个种子147/148/149，各1000更新、全局batch32道问题（每题三模式，共96样本）、')
s=s.replace('先做6更新与2+4恢复的小检查，完整训练仍独立计划，不会用短跑替整条学习曲线。','已做6更新与2+4恢复，模型/优化器/全部RNG/游标/验证历史及日志一致；最长连续6更新，完整训练仍独立计划，不用短跑替学习曲线。')
s=s.replace('DDP第一阶段复制小模型。global batch32在2/4/8卡分别16/8/4序列；','DDP第一阶段复制小模型。global batch32道问题在2/4/8卡分别16/8/4道问题，即48/24/12个模式样本；')
s=s.replace('数据文件已分为worlds、public-problems、answers、train和validation。','数据文件已分为worlds、public-problems、answers、train和validation。训练按完整short/trace/auto三元组打乱，batch_questions指问题数，sample_cursor是其3倍；恢复不能偷换这个口径。')
s=s.replace('生成器实际封锁这些文件。','实际审计子进程已封锁这些文件并完成训练/生成：先做一次主动读取探针确认拒绝，执行期0受保护读取。它证明该受检CLI路径，不宣称一个通用安全沙箱。')
s=s.replace('完整模型主配置。先核纯状态，再核混合全调用链。','完整模型主配置。先核纯状态，再核混合全调用链。完整模型推理缓存当前限制batch1、eval、无autocast；DDP与混合精度推理扩展不能只据状态块检查声称完成。')
s=s.replace('训练/生成落盘恢复与完整学习实验仍待实现，不能沿用源检查的通过数。','训练/生成落盘恢复本批已检查，完整学习实验仍待执行；不沿用源检查的通过数。')
s=s.replace('便携包计划包含原创源码、规则数据、配置、冻结原始输出、独立评分、必要检查、运行环境、SHA、来源与许可。','便携包包含原创源码、规则数据、配置、冻结原始输出、独立评分、必要检查、运行环境、SHA、来源与许可；本地.pt不打包，用相同源/数据/计划生成2步检查点核payload，再在包外生成与评分。')
s=s.replace('Lab147数据、协议、小模型和内存缓存核心已实现；训练/生成恢复、实际读隔离、独立评分及完整包外验收仍须接入。','Lab147数据/协议/模型/训练/生成/检查点/独立评分均已接入；训练6与2+4及163词元生成暂停恢复已通过。29训练/25生成坏payload拒绝，实际读隔离通过；包外结果按维护验收记录登记。')
s=s.replace('下一接入Lab147训练/生成中断恢复、独立评分/读隔离和完整便携验收，最后接正式模型/带读/实验页及交互下载。','下一将TurboS/T1候选与Lab147接入正式模型/带读/实验页、交互和下载验收。')
needle='同步计时、预热和5次重复，分别报预填充、逐步解码与训练更新。'
s=s.replace(needle,needle+' 当前timings.json只有模型调用/采样分量；正式TTFT需从已明确的请求接收或已分词输入边界计时，到token-ready输出事件，完成延迟到最后输出事件，单列分词、传输、加载和序列化。固定进程/设备，不能把并行诊断时间直接当基准。')
s=s.replace('同时记录seed与实际EOS/长度终止。','同时记录seed与实际EOS/长度终止。当前CLI每次运行共用一条独立采样随机流，预算变化会改变后续请求的随机数消耗；严谨单题反事实对照需预先按请求ID固定独立随机流，并重新登记源码身份，不能从本批两次运行直接推纯预算因果效应。')
p.write_text(s,encoding='utf8',newline='\n')
p=L/'SOURCES.md';s=p.read_text(encoding='utf8').replace('当前目录仍是Lab147核心阶段，完整训练、生成和包外全流程完成范围由后续验收继续登记。','本版已接入训练、生成、检查点、独立评分和读取隔离。恢复实现沿本书Lab145/146改造：三元组问题批量、独立状态缓存、合法模式的动态预算、严格Adam状态与验证历史校验。完整三seed学习、RL、多GPU是完整扩展设计，尚非实测。')
s+='\n运行采用runtime-source-v2。校验修正前的13模块快照及真实运行保留在research/state-budget-recovery-v1/before/runtime-v1；新旧模型和训练日志一致，变化是拒绝不完整/非法恢复状态。计时为实际组件读数，未伪造成生产TTFT、GPU性能或云费用。\n';p.write_text(s,encoding='utf8',newline='\n')
for name in ['model-candidate.md','paper-candidate.md','t1-candidate.md']:
 s=(R/'research/state-budget-core-v1'/name).read_text(encoding='utf8');marker='## 8.';assert s.count(marker)==1
 para='Lab147已经接入真实训练、生成、独立评分与断点恢复。6次更新与2+4恢复保持完整状态相同，生成在第163个词元处暂停后继续得到相同冻结输出。相同160上限的18请求全部未形成合法协议、全部未答对；这些失败也计入预算。该结果证明短诊断的能力仍有限，不能从状态公式或恢复通过推断解题质量。\n\n'
 with (D/name).open('x',encoding='utf8',newline='\n') as f:f.write(s.replace(marker,para+marker,1))
print('three Lab docs and three candidates updated; complete design retained')
