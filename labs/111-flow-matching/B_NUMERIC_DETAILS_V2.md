# Lab111 B v2 数值细则

本文件补足B主规格的随机键、离散积分与指标归约，和主规格、三个设计JSON共同采用；没有改动或执行既有计划。v2仅明确FP32区间端点与RK阶段时间，替代v1作为采用版本；v1及其16项检查原报告保留。两版其余正文相同，定点边界报告绑定v2与差异。最终采用清单见`b-adopted-v1.json`，不能只读取原始`b-contract-v1.json`而遗漏本细则。C/D执行档案尚待补齐。

## 随机输入的精确键

所有整数字段用十进制、无前导零，所有键用UTF-8，无末尾换行。对任意键K，定义U(K)为SHA-256前8字节大端右移12位得到i后的`(i+0.5)/2^52`。N(K)用U(K+`|u`)、U(K+`|v`)经Box–Muller产生有序cos/sin两值。这是图像用途的键函数；二维仍用已冻结`b_materials.uniform/normal_pair`的键及`-u/-v`后缀，不能把两套分隔符混换。

二维训练用`training-witness`流、各训练seed，延续材料的计数器而非反复使用前128条。时间沿用该流的`time-u`均匀数；logit-normal取`normal_pair(..., prefix="time")`第一坐标z，再计算`1/(1+exp(-z))`。P时间为`.02+.96*u`。转换至FP32后才进入模型和混合公式。二维teacher-stage1/2调用同一个总体的`normal_pair(dataset, stream, seed, index, "noise")`；只生成noise，不生成或提供目标端点。

图像训练键的前缀是`Lab111/Bimage/v1`。成功更新u、批槽b、坐标对j、seed s：噪声K=`前缀|noise|s|u|b|j`，用N(K)；时间K=`前缀|time|s|u|b`，uniform用U(K+`|u`)，logit-normal用N(K)的第一坐标；drop用U(`前缀|drop|s|u|b`) < .1。它们不包含模型、路径或配置名。训练排列按主规格shuffle键的完整32字节摘要排序，同摘要按原image_id字典序。四因素空ID、顺序及原始取值沿用Lab110定义。

图像诊断按冻结evaluation-library的JSONL行顺序遍历全部512图。第q行图的噪声键为`前缀|diagnostic-image|404|q|j`，与时间、raw/EMA、given/null及训练seed无关；各诊断时刻复用同一噪声。图像采样槽i=condition_id*32+noise_slot，噪声键为`前缀|sample-image|505|i|j`，所有模型、seed、CFG、求解器和reference共享。每个N(K)按NCHW连续展平的两个相邻坐标填入，最后转换FP32。所有实际运行要保存这些输入数组/ID及SHA，当前没有生成诊断或采样像素噪声。

教师配对池的排列键为`Lab111/Bpairs/v1|seed|stage|epoch|pair_index`，pair_index为0…2047，完整摘要排序、整数ID破同序；其余512配对只供dev。不同总体在相同seed/阶段用相同索引次序，各自的内容不同。配对ID带总体、stage和seed；R/D的采样与诊断不能误用父教师训练流。

## 模型与计算顺序

MLP的fc0/fc1/fc2/fc3即布局JSON名称。隐藏权重[out,in]用独立CPU generator在`[-sqrt(6/(in+out)),sqrt(...)]`均匀生成；所有bias与fc3权重为0。图像逐张量初始化采用Lab110主规格第7节：卷积按扁平fan_out=out，时间两层和因素embedding的std=.02正态，指定调制/输出层为0；只将seed命名空间替换为Lab111主规格规定的键。固定位置仍FP64构造后转FP32。

网络输入t为一个实际FP32标量。时间sin/cos特征以这个标量提升FP64计算后转FP32；图像先在FP64作1000*t再按Lab110编码频率构造FP64特征、转FP32。原生输出到速度的除法在FP32进行；P没有t=0或1调用。普通训练坐标误差的平方、每样本均值、权重与全批均值均为FP32，具体分块归约在D的等价性门槛中核对。原始计数器/ID永远不用浮点累加。

这里的RK4统一指3/8规则：k1=v(t,x)，k2=v(t+h/3,x+h*k1/3)，k3=v(t+2h/3,x+h*(-k1/3+k2))，k4=v(t+h,x+h*(k1-k2+k3))，新x为`x+h*(k1+3*k2+3*k3+k4)/8`。中点为k1=v(t,x)、k2=v(t+h/2,x+h*k1/2)、新x=x+h*k2。Euler只有k1。代数括号按上述书写顺序，不开融合或编译优化。

