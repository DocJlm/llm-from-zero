from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
p=R/'research/glm53-primary-v1/model-candidate.md';old=p.read_bytes()
assert old==(D/'before/research/glm53-primary-v1/model-candidate.md').read_bytes()
s=old.decode();nl='\r\n' if '\r\n' in s else '\n'
pairs=[
('SAO与mHC原论文已另有全文阅读记录和带读候选；完整配置迁移、缓存与视觉路径仍待验证。',
 'SAO与mHC已有独立带读；固定后端已完成配置加载及随机小模型的数据流检查，视频多束路径的已知限制另行记录。'),
('状态会携带长距离信息；“线性”不等于只看附近几个词。但有限状态也不保证能逐字恢复全部历史，所以混合模型还保留稀疏检索层。',
 '状态会携带长距离信息；“线性”不等于只看附近几个词。但有限状态也不保证能逐字恢复全部历史，所以混合模型还保留稀疏检索层。线性缓存的形状可以固定，索引层的主潜变量及参考实现的逐词索引状态仍会随序列增长；池4不等于这些缓存都自动缩成四分之一。'),
('评测文中的1fps抽帧与发布处理器默认2fps是两个不同设置，不应混写。',
 '评测文中的1fps抽帧与发布处理器默认2fps是两个不同设置，不应混写。\n\n视频还有一个容易漏掉的细节：原始video占位符展开后，各视觉片段用的是image标记，处理器结合视频起止区间区分图片和视频。本批固定后端的单束视频生成通过，但多束扩展仍按原始video标记计数，会丢失视频特征并报错。这个限制属于具体版本的生成路径，不能外推成模型不支持视频。[配置、缓存与视觉链路伴读](../glm53-pipeline-v1/pipeline-study.md)给出了完整的例子与检查范围。'),
('<summary>已有CPU索引器结果，能否声称Flash部署已经通过？</summary>',
 '<summary>已有索引器和随机小模型结果，能否声称Flash部署已经全面通过？</summary>'),
('不能。隔离小类没有加载模型权重，也没有验证完整配置迁移、缓存、视觉编码器或生产kernel。它只能支持该小范围的数值和边界结论。',
 '不能。后续检查已覆盖真实配置迁移、随机小模型的缓存和图片/预解码视频链路，也记录了视频多束失败。但它没有加载发布模型权重，没有测GPU生产kernel或任务质量。每个结论都应保留对应的输入、版本和执行范围。')
]
for a,b in pairs:
 assert s.count(a)==1,a
 s=s.replace(a,b.replace('\n',nl))
p.write_bytes(s.encode())
print('GLM candidate updated with verified configuration/cache/vision scope and beam limitation')
