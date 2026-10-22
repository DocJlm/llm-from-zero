from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
p=R/'research/glm53-primary-v1/model-candidate.md';old=p.read_bytes();s=old.decode()
copy=D/'before/research/glm53-primary-v1/model-candidate.md';copy.parent.mkdir(parents=True,exist_ok=True);assert not copy.exists();copy.write_bytes(old)
a='高级方法的独立原论文阅读继续，不能用本稿替代SAO/mHC全文。'
b='SAO与mHC原论文已另有全文阅读记录和带读候选；完整配置迁移、缓存与视觉路径仍待验证。'
assert s.count(a)==1;s=s.replace(a,b)
a='混合矩阵用有限轮行列归一化，使约束近似成立；归一化存在epsilon，不能把它写成精确数学投影，更不能推出整个网络一定稳定。结构图是理解入口，具体数值行为仍要看训练、精度与实现。'
b='''理想的混合矩阵非负，每行、每列之和都是1，叫双随机矩阵。每路从其他路取加权平均，所有路的总和保持不变；但它仍可能把[1,−1]混成[0,0]。保留均值不等于保留全部信息，这个约束也只作用于旧残差交换，不能覆盖新加入的子层输出。

参考实现用有限轮行列归一化，使约束近似成立。它先逐行softmax再按列归一化，并在多处加入epsilon；这与论文理想极限、论文先列后行的20轮公式应分开。输入改变还会改变混合权重，所以即便固定矩阵不放大向量，也不能单凭这一点保证整个函数的梯度稳定。

[mHC带读](../mhc-primary-v1/paper-candidate.md)从两路平均推导这些边界，[Lab135](../../labs/135-mhc-mixing/README.md)给出精确分数、有限归一化和动态权重导数的原创算例。Flash固定混合层已与独立小张量计算核对前向和梯度；这仍没有完成完整模型部署验收。'''
if '\r\n' in s:b=b.replace('\n','\r\n')
assert s.count(a)==1;s=s.replace(a,b);p.write_bytes(s.encode())
assert p.read_bytes()!=old
print('GLM candidate header and section 5 updated; before bytes preserved')
