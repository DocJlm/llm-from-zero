from pathlib import Path
import hashlib,json,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;P=R/'research/hunyuan-mt-primary-v1';C=D/'candidates';C.mkdir(exist_ok=False)
rows=[]
for p in sorted((P/'candidates').glob('*.md')):
    s=p.read_text('utf8');original=s
    if p.name=='hunyuan-mt.md':
        target='每条输出都分别检查语义、术语和结构，再报告联合通过率。'
        s=s.replace(target,target+' 如果评价服务失败，要保留“尚未判定”，给出总分上下界与未决数量；不能把它删掉后宣布完整成绩，也不能把未知直接说成翻译错误。')
        s=s.replace('详细实施入口见[原创实验协议](../experiment-design.md)。','详细实施入口见[原创实验协议](../experiment-design.md)。协议中的严格身份对齐和评分上下界已有[独立实现](../protocol_contract.py)，语义翻译实验仍需落实。')
    elif p.name=='hy-mt15.md':
        target='报告公式给出思路，完整工程选择需要另外核源码。'
        s=s.replace(target,target+' 后续Hy-MT2公开SFT代码提供了一个具体检查点：稠密入口将助手分隔符也列为预测目标，MoE入口从它后一个位置开始；两者都把补齐位置设为−100。截断可能删掉全部目标，因此训练前还须确认有效目标不为零。这是后续版本源码观察，不倒填成1.5已经公开的蒸馏实现。')
    elif p.name=='hy-mt2.md':
        target='有些项目由规则给0/1门，有些由裁判给连续分。多约束文档写作“门分×连续分均值”。因此这不必是“整条译文完全正确率”；所有门通过，也可能在事实忠实性上犯错。只跳过LLM裁判的debug运行尤其不能冒充完整基准成绩。'
        replacement='''有些项目由规则给0/1门，有些由裁判给连续分。多约束文档写作“门分×连续分均值”。因此这不必是“整条译文完全正确率”；所有门通过，也可能在事实忠实性上犯错。

沿公开代码读下去，还能看到分母和失败状态的重要性。在固定commit的实现中，缺失输出不会进入overall均分；多约束合成会略过没有得分的维度，全部裁判失败时甚至可能得到1。这些行为已用离线夹具复现，不能据此推断论文历史成绩一定受了影响。完整结果应同时保存原始测试数、实际作答数、有效裁判数和未知项。

`--skip-llm`也不能直接当离线保证：入口重新赋值配置集合，但评分模块保留了先前导入的集合，术语失败还会另走裁判回退。离线检查应使用明确的隔离和替身；这次夹具没有调用真实服务，也不形成模型成绩。'''
        assert target in s;s=s.replace(target,replacement)
        target='表4的7B单约束89.73、多约束72.67、总分83.14，可由两组样本量加权近似还原；直接两列平均会得到81.20。'
        s=s.replace(target,target+' 数据文件的7344行对应1081个不同md5，多数内容有多种指令语言版本；对齐要使用复合身份，估计不确定性也须保留同源分组，不能把所有行都假定为独立源句。')
        target='量化表的BF16数值与主表不同，表注没有完整说明翻译列指标身份，当前只能在同表内谨慎比较。'
        s=s.replace(target,'公开训练入口目前可确认的是SFT/LoRA演示及相应模板、分布式配置，并未由这些文件证明论文整套FCPT循环已开放。三规模的HF配置都写262144位置容量，主页翻译建议则为8192上下文；配置数字不等于长文本质量已获验证。Transformers5.6的聊天模板默认返回字典，阅读示例时也应使用匹配版本。\n\n'+target)
    (C/p.name).write_text(s,encoding='utf8',newline='\n');rows.append({'name':p.name,'changed':s!=original,'old_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'new_sha256':hashlib.sha256((C/p.name).read_bytes()).hexdigest()})
s=(P/'experiment-design.md').read_text('utf8').replace('实验协议 v1','实验协议 v2')
s=s.replace('状态：已定义问题、数据合同、训练/对照、CPU至多GPU执行预算与验收；尚无新Lab、模型、训练或翻译实测。','状态：已核采用的评分/训练源码，新增严格身份、评分上下界和JSON结构合同原型；完整实验尚无新Lab、模型、训练或翻译实测。')
s=s.replace('输入JSONL只含id、direction、source、context、glossary、output_contract。','输入JSONL只含id、instruction_lang、direction、source、context、glossary、output_contract。唯一键为(id,instruction_lang)，另存语义组ID供划分/聚合，不按id向其他指令语言回填输出。')
s=s.replace('模型可生成多份候选，但不能将有答案的输入重复计成多个测试样本。','模型可生成多份候选，但不能将有答案的输入重复计成多个测试样本。若未来引入外部裁判，裁判超时/不可解析保留unknown，不当作真实翻译错误；在固定全分母上报告保守上下界，所有必要裁判完成才报完整成绩。同源多语言版本按组bootstrap，不按独立行缩窄区间。')
s=s.replace('loss按全局有效目标token归一，padding不参与。','loss按全局有效目标token归一，padding不参与。预处理检查每条至少1个目标，截断后全-100拒绝进入优化器；数据坏行单列，不能以nan训练日志掩盖。')
s=s.replace('已做15组纯标量/有限编码算术（含32种稀疏块穷举），没有任何模型训练、前向、反传或上游评测。下一先核IFMTBench run_eval/scoring/validators与数据身份，以及选用HF配置/训练入口；再落实数据与独立评分器，正负对照通过后进入小模型。保留上述未知项，不以下载资料代替阅读/运行。','前批15组纯算术仍保留。本批30组固定上游评分路径、26组模板/目标mask与loss检查、25组原创合同检查通过。只有2次纯logits loss和1次tensor backward，0神经模型前向或更新；9次模拟裁判、0真实API。原型见protocol_contract.py，尚未具备语义AST、完整数据、训练、融合或量化实验。下一直接落实数据与独立语义评分，正负对照通过后进入既定小模型。三代论文的跨表评测差异仍留疑，不伪装已复现。')
(D/'experiment-design.md').write_text(s,encoding='utf8',newline='\n')
shutil.copyfile(P/'check-content.mjs',D/'check-content.mjs')
(D/'candidate-revisions.json').write_text(json.dumps({'candidates':rows,'experiment_design_version':2,'previous_candidates_untouched':True},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'candidate_count':len(rows),'changed':sum(r['changed'] for r in rows),'design_version':2}))
