from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
p=R/'research/minimax01-code-v1/model-candidate.md';s=p.read_text(encoding='utf8')
s=s.replace('视觉处理器和完整Lab136尚待。','本版补充已核的VL处理与特征合并；完整Lab136、正式页及家族后续仍待。')
s=s.replace('详见[代码伴读](code-study.md)。','详见[代码伴读](../minimax01-code-v1/code-study.md)。')
old='VL‑01在文本网络前加入视觉编码器和投影。336像素切图与编码器的14像素patch是两层不同操作。已读配置列出28种候选网格，最多18个切块；这还不是最终视觉词元数。是否加入全图缩略图、如何去padding、怎样插入图像位置，仍需用处理器和模型源码确认。摘要512B视觉语言词元与阶段段落所列数值不一致，保持原文差异，不编出一套对齐后的训练过程。'
new='VL‑01在文本网络前加入视觉编码器和投影。336像素图块与编码器的14像素patch是两层不同操作。固定处理器在28种网格中选择最多18个局部图块，另加全图缩略图；模型去掉CLS、拼回局部二维网格并裁去填充，每行末尾插入换行向量，再接上576个缩略图向量。336×336图片最终占1176个视觉位置；672×336与336×672分别占1752和1776个位置。41组独立坐标参考与实际打包一致，实际分词器/处理器也核对了对应标记数。\n\n两种展开路径的有效嵌入已对照，但不把CPU注意力参考替代当成原GPU后端或完整模型验收。多余图片可能被静默忽略，输入数与标记数要主动校验，详见[视觉伴读](vision-study.md)。摘要512B视觉语言词元与阶段段落所列数值不一致，保持原文差异，不编出一套对齐后的训练过程。'
assert old in s;s=s.replace(old,new)
s=s.replace('[研究记录](../reading/minimax01-code-v1.md)','[研究记录](../reading/minimax01-vision-v1.md)')
assert not (D/'model-candidate.md').exists();(D/'model-candidate.md').write_text(s,encoding='utf8')
print('new candidate version; previous version unchanged')
