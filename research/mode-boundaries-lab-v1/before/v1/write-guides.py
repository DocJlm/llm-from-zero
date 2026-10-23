from pathlib import Path
import shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/146-mode-boundaries';P=R/'research/hunyuan-dense-a13b-code-v1'
s=(P/'experiment-design.md').read_text(encoding='utf8')
pairs=[
 ('# Lab146完整设计：模式、演算记录与答案边界','# Lab146完整训练与CPU至多GPU设计'),
 ('> 尚未实现的完整实验设计。已有一手阅读、采用语言源码及去重映射、随机小配置CPU前向/反向、真实词表/监督边界/停止规则检查；以下计划CLI仍不存在，尚无本实验训练、采样或GPU结果。所用原模型权重未下载，代码合同诊断不是本实验的训练成绩。','> 数据、模型、协议、单设备训练/生成、恢复与独立评分CLI已实现。实际仅CPU短诊断：最长连续6次更新，12生成请求正确0、可解析0；完整1000步、三seed、强化学习和多GPU均为未执行的完整扩展方案。源码合同诊断与本实验运行各自保留证据。'),
 ('合732544；须待实际实现逐参数核对，不将规划算式写成实测模型计数。计算匹配的Dense中间宽288，总参数规划288128；参数匹配的Dense中间宽864，规划730496。','合732544，已与实际模型逐参数计数一致。计算匹配的Dense中间宽288，实际288128参数；参数匹配的Dense中间宽864，实际730496参数。'),
 ('学习率计划和辅助系数写配置，先用固定值再做消融。','当前恒定学习率计划和辅助系数写检查点设置；默认aux=0.01，另用0控制。三个配置分别为configs/moe.json、dense-compute.json、dense-parameter.json。完整每配置三seed各1000步，共九条训练曲线，尚未执行；只用验证集选择，不用test调参。'),
 ('每100步在固定验证问题上计算两模式损失；只用验证集选配置。','每100步在固定验证问题上计算两模式损失；默认validation-limit=0使用整个1536模式样本，只用验证集选配置。短诊断显式使用validate-every=3、validation-limit=12，不冒充全验证集。'),
 ('必要短诊断采用连续6更新与2+4恢复，比较完整状态；冻结模型后两模式各选至少覆盖6题型的请求，保留所有输出与0分。','已做必要短诊断：连续6更新与2+4恢复完整payload/指标相同；冻结模型后两模式各覆盖6题型，保留全部12输出与0分。生成在第37个词元中断，当时前三请求完成、第四请求输出2词元；恢复后全部143词元与完整输出相同。'),
 ('## 5. 计划入口、恢复与独立评分','## 5. 已实现入口、恢复与独立评分'),
 ('计划命令：','已实现命令：'),
 ('实现后再给真实可复制命令，当前不把这些名称当已存在工具。','可复制短检查和恢复命令见README。check-data、check-protocol、check-reference、check-scoring与estimate均只用标准库；check-model、check-routing、check-cache、check-recovery及train/generate需要PyTorch/NumPy。'),
 ('仍需实现以上CLI与原创建构，再正式页/交互/下载验收。当前诊断不填补本实验尚未实现的缺口。','本实验单设备CLI与原创建构已落实，正式页/交互/下载集成待续。DDP/专家并行和GRPO仍按以上完整设计扩展，现有CLI会拒绝多进程WORLD_SIZE，不暗示它们已经运行。')]
for a,b in pairs:assert s.count(a)==1,a;s=s.replace(a,b,1)
s=s.replace('## 4. CPU参考与完整训练','''## 4. CPU参考与完整训练

完整CPU命令示例（未执行）：

```powershell
foreach ($seed in 145,146,147) {
  python -B train.py --data my-data --config configs/moe.json --seed $seed --updates 1000 --batch 32 --out ("full-moe-" + $seed)
}
```

对两个Dense配置分别重复同样三seed，并把out改成独立目录。单CUDA训练可追加`--device cuda --precision bf16`，只在设备支持时使用；没有GPU时保留CPU方案。完成后以相同checkpoint分别运行`--modes fast`和`--modes trace`，相同输出上限与各自预注册上限分成两个实验，prefill=none与fast-empty也分别记录。整组test有768题/1536模式请求，按世界做配对汇总和不确定性重采样，不能把同一世界六题当六个独立世界。''',1)
(L/'training-design.md').write_text(s,encoding='utf8',newline='\n');(D/'experiment-design.md').write_text(s,encoding='utf8',newline='\n')
for name in ['dense-candidate.md','a13b-candidate.md','paper-candidate.md']:
 s=(P/name).read_text(encoding='utf8');s=s.replace('后续Lab146将使用','Lab146使用').replace('Lab146将把','Lab146保存').replace('Lab146实现仍为下一阶段。','Lab146源码和必要CPU检查已完成，正式集成待续。')
 s+='\n\n配套实验：[Lab146候选](lab-candidate.md)与[完整训练设计](experiment-design.md)。当前原创模型732544参数，最长连续6更新；6题两模式共12请求，143生成词元，正确与可解析均0。训练6与2+4恢复、生成中途恢复、独立评分及读文件隔离各有实际证据，不能将短检查当完整训练或原模型成绩。\n'
 (D/name).write_text(s,encoding='utf8',newline='\n')
s=(L/'README.md').read_text(encoding='utf8').replace('](SOURCES.md)','](../../labs/146-mode-boundaries/SOURCES.md)').replace('](training-design.md)','](experiment-design.md)')
s=s.replace('\n\n## 1.','\n\n> 研究候选：Lab146源码与CPU证据已落盘，正式网站集成待续。\n\n## 1.',1)
s+='\n\n主线互链：[MoE](/zh-cn/course/09-modern-architectures/mixture-of-experts)、[混元Large](/zh-cn/models/hunyuan-large)、[Lab145](/zh-cn/labs/expert-cache)。\n'
(D/'lab-candidate.md').write_text(s,encoding='utf8',newline='\n');print('Lab README, full training design and four candidates ready for static review')
