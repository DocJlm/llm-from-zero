from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
s=(R/'research/minimax01-vision-v1/model-candidate.md').read_text(encoding='utf8')
s=s.replace('完整Lab136、正式页及家族后续仍待。','Lab136已提供标准库脚本、训练/资源设计和便携包；神经网络训练未实施，正式页及家族后续仍待。')
s=s.replace('(vision-study.md)','(../minimax01-vision-v1/vision-study.md)')
old='当前完整Lab136仍在制作；已有算术核查不等于完成了这份训练设计或模型训练。'
new='[Lab136](../../labs/136-lightning-state/README.md)现已提供算术脚本、严格响应关联、训练/资源设计与便携包。设计规定三种107840参数网络、世界级数据分割、9个计划run和恢复条件；这些训练世界与训练器尚未实现，不把设计预算当作实测。'
assert old in s;s=s.replace(old,new).replace('../reading/minimax01-vision-v1.md','../reading/lightning-lab-v1.md')
(D/'model-candidate.md').write_text(s,encoding='utf8')
s=(R/'research/minimax01-primary-v1/paper-candidate.md').read_text(encoding='utf8')
s=s.replace('后续还需补完采用的缓存、视觉处理源码，再接模型专题与完整实验页。','文本缓存与视觉处理采用范围已完成有界核查，现有[Lab136](../../labs/136-lightning-state/README.md)可复跑算术、检查响应关联并阅读完整训练/资源设计；正式网页验收仍待。')
s=s.replace('实际视觉词元拼接、缩略图和缓存路径还要继续对照处理器与模型源码。','[视觉伴读](../minimax01-vision-v1/vision-study.md)已核缩略图、去边和逐行换行：336×336为1176位置，672×336与336×672分别1752/1776；41组坐标排列与处理器计数一致。文本缓存的固定版本边界见[缓存伴读](../minimax01-code-v1/code-study.md)，不能把几何检查当作完整模型部署通过。')
s=s.replace('完整实验包、训练扩展设计和正式网页待后续批次。','完整CPU实验与训练扩展设计见Lab136；模型训练未实施，正式网页接入待后续批次。本次中英两份2048档共60记录的ID适配与180合成控制计分对照不构成模型成绩。')
(D/'paper-candidate.md').write_text(s,encoding='utf8')
print('model/paper candidates updated without changing prior versions')