均匀网格第i点在FP64按`a+(b-a)*i/steps`构造，端点显式设a/b；h取相邻两点差。阶段时刻由相邻FP64网格ta/tb与固定阶段分数c计算`(1-c)*ta+c*tb`，c=0/1直接取ta/tb，避免累加FP32 h产生越界；状态中的h与算术为FP32。先核FP64阶段时间有限且在[a,b]内，再转FP32传给模型；模型入口使用[float32(a),float32(b)]作边界检查，不能拿FP32时间与十进制端点的FP64值直接比较。0.02/0.98的转换舍入不是越界，也不通过clamp修正错误阶段。解析oracle时间、状态、边界全为FP64。用函数入口计数。模型reference比较同一模型、同一精度；更细FP32网格也不保证数学准确。

G在任意起点时刻a到b有准确伸缩解。记m(t)=alpha(t)*mu，V(t)=alpha(t)^2*tau^2+sigma(t)^2，逐坐标`x(b)=m(b)+sqrt(V(b)/V(a))*(x(a)-m(a))`。bridge输入来自p_.02，对应a=.02,b=.98；不能把它当成纯噪声然后套a=0。M8的混合边缘速度没有在本设计中宣称类似封闭轨迹解。

## 统计量和失败如何计算

所有向量指标先将保存的输出转FP64；参考数组保持FP64。指标分dev/test独立计算，样本原始ID升序。SWD每个方向用稳定排序，方向j升序归约。RBF核为`exp(-||x-y||²/(2*sigma²))`，四个带宽按JSON顺序累加后除4。MMD组内矩阵只去自身对角，跨组包含全部配对；采用128×128块、行块后列块升序、块内C-order FP64求和再顺序累加。留负值，n<2则null+reason。分块不能把距离略负的矩阵公式直接送入exp；使用坐标差的平方和。

均值误差为样本均值与已知目标总体均值之差的L2；原始二阶矩误差为`X.T@X/n`与已知目标`sum w_k*(diag(V_k)+m_k*m_k.T)`之差的Frobenius范数，不先减均值。目标取F/R/D的p1或P的p_.98。NLL是目标oracle的负log密度平均；M8的质量TV为`0.5*sum(abs(mean(responsibility)-weights))`，不是给每点硬分配最近峰。SWD/MMD的参考是独立有限样本，它们带有参考抽样波动。

同一模型相对其reference的求解差，对每点保存绝对L2、`L2/(1+norm(reference))`，汇总均值/最大值；图像每槽保存归一化空间RMSE及均值/最大值。reference未过门槛时，质量评分仍可保留，但求解误差必须null+reason，不能把另一模型当真值。D-map没有同一场的ODE reference，其求解误差字段为null(reason=direct_map_has_no_ode_reference)，可另报相对教师配对终点的学生误差。不同实验不能混用这两种误差。

图像条件成功率分母始终包含全部请求。seen的12个训练模式各目标质量1/12，other目标0；每个计数除以32，TV对13个桶求绝对差之和再乘.5。命中dev模式可以满足完整条件，同时仍进入这个训练模式TV的other桶；holdout对应16+1桶。无效数组、错条件、未命中或缺失均进入other，不能事先筛走。所有缺失/非有限向量使完整集合指标null；有限子集仅作另外说明。单个NLL/均值等若遇非有限同样null，不能静默跳过。

三seed用样本标准差ddof=1。配对差以同dataset/config对照/seed、同输入流与样本槽计算，先分别算每seed指标再作差和跨seed汇总。缺少任何一个seed则完整三seed汇总null，可另列已完成行。不得用槽级bootstrap冒充独立训练重复。实际统计结果尚不存在。

## 有限核对与来源边界

`b_verify_design.py`只检查输入身份、计划依赖/计量、新解析混合场的有限差分与有限指派/指标例子；没有实例化神经网络、训练、教师生成或执行计划里的全量oracle采样作业。图的共享色阶修正在新visual-v2路径中保存，第一版图和原报告不覆盖。

指派API参考[SciPy官方linear_sum_assignment说明](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linear_sum_assignment.html)，所阅当前网页版本1.18.0；实际有限检查锁定本地SciPy1.16.3及其运行时docstring。它返回平方成本矩阵的完整一对一最小指派，官方称修改的Jonker–Volgenant算法；不称读取过该算法全部实现或Multisample Flow Matching原文。无新增Datawhale通读记录。
