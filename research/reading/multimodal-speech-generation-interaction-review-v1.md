# 1610交互接入：实施与首轮检查

2026-10-17，从c8931c4b96beaff2a8e9c0fd92ad1d099bf9f41a接续。b0429c确认工作区洁净且HEAD=origin/main。本记录先保留实施与首轮检查，不表示修订后的最终浏览器验收已完成；最终结果另记。

## 实施范围

采用frontend-design与playwright技能，分别读取本地SKILL.md。沿用现有VitePress2.0.0-alpha.16/Vue3.5.29、字体、颜色和阅读功能，没有换框架、创建公共站点、安装项目依赖或下载模型。Playwright CLI通过已有离线npm缓存调用。

新增SpeechGenerationLab.vue八模式及speech-generation.mjs有限算术。condition/history/duration/codec在浏览器计算作者小表；playback/cancel只读已保存B轨迹，并从有效播放区间计算游标前样本；quality按固定作者评分重算权重；training显示原alignment及全局分母算术。各处均可复制当前记录，计算字段限14位有效数字，saved字段保留原值。

scripts/build-speech-generation-examples.py从九份已验身份的Lab106原输入/report/alignment提取数据，不执行旧实验。18fc3b首次导出七场景，随后加入P11结尾确认，aafc8f最终八场景输出37720B/SHAeb217ccdf4a36dc62de660ae170b7ddf4fa697fac4d99e16bcc85d7708072e5b；source-v1收据绑定九源及导出脚本。原实验、Gloo失败和真实模型运行状态不变。

b1676c从已审候选创建正式speech-generation-dialogue.md，仅删除制作状态并插入八组件；增加1608/1609相关反链、注册全局Vue组件。523644目录核235内容+7导航，正式页162505B/SHA565dfd8631b0649b2bab5a55aafe97b82beaa814013d75936e178ffd1ab6b97d，九节88小节/六答案/476公式106显示保持。SFC script/template/CSS及全文严格KaTeX通过。正式接入不等本章最终验收。

## 算术与测试

66f214首轮11/12：新测试误把P06的旧代计划当7680，实际作者reference明确只有3840。aea913读取原P06确认，前端实现与原数据没有错误；只纠正测试预期的notAccepted为0，并让界面明确P05/P06不是只改变取消时刻的同条件对照。后续7f9a3a为12/12，523644全站55/55。

覆盖21种比例、625时长组合、三种码本排列的各前缀/目标、空分母、八个已保存播放轨迹、评分权重/配对/缺失、残差移位与81种rank计数。它们是网页算术/数据绑定检查，不增加Lab模型实验数。检查身份保存在speech-generation-interaction-validation-v1.json。

## 第一轮真实浏览器

52b6ee启动首构建session26551，0825ca确认成功，208.03秒；有大于500kB的bundle体积提示，未掩盖或调高阈值。隐藏后台Start-Process预览命令被自动审批拒绝，没有执行；随后用工具管理的前台preview进程fc0ec0/session90314成功，限定127.0.0.1:4177。浏览器会话speech1610以Chrome打开，62628b预先设置错误/警告/HTTP失败监听。

60dde2首次载入、4fda2f读取八组件控件清单。6f6074、611ab3、86611a的三个批次共60条操作记录通过：比例/历史/空时长/分母、码表与普通0、六播放场景、两取消场景、三评分口径/两覆盖政策、四帧移位、rank空分母及八处复制；还验证剪贴板拒绝后的手动回退与恢复、25个widget id唯一。

399a62的一次全页snapshot输出过大，未用截断内容冒称全文复查。controls2首试因getByLabel的exact选择器不匹配超时，原失败保存在controls2-attempt1.json；改为实际观察到的标签定位并修正details打开属性的判断后611ab3通过，没有改产品数值迎合测试。

ff1021确认桌面1440×1000和手机390×844根页面/八组件无横向溢出，六答案展开后476公式均有尺寸；28个超宽显示公式、8个表格滚动容器实际用方向键滚动。该时段pageerror、console warning/error和HTTP>=400均为空。

## 逐张视觉复核与修订

实际查看首轮21张PNG：桌面上下文、八组件、codec深色；手机condition及duration/codec/playback/quality/training上下区域。元素截图自动滚到页面顶部时混入固定导航，因此不能用这些顶部截到的导航推断组件标题损坏；后续改用视口截图检查完整标题。

9d298a现场测得站点通用td/th最小100px，使codec四列固定需400px，而两列布局的容器只有273/341px。它虽然能滚动，却遮住原坐标轴和部分码本，不利于并排比较。手机SVG随viewBox缩放后标签也太小。

随后修改局部CSS：codec/评分/训练/历史表取消100px最小列宽，采用固定表布局和必要的表头换行；手机SVG字体从14增为24源像素，并下移均值标签；时长梯度和播放宽表增加横向查看提示。播放标题改为适用于所有时长场景的“声音准备好了，为什么还没播完？”。未改变算术函数、冻结源和实验结果。

ec6da8的SFC/全文检查再通过，并启动第二构建session4410。随后2927a4一次新命令以-1073741502退出且无输出。续轮确认4410句柄不存在，1d3e8e进程清单无构建/preview，c0c3c8 CLI报告no browsers；build-final.log仅355B、停在构建阶段，不能算完成。原日志复制为build-final-interrupted.log后，3e3773在确认进程已停止的条件下重新构建，不是因单次等待超时重启。

修订后的构建、视觉复查、字号/书签/进度/导航/搜索和最终清理尚须取得终态证据。此前验证仍仅对应首轮构建及各自的明确范围。
