# Kimi Linear三稿与Lab31：实际验证范围

日期2026-09-20。新增内容制作记录，不修改原`kimi-linear-primary.md`等冻结研究包。资料仍以旧包的28页报告+四份FLA代码真实阅读为基础；K2/Moonlight仅作优化器历史支撑。

## 本批稿件与独立实验

- `kimi-linear-drafts/model.md`：两行关联表→Delta误差→fast-state梯度→逐通道遗忘→层组件与3:1 hybrid→训练/评测/资源。未把勘误列表放成讲解主线。
- `kimi-linear-drafts/paper.md`：从`E_r=β_r e_r`直接推出下三角系统，明确写入后遗忘区间、严格/非严格下三角，随后读实验与性能条件。涉及全部报告结构，重点原理来自p3—6、p14—16、p25—27；不把引用目录当外部全文。
- `kimi-linear-drafts/lab.md`与`labs/31-kimi-linear/**`：CPU小算术、24项针对性检查；无上游代码执行、真实模型/数据/API/GPU。

ID/order经root确认：model-kimi-linear/110、paper-kimi-linear/112、lab-kimi-linear/112。各篇6道折叠详解，共18道；前置只引用已存在主线与本组三篇。尚未移动进docs，也没有运行共享catalog/build。

## 实际命令与结果

```powershell
.venv/Scripts/python.exe labs/31-kimi-linear/check_examples.py
.venv/Scripts/python.exe labs/31-kimi-linear/run_lab.py --out labs/31-kimi-linear/validation/default
node research/reading/kimi-linear-topic-validate.mjs
```

第一项24个unittest方法全部通过。部分方法有多个块长/输入子条件，仍按24计。第二项已实际产生`validation/default/report.json`，保留全输入输出和三个代码文件SHA。第三项使用现有gray-matter/KaTeX，仅检查三稿frontmatter、目标ID、按未来docs路径解析的站内链接、18个折叠练习及所有数学表达式语法；输出`kimi-linear-topic-static-check.json`。这些检查不等于浏览器/移动端视觉验收，集成由root另做。

CPU环境：Python3.12.10、Torch2.8.0+cpu、float64、单线程、确定性算法。无随机输入。没有把unittest运行耗时当模型benchmark。

## 独立检查怎样避免互相照抄

1. 逐步和UT都与第三份纯Python标量循环比较；该循环不使用torch外积、矩阵乘法、三角求解。
2. 单通道变beta例直接手算输出`0,.6,5`，能发现当前输出误删对角线或beta放错位置。
3. 矩阵状态梯度与中心有限差分逐元素比较；单位键损失比由`(1−β)²`独立复算；非单位键用`.5→4.5`反例指出条件。
4. 逐通道遗忘的非交换差矩阵手算为`[[-.27,-.36],[.09,.18]]`；标量遗忘控制例应为零。
5. 未来Q/K/V/alpha/beta全部改动，过去输出不变且未来输出确有变化；切分续算同时检查输出和末态。
6. 资源字节按整数独立算，区分float64算术与float32假想状态，短序列负节省比例作为反例。

## 关键数值

- 6位置、dk2/dv3、非零初態、chunk4；UT/递推输出最大差`4.440892098500626e-16`、末态`2.220446049250313e-16`。尾块长2是本教学实现的额外接口；原FLA朴素chunk要求整除。
- fast-state重构损失`7.881129150101524 → 1.2609806640162446`；没有更新慢权重。
- 同键精确改写两次保持不变；第三个冲突键写成10，使原来的1和2变为`6.5710678118654755/7.5710678118654755`。
- 改写后半段value使后半输出最大变化`6.0027567196492395`，前半仅舍入误差。
- 假想cache：128token混合3.125MiB大于全MLA0.5MiB；4096token为7/16MiB；1,048,576token为1GiB+3MiB/4GiB。均为明确假设，未核发布权重config或实际HF缓存。
- 核心FLOPs代数交点T496，两式值62980096；不测整模型/GPU速度。

## 额外定位核对

本批为写作定位再次核对固定报告p6（输出门/NoPE）、p9（缩放实验和48B/3B/首层dense）、p10（1.4T/5.7T、SFT/RL/PTX/TIS）、p11（EvalPlus/LiveBench具体表格）。这些是既有已读原文的定点复核，不新增整篇阅读计数。

原Linear不加入K3的bounded log-decay、AttnRes或其他改动。归一化/短卷积完整实现未在Lab执行；保存核心状态不等于完整层的全部缓存。报告性能数字仍按作者条件引用。原参考端点/表格次序差异只在paper对应推导附近解释，原PDF与旧研究记录保持原样。

## 尚待root验收

三篇全文独立审校、移入docs、共享目录/索引构建与站点链接检查、浏览器与手机公式阅读。未公开仓库/站点；本次没有执行任何部署。
