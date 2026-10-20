from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/121-small-lm-project'
DEST=LAB/'PROJECT-REPORT-v1.md';assert not DEST.exists()
def obj(path):return json.loads((ROOT/path).read_bytes())
cpu=obj('labs/121-small-lm-project/results/cpu-stage-v1/audit/audit.json')
study=obj('research/small-lm-project-public-intake-v1/study-material.json')
gen=obj('labs/121-small-lm-project/results/generation-v1/audit.json')
assert cpu['passed'] and gen['passed'] and not study['effect_comparison_enabled']
assert len(gen['samples'])==8 and all(not x['valid_utf8'] for x in gen['samples'])
rows=[]
for condition in ['retain','dedup']:
    for role in ['validation','test']:
        v=cpu['scores'][condition][role]
        rows.append(f"| {condition} | {role} | {v['bytes']} | {v['byte_bpb']:.9f} | {v['eos_mean_nll']:.9f} |")
note=f'''# 项目报告：精确去重的条件，是否真的形成了差别

2026-10-20，报告v1。结果包括原创材料上的CPU工程检查、固定公开子集的材料检查、生成检查和单卡/多卡完整执行设计。公开去重效果实验在材料阶段停止，没有质量效应估计；分布式通信首次初始化失败，不记通过。

## 问题和预先约定

问题是：在同一模型、目标呈现预算、初始化seed集合和确认材料下，保留训练精确副本与只保留每个规范正文一份，怎样改变确认材料的每字节负对数似然？

去重改变材料权重、再次呈现机会、流长和邻接关系；即使以后得到差值，也不能单独归因为某个内部机制。主要结果使用最终预算检查点，不能看test选最佳。预定研究seed17/29/43、两种条件、各2048更新；单/四GPU均每步8192目标。这些是原设计，不是已经发生的运行数。

预定材料若没有精确副本，就停止该效果比较。原协议、源锁、profile和后续更精确的训练/生成合同均保存。没有为了得到差异修改来源、20k/2k数量、salt或规范化。

## 两套材料的用途

原创工程材料有24篇基础短文、12来源组，另加6个故意训练副本，共30原件。规范化仅NFC、CRLF/CR转LF和首尾LF；训练retain22篇/dedup16篇，共同验证和工程test各4篇。作者写过并观察过全部材料，test只是工程角色，不是未见科学确认。

公开材料固定TinyStories revision f54c09fd23315a6f9c86f9dc80f725de7d8f9c64。两个原文件合计1,943,728,838B，实际完整校验LFS SHA后，取原train前20,000与原valid前2,000个完整故事。原train按固定规范正文hash与salt分桶，得到训练15,902、验证4,098；原valid用作2,000篇确认角色。按文件前缀选择有顺序偏差，生成来源族关系未知，未完成近重复分析。

独立重建得到retain/dedup两流均14,201,954个uint16位置，逐字节相同；精确副本移除0，跨角色精确暂存0。prepared manifest SHA为`{study['prepared_manifest_sha256']}`。源全文、派生故事和训练流在忽略缓存；仓库保留22k选择身份/偏移、统计、命令和清单。

## 表示、模型和计分

固定259类：256个UTF-8字节、BOS、EOS、PAD。词表不从验证/确认材料学习。训练使用连续流随机等长窗口，可跨文档且预测边界；评估逐文档连续切块，每字节与EOS恰好计一次，后续块重新开始有限上下文。

主指标只聚合字节标签：总字节NLL除以字节数和ln2。EOS单列，不把平均批loss当完整材料分数。共同unigram只统计规范去重训练的2827字节和16EOS，259类各加1，分母3102。uniform259的bpb为log2(259)。

原创CPU模型2层、32维、4头、context32，pre-LN、精确GELU、learned positions、输入输出权重绑定，实际34,784参数。AdamW、全局梯度裁剪和2步warmup后的余弦计划固定。研究结构6层256维、context256，实际只在CPU实例化核4,870,912参数，没有执行研究训练。

## 实际CPU证据

连续12与前5次保存后新进程恢复7次，最终参数、优化器、完成计数、训练/验证历史、CPU/Python/采样器状态均一致，下一批窗口也一致。四段真实新优化为12/5/7/12，共36更新、4608次目标呈现；恢复历史中的前5次不重复计为新工作。

数据阶段10方法与独立重建、训练5前置方法、9类拒绝记录均保留。另从保存参数用另一套float64算式核一个验证文档前8位置，logits最大差约9.55e−8、NLL差约4.43e−8。该有限检查不证明所有输入正确，也不推广为跨版本、跨设备或DDP恢复保证。

| 条件 | 工程角色 | 字节数 | bpb | EOS平均NLL |
| --- | --- | ---: | ---: | ---: |
{chr(10).join(rows)}

共同unigram在验证/test上的bpb为5.823480810/5.821051015，低于两份短程模型；uniform259约8.016808288。unigram读取全部规范训练材料一次，而每个模型只呈现1536个目标且可能重复，所以这张表是工程参照，不是相同数据曝光和计算投入下的算法优劣比较。两模型只在人工材料上各12更新、一个seed，表中微小差值不支持去重有益或有害。首尾train loss来自不同随机窗口，也不能当作同一批目标的前后改善。

## 固定提示的完整生成

在上述检查点和计分记录已经固定后，另在任何生成输出出现前冻结四提示和seed、温度1、最多32采样步骤。只屏蔽BOS/PAD，EOS允许且会停止。采样分布经屏蔽/温度重归一化，与完整模型分布分开保存。

八份结果都用了32步、产生32字节，都未通过严格UTF-8。三对提示输出相同，雨的提示一对有一个字节不同。全部原字节、hex、严格错误位置、替换预览和每步输入/采样轨迹保留，没有选择流畅样例或删除错误字节。

七前置方法和一次独立全轨迹重放通过；重放独立实现概率/上下文/字节检查，但仍使用原decoder。长提示75字节加BOS共有76个ID，第一步裁去44个，只保留32。样例验证的是执行合同，不是语言质量；这8份输出不构成可用中文文本。

## 公开研究的停止和分布式失败

公开两条件实际相同，effect_comparison_enabled=false。真实研究CLI在创建输出或初始化CUDA前拒绝，实时流相等检查也拒绝；没有六次公开研究训练，没有确认分数，没有效果置信区间。结论是“原定材料未形成对照”，不能写“去重不起作用”。

单/四GPU和双CPU通信入口已实现设计。真实双CPU Gloo在进程组设备初始化失败，两进程退出1、零更新；默认及独立子进程UV/TCP设备创建都失败，未确认构建根因。原失败、源码及诊断保留，未改依赖或全局环境。

最终六个单进程方法核等目标数下的rank均值/累积、计分、摘要和研究门，不替代真实通信测试。工程用途仅原创材料，GPU须显式止于1—4更新；研究用途另需冻结非退化材料。CUDA/NCCL容量、性能和真实恢复仍需在相应环境验证，不默认购买计算资源。

## 资源和局限

命令计时分别保留，CPU段计时包含验证和保存；分布式失败的进程时长包含启动和等待。缺少完整统一时间轴，不能把所有时长相加成整体并行占用。能耗、货币成本、GPU吞吐未知，未填零或画实测扩展曲线。

FP32四份基础模型载荷只算参数、梯度和两个Adam状态；研究结构约77.93MB，不含激活/attention临时量、通信、校验副本和运行时。数据并行每卡都有完整状态，不是除以卡数。

数据来源身份和精确去重可核，不意味着近重复或语义独立性已经解决。原创test由作者观察；公开语料未做效果训练；有限CPU/生成检查不证明模型能力。下载/建索引/自动转换不算原文语义通读，所用文档实际阅读范围另在research/reading保存。

## 后续工作与产物入口

本报告支持继续制作完整1707正文、练习、保存结果互动、原创读者包与网站验收。若开展新的人工重复或其他公开材料研究，需要在新问题下另冻结设计；不改写本次停止结果。硬件执行扩展保留原完整设计及未验证边界。

主要入口为README、CPU-README、PUBLIC-DATA-README、DISTRIBUTED-README和GENERATION-README；对应源码、方案、results/data-stage-v2、cpu-stage-v1、ddp-cpu-v1、generation-v1及research/small-lm-project-public-intake-v1保留。正式课程与整书公开状态由项目验收记录决定，不由本报告或私有备份推断。
'''
DEST.write_bytes(note.encode())
print(json.dumps({'path':DEST.relative_to(ROOT).as_posix(),'bytes':DEST.stat().st_size,'sha256':hashlib.sha256(DEST.read_bytes()).hexdigest(),'public_effect_estimated':False}))
