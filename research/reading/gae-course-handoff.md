# 1103 + Lab59 作者交接

2026-09-20。完成范围：完整1103候选、获批固定设计的Lab59机制实验、代码块执行、公式/元数据检查、真实失败与通过记录。**正式docs接入、独立候选审读和浏览器验收仍由root处理；本包不把作者检查称为整章独立验收。**

## 先看哪些文件

- `research/reading/gae-course-1103.md`：37,758字节完整正文，6道详细解答，2个完整可执行Python块。ID `course-baselines-values-advantages`，order1103，建议正式地址 `/zh-cn/course/11-reinforcement/baselines-values-advantages`。SHA `12099757734b99486409d21e7350ea56e9232a92e97ad587fa3dab4b3e0df42b`。
- `labs/59-advantage-estimators/README.md`：读者运行、输出解读、作用范围。数值生成由fixture/mechanisms/oracle/checks/run_lab五文件承担，verify_saved是标准库保存结果验证器。
- `research/reading/gae-course-lab59-design.md` 与 `gae-course-lab59-approval.md`：原设计先固定，单独保存root批准和唯一padding补充，不回写已知/未知栏。
- `research/reading/gae-course-execution.md`：接收、失败、修复、重跑与全部命令及真实检查范围。
- `research/reading/gae-course-chapter-check.json`、`gae-course-math-check.json`：代码块stdout/sha、17项转录与CLI检查、188个严格/渲染公式及先修元数据检查。

## 实验的结果与失败

通过报告 `labs/59-advantage-estimators/outputs/cpu-formal-v2/report.json`，SHA `2b601124b150a6fa5baa60438757ba7e6cdd91144f80655f23513d6ae298308b`。44个具名检查；72条完整树路径、16个理论IID有序路径对、六种边界及既定拼接/错误/padding对照。三个差分坐标最大误差 `2.920391706240366e-11`，固定门槛2e−8。

0次SGD，0次critic拟合；无环境运行、模型下载或随机采样。固定八轨迹loss `.418970560604444`，loss gradient `[-.449861111111111,-.309375,-.2953125]`。期望枚举与固定八样本梯度各自核对，不要求相等。真价值组gamma=.9的完整梯度为 `[.522222222222222,.225,.225]`。

v1失败因后继value临时使用float32；其failure和当时五份生成源码快照保留。修复显式float64后同设计重跑v2。两次正式尝试一共6个backward调用，另有正文代码重放2个共享参数backward；均未更新参数。v1没有保存全部中间数组，记录明确承认这一范围。

保存核验命令：

```text
.venv/Scripts/python.exe -B -X utf8 labs/59-advantage-estimators/verify_saved.py labs/59-advantage-estimators/outputs/cpu-formal-v2
.venv/Scripts/python.exe -B -X utf8 research/gae-course-freeze.py --verify
```

第一条重算标准库oracle及固定差分，不做backward；第二条只校验本包与依赖身份、记录一致性，不重跑实验。原GAE研究包已先通过freeze verification，其16产物45来源校验值不在本包内改写。

## 七条边界在正文的位置

1. “gamma-just只要求乘上score后的期望对得上”：定义为score加权期望相同，和条件优势无偏分开；不撤销gamma相对原目标的变化。
2. “起点折扣目标还多一个时间权重”：普通轨迹上起点目标保留gamma^t；原论文g^gamma另列，无权重不能默默当同一式。Lab同时报告两种约定。
3. “错误价值影响的是哪些项”：完整有限误差展开、共同后继误差抵消、非对称误差一般不抵消；exact V是充分保证，不写成数学必要条件。
4. “为什么它也可以看成不同步长的混合”与“任务结束了，还是这次只记到这里”：有限尾权重lambda^(L−1)，carry0不等于末V0；bootstrap/trace/valid分别讲清。
5. MC/GAE端点与误差展开两处保留lambda=1仅在完整终止时无错误尾值；非终止片段仍留gamma^L e_L。
6. “优势乘在策略上，价值目标用来教预测器”：actor系数、MC目标、lambda目标分别算出；原文主方案/脚注与2016后续实现区别，没有默认为同一target。
7. “同一批数据算出来的均值”与“detach解决计算图问题”：IID自包含缩放、LOO条件、同批拟合的统计依赖与计算图分开；旧优势固定后先fit critic不自动出错。没有声称调学习率在AdamW/裁剪下给严格相同动力学。

## 接收建议和未完成项

按作者候选接收，重点独立读Q/V/A教学衔接、有限误差式、不同目标的外层gamma^t、mask语义，以及44项检查是否覆盖其宣称的范围。freeze只承诺字节身份；数学渲染不代替这些内容审读。

正式正文未写个人电脑配置、没有伪造训练日志。上下游来源与版本在frontmatter/正文精确链接；旧实现未确认原论文图配置，原报告曲线不外推LLM。候选没有占位章节或外链代替基础推导。未进行公开部署或Git操作，等root接收后按已有用户授权私有push。
