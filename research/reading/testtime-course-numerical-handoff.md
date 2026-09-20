# Lab64数值与保存交接（正文仍在写）

状态：作者限定23机制+7行为完成，可先私有备份。1110完整候选另行交付，尚未并站/根独立验收；不因数值检查通过把整章记为完成。

固定fixture SHA `96484b2122d0b8d430dacc84f98dbc7943cc3bd2e92fb086a965ac6e863be4d6`，7项设计freeze `c08a7e0c3e095469a4b16cea5da4623b6714642f54a686472bb025ae65393107`。候选/分数/树/链/预算没有按结果改。

## 实际执行与失败

1. formal-v1首次运行：23机制组/2780比较、111事件通过；一次完整report构建+一次检查套件。
2. behavior-v1：正常保存重放通过（另一次构建+检查），两个CLI -O guard拒绝；foreign-v1在108事件后progress.json.tmp replace遇WinError5。driver保留已通过group1、全部命令/异常，失败输出保留，无源码修补。
3. 同代码用新behavior-v2/foreign-v2续行剩余行为：foreign成功、核心六文件与formal逐字节一致，再保存复核通过。拒覆盖、篡改fixture/choice/source均拒绝；choice篡改在完整可信重放后拒绝，计一次重放但未进检查套件。
4. 按设计在第一池保存后注入失败：34事件、完整33子集保留，最终report不存在，verify拒绝不完整；此前6项行为记录没有丢。全部7组行为完成。

整体：主入口4次（2完整、1环境部分失败、1注入部分失败），验证器report重放3次；report构建共开始7次，其中5完整/2部分。完整检查套件4次，共92组执行、11,120个机制比较；行为检查另列，不混入这些计数。behavior driver原始+续行共12个CLI subprocess，加手动formal一次共13个CLI入口。没有隐藏一次“重放不算执行”。0模型、训练、API、随机采样。

## 关键结果

全部99索引子集/396选择记录保存。k6覆盖1，但众数1/3，另外三方法2/3；k3加权答案选择19/30与单条最高37/60不同。数值都是人工有限fixture的精确枚举。

树宽度1/2生成/评分4/6节点，分别选错3元/对13元；修改链错→对→错完整保留。路由3/4、5/6、2/3以及错提示7/12，与事前手推一致；2pilot计入槽位和声明位置账。生命周期160/3交点仅抽象单位。

## 实现与限制

数值源 `mechanisms.py/oracle.py/checks.py/storage.py/run.py`由identity逐字节追踪；`verify_saved.py`自身身份在新验证记录保存。两个CLI非assert guard。verify核快照但只用当前可信模块重放；`--source-dir`只是字节比较，不能加载其代码。当前无历史代码映射需求（源码首次成功后未变），未来如改实现应明确映射，不能动态import用户report内快照。

首次failed foreign目录不覆盖；Windows文件占用具体来源没有进一步审计，不能称该原子替换在所有环境保证成功。已写事件、检查可保留，不保证磁盘不可写/强杀/未落盘半条数据能恢复。失败发生在mechanism suite开始前，不能把它说成已实测“第22项数学检查抛错后仍保存前21项”；该路径本批只由逐yield落盘实现支持，未扩大注入。

只实施批准的23+7范围，没有新增全schema组合、模型训练或预算扫参。README提供使用与资源边界。一次正常verify新增**1次完整report重放和1次23组检查套件**，应由执行者另记。

## 可备份与核验

数值包为`labs/64-test-time-selection/**`（含两完整、两失败输出），原始/续行行为脚本`research/testtime-course-behavior.py`、`-behavior-resume.py`及两个行为证据目录。数据/源码均原创，不含上游权重或`.references`。

数值freeze脚本 `research/testtime-course-numerical-freeze.py --verify`只核文件身份，不重做枚举。完整运行复核入口见Lab README。freeze不含仍在写的1110稿；正文交付后另作最终包，不改本次数值冻结字节。
