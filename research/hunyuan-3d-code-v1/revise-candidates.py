from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent
P=D.parent/'hunyuan-3d-primary-v1/candidates'
O=D/'candidates';O.mkdir(exist_ok=True)
changes=[]
def revise(name,replacements):
    source=P/name;text=source.read_text('utf8')
    for old,new in replacements:
        assert text.count(old)==1,(name,old)
        text=text.replace(old,new)
    dest=O/name
    assert not dest.exists()
    dest.write_text(text,'utf8')
    changes.append({'path':name,'previous_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'new_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'replacements':len(replacements)})
revise('model-hunyuan-3d.md',[
 ('> 制作状态：原文阅读候选v1。已采用四篇固定版本报告；源码疑点、完整原创实验与正式网站集成尚待完成。此段不进入读者正式正文。',
  '> 制作状态：候选v2。四篇固定报告与1.0/2.0/2.1形状源码已交叉核查，有限CPU组件检查已完成。Paint/PBR采用链、完整原创实验和正式集成继续。此段不进入读者正文。'),
 ('具体侧视权重仍须按实现确认，报告只给出范围与前后端点。',
  '固定[1.0源码](https://github.com/Tencent-Hunyuan/Hunyuan3D-1/blob/454284503670312d4e06f6251c9be2f9f6d0fae7/mvd/hunyuan3d_mvd_lite_pipeline.py#L355)后，可确认Lite六格依次乘1、5/6、2/3、1/2、2/3、5/6。这段代码按固定40×40潜图小格布局；Std默认却采用常数指导2。讲论文机制时，必须说明具体运行的是哪条路径。'),
 ('解码时，模型接收一个具体查询坐标，输出该处相对物体表面的距离信息。',
  '解码时，模型接收一个具体查询坐标，输出一个描述内外与表面位置的标量。论文把它写成SDF；发布代码返回线性投影得到的`occ`，默认标签类型为`binary`，没有把输出自动校准成以米计量的距离。'),
 ('例如约定物体内部为负、外部为正，那么穿过表面时距离值经过零。沿空间采样这些数值，可以用等值面提取方法得到三角形网格。',
  '为了理解零等值面，可以先用“内部负、外部正”的距离函数画一个球；穿过表面时数值经过零。但约定必须和数据、提取器一致：2.1采样脚本会对libigl返回的距离取负，MC和DMC导出又有不同的符号与面朝向处理。不能直接把教学球的正负号套到每个版本。沿空间查询标量场，再提取等值面，可以得到三角形网格。'),
 ('报告的最长潜序列3072，不代表只有3072个输出顶点，也不代表解码网格分辨率为3072。',
  '2.0报告与发布配置的潜序列为3072上限/固定长度这一组口径；2.1报告仍写到3072，但[发布配置](https://huggingface.co/tencent/Hunyuan3D-2.1/blob/0b94677654c57bb9a6b6845cd7b704ccf551d327/hunyuan3d-dit-v2-1/config.yaml)采用4096。它们都不是输出顶点数，也不是三维网格的单轴分辨率。'),
 ('2.1的专家数、路由等细节不能从“MoE”三个字补出来。',
  '固定2.1发布源码后，可以具体追到最后6层的MoE：8个路由专家，每个词元选2个，另有共享专家；选中概率默认不重新归一化。小张量检查确认了门控与辅助损失的梯度行为，但这不等于运行了完整专家网络。2.1发布配置的图像编码器是DINOv2 Large，也不能直接沿用报告的Giant。'),
 ('真实网络的预测速度会有误差，且随状态变化，所以这个算术例子只说明方向和单位，不代表四步就能生成好网格。',
  '真实网络的预测速度会有误差，且随状态变化，所以这个算术例子只说明方向和单位，不代表四步就能生成好网格。实际Euler实现也沿0到1用正步长更新。默认N个时间点包含终点1，而调度器再追加一个1，所以最后一次模型调用的步长为零；N次调用与N段非零移动不能混为一谈。')
])
revise('paper-hunyuan3d2.md',[
 ('> 制作状态：固定2501.12202v5的带读候选v1。源码核读、其他历史版本带读、原创实验和正式集成继续。',
  '> 制作状态：固定2501.12202v5的带读候选v2。形状源码与有限CPU检查已补；Paint/烘焙核查、其他版本带读、完整实验及正式集成继续。'),
 ('## 3. 解码器回答的是某个位置离表面多远',
  '## 3. 用查询坐标找表面，再辨清输出数值的含义'),
 ('给定形状潜表示，再给解码器查询坐标，它预测该处的SDF。我们可采用内负外正的约定：查询点在椅腿内部是负值，在外部是正值，表面附近经过零。然后通过零等值面提取三角形网格。',
  '报告用SDF描述查询输出：给定形状潜表示和坐标，估计该处相对表面的关系。用内负外正的球体距离函数可以理解零等值面，但读发布实现还要多看一步。[CrossAttentionDecoder](https://github.com/Tencent-Hunyuan/Hunyuan3D-2/blob/f8db63096c8282cb27354314d896feba5ba6ff8a/hy3dgen/shapegen/models/autoencoders/attention_blocks.py#L436)直接返回线性层的`occ`，`label_type`默认是`binary`，该方法没有sigmoid、tanh或距离校准。代码中的零面可用于提取形状，不能据输出0.2就断言离表面0.2米。'),
 ('编码器还要输出潜变量分布参数，不能把这个模块只理解成一个确定的坐标降采样器。',
  '编码器还要输出潜变量分布参数，不能把这个模块只理解成一个确定的坐标降采样器。源码的`encode`默认从后验采样；选择`sample_posterior=False`才取均值。前者消耗全局Torch随机状态，固定初始采样器的generator并不足以覆盖所有随机来源。'),
 ('训练路径的起点是高斯噪声，终点是已知形状的潜表示，中间按直线混合。模型预测这条路径的速度，再用预测与目标速度之间的平方误差学习。推理时只保留图像条件、初始噪声和更新规则。',
  '训练路径的起点是高斯噪声，终点是已知形状的潜表示，中间按直线混合。模型预测这条路径的速度，再用预测与目标速度之间的平方误差学习。推理时只保留图像条件、初始噪声和更新规则。发布版的Flow pipeline传入0至1的时间，Euler按`x_next=x+(t_next-t)*v`正向移动。变量仍叫`noise_pred`，但在这个调用链里应按速度解释。默认50次模型调用包含一次终点零步长；最后解码前还要除以VAE的scale_factor。'),
 ('报告采用16个双流块和32个单流块。时间嵌入控制调制，图像编码器提供条件。',
  '报告采用16个双流块和32个单流块，发布配置也对应这组数量。源码双流中的`txt`变量实际承载DINO图像条件；不要据变量名画出不存在的文本输入。时间嵌入控制调制，图像编码器提供条件；潜词元没有因为构造参数出现`axes_dim`就自动获得RoPE，实际`pe=None`。'),
 ('自编码器重建质量应单独评估，不能被后续DiT或纹理的成绩掩盖。',
  '自编码器重建质量应单独评估，不能被后续DiT或纹理的成绩掩盖。还要核查导出坐标：Vanilla查询网格用R+1个点覆盖R个间隔，而该版本MC转换却除以R+1。小型坐标记录器在R=4时发现，末端索引4从[-1,1]范围被映射到0.6。这里检查的是转换算式，未运行Marching Cubes库；原创实验会用“间隔数R”作端点转换，并单独验证两端。')
])
(D/'candidate-revisions.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2)+'\n','utf8')
