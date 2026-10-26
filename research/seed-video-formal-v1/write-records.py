from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def load(n):return json.loads((D/n).read_bytes())
assert load('browser-final-v2.json')['passed'] and load('download-check.json')['passed'] and load('visual-review.json')['passed']
assert load('preview-closure.json')['passed']
text='''# Seed视频正式制作与局部验收

2026-10-27；父提交c54e44af77959ffcf20c833d4fd5dfc1aedfe871。前一Goal回合progress，本回合完成一个正式接入批次；整书goal仍active。

## 采用范围和正文

复用seed-video-primary-v1已实际读完的1.0 v2、1.5Pro v3、2.0 v1三报告63页，以及另两份数据摘要12页和六官方网页文字。此次仅回查局部与正式转写，不新增论文、Datawhale、动态视频或音频阅读信用。

四正式页：models/seed-video，papers/seedance，papers/seedance-audio-video，papers/seedance-evaluation。共45节、24道带答案检查题、5处严格KaTeX公式、24正文内部链接；正文398篇+导航7页，旧401目录条目逐项不变。

原创讲解从进门/拿杯/说话/出门的请求切分，分别说明首帧压缩、条件存在性、时空间接连接、联合时钟/人物身份，以及均分/门槛/联合/任务范围。0.56量表异常、表25可见20行与正文22项、混合量表、续接输入范围和历史榜单限制保持可见；没有替作者修值。

## 交互与实验附件

CausalVideoBudgetLab手算合法4n+1帧的潜变量形状和分阶段耗时；AVTimelineLab以原创事件ID区分延迟、角色、顺序与漏事件；VideoEvidenceLab比较同均分分布、条件联合界和任务支持分母。时间轴是代码示意，没有音频播放；80ms是原创阈值。

Lab152/seed-video-v1用标准库完成11组检查，包含2,008表格数值结构/范围、163独立手工校验子集、80支持标记与10数据摘要边界。已知答案来自前批人工审读后的固定研究记录，复核器不执行计算模块。13种篡改拒绝，覆盖输出和-O拒绝。20成员包隔离解压后重跑/复核；源包、public、dist、浏览器下载与HTTP字节摘要一致。原始表值复核不是模型质量复现。

DESIGN.md完整固定B1双角色路径选择修改（75,264参数公式、32,768请求）、B2声音时钟/身份对照（原79,524参数模型、6,144请求）、C的240请求服务媒体评价、D的CPU至八GPU全局预算与完整状态恢复。新增B/C/D入口尚未实现/执行；512组几何配置与资源账检查不构成训练结果。0模型/训练/GPU/云费用/代理/新媒体听核。

## 实际局部检查

467 Node测试通过，生产构建通过；四页×四宽度×明暗两主题=32布局，22px阅读字号。24答案可展开，4收藏与阅读进度可恢复，4本地搜索命中，5实际跨页链接、3锚点跳转、代码复制、实际下载、移动导航与侧栏通过。交互实际36形状、36成本、64时间/身份组合、5评分例、11重叠配置、8支持数值和键盘控制通过。53对比度检查通过。

48张截图保留，实际查看8张，具体文件和观察在visual-review.json，不称全部截图都人工看过。本批最终运行检查无页面错误/console错误或警告；启动的一次goto记录两次连接拒绝，服务就绪后HTTP200；两次下载导航的ERR_ABORTED对应两个成功保存且摘要相同的文件。浏览器和本批拥有的隐藏预览进程均关闭；端口释放。

旧Lab28,975条索引记录不变，除两README追加外无旧跟踪文件改动；74根文件中72精确重算SHA，未重哈希忽略的权重。6入口保留旧字节，192来源/派生、13研究检查文件和35其他旧正式文件摘要不变。维护记录插入/追加保留旧字节；inbox仅改Seed块。

## 失败与限制保留

新测试v1有一项把浮点百分数运算结果与十进制字面值作严格相等比较而失败；v2改为1e-12容差，原测试与日志保留，产品数值未改。prepare第一次因DESIGN已创建目录而mkdir失败，没有生成源文件；随后改为断言该目录仅有DESIGN，再执行生成，prepare-v2通过。此启动错误保留本段诊断，未伪造缺失的日志文件。

browser-reader-v1尚在运行时启动另一个共享页面脚本，导致导航上下文销毁；v2串行执行后通过，两个下载文件均保留。额外暗色表格检查v1没有等待主题动画稳定而失败；读取最终样式后增加350ms稳定等待，v2两项对比度为11.16与10.34。visual-v1的event-table-mobile-dark.png实际是导航后恢复的浅色，文件原样保留并在visual-review标注，另有verified-dark实图；没有把错名文件算作深色证据。生产页面未因此修改。

生产构建后仅删除四新正文文件末尾多余空行，正文/组件/目录内容未改；content-v2重新核内容摘要、公式、链接与旧目录保留，不为EOF空白重跑整站构建。

旧hydration警告仍在全书发布门，当前批干净不等于解决旧警告；构建的大于500kB包警告保持，未调高阈值或声称性能完成。其他家族、17方向、Datawhale逐篇实际通读、全书审校与公开站点终验继续。私有push不等于验收全书。
'''
with (R/'research/reading/seed-video-formal-v1.md').open('x',encoding='utf8',newline='\n') as f:f.write(text)
next_text='''# Seed视频批后的续作

先核本目录final-evidence、formal-lock、私有远端HEAD与HANDOFF最新定位；此批为progress，不能标Goal complete。Seed视频四页/三交互/独立附件和完整B/C/D设计已经落地，B/C/D新增模型/服务/DDP入口仍未实现，不把它们列成已运行。

## 下个实际入口

1. 先对账inbox的“实时语音、LiveInterpret、Seed Audio与SeedRealtime”。当前只发现官方音频索引，正文与试听待做。固定关键报告、版本、示例/代码与延迟口径后实际读原文；从交替说话、打断、同传延迟与音画共同时间的不同任务开始，不把产品标题当通读。
2. 已知发现入口是官方audio博客索引、seedaudio1_0、SeedRealtime页面。应刷新官方版本与可获取全文，未公开的支路、token率、损失或耗时配置保留未知。按本书确实采用的概念核查，不扩大成所有服务的全面审计。
3. 新音频实际听核不能借用旧Lab114回执，代理授权也不自动扩大到新范围。先推进不依赖媒体的原文、推导与实验设计；需要真人试听时提供具体新媒体和脚本，明确工具限制。
4. 然后处理Seed3D/空间重建必要分支，先复用已有三维/世界模型基础和实验；当前仅有Seed3D1.0/2.0及DepthAnything3官方索引发现，不代表全文已读。必要时核关键几何与材质机制，不重复同类Lab。

## 持续保留的门

此批无新模型/GPU/云费。已有Lab152的6步质量失败和Lab153有限短音范围原样保留。三报告63页、两摘要12页的阅读信用在primary批；本正式批新增信用0。0.56原表量表问题、20/22任务范围等没有“修复来源”。

旧hydration、性能和最终发布验收仍未闭合；其余家族/17方向/Datawhale继续。每批有意义成果持续commit/push到现有私有DocJlm/llm-from-zero，完整首版验收后才公开与GitHub Pages。不要等待全书才备份，也不要为私有备份另问已授予的授权。
'''
with (D/'adoption-next.md').open('x',encoding='utf8',newline='\n') as f:f.write(next_text)
print('Wrote honest formal record and next adoption scope.')
