"""Create the acceptance narrative only after the measured final evidence exists."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
e=json.loads((D/'final-evidence.json').read_bytes())
assert e['local_functional_acceptance'] is True
text=f'''# Seed声音七正式页、交互与独立实验附件

2026-10-27，父提交29df40cd8b5b181d0f8c4af1fa11be646bac8813。此批为progress，Goal active，仓库保持私有、Pages未启用。原文阅读信用沿seed-audio-primary-v1，本批新增论文/Datawhale/动态视频/音频试听信用均0。

## 完成范围

七页：models/seed-audio；papers/seed-tts、seed-asr、clasi、seed-liveinterpret、seed-full-duplex、seed-scene-audio。全书405正文+7导航（180课程、60模型、94带读、70实验、1资源）。新增68节、42份实质答案、5个严格公式、38个正文内部链接；旧405条目录元数据保持。

三个原创交互分别呈现上下文与声学概率、稳定语义提交与遗漏、单侧时长奖励/等待平顶/KL正值边界。范围是可复算教学例，未冒充模型识别、翻译或训练曲线。源码数学8项测试纳入整套475测试；浏览器另外核实际控件、键盘、重置和展示。

正文从具体请求、条件与反例进入，再解释报告方法与评价。原TTS/ASR/同传图表不一致、四/十领域分母、SVIP边界和全双工量表均保留；博客图不直接重印，避免将不清尺度或跨任务差值混成新成绩。

## 独立附件与设计

labs/106-speech-generation/seed-audio-v1包含标准库14组有限核查与独立保存记录复核；171个PDF所选值、71个图表值，另核CLASI时长/片段合计。原上游数字出现位置、原图/行列的阅读检查留在primary批；独立包明确只带冻结夹具，不含.references、上游图文或声音。

16成员ZIP隔离恢复、重新运行并逐字段复核通过；13类篡改拒绝，输出覆盖及-O关闭断言被拒绝。仓库包、public、dist、浏览器实际下载和HTTP字节一致，SHA256为{e['package_sha256']}。它是独立可复算附件，不能抵抗攻击者同时替换程序/答案/所有清单，需要可信包摘要为根。

DESIGN.md给B1的2048程序特征、1536/256/256说话者划分、9比较条件、三种子；B2的80事件轨迹、60/10/10划分、20维显式可见状态、稳定ID/取消版本、四训练对照；C自有/获授权真实媒体、模型资格、时钟、失败/重试和盲评；D CPU/单卡/2/4/8卡与多副本/并发、有效全局批次、内存估算与恢复。所有B/C/D新增入口尚未实现或执行，实际结果保持null。

首次附件运行后，审校发现B2状态维度和取消规则还不够具体；改成20维字段与材料预定取消清单，再以companion-v2冻结最终reference-run。旧设计和首次运行保存在design-initial.md与reference-initial-run，未覆盖。此修订只补实验合同，不生成新的训练成绩。

## 实际检查与边界

{e['node_tests']}项测试通过，最终build-v3生产构建通过。build-v1被主动停止：静态审查发现控件使用rem字号，改成继承读者字号的em后重做构建；不是因等待超时重启，也不把中止当一次成功。build-v2通过后截图又发现表格单元格仍受VitePress默认14px影响，容器22px检查不足以覆盖单元格；补局部继承与实际th/td检查，再完成build-v3。大于500kB的既有chunk警告仍保留。

浏览器有{e['layout_combinations']}个最终有效布局（7页×4宽度×明暗主题）；实际累计80次，三个交互页修复后重测24次。大字号22px、新交互单元格19.8px、42答案、7页收藏/进度恢复、7搜索、7条实际跨页链接、3个异步锚点、复制、移动导航、侧栏及真实附件下载通过。三个交互的15表状态与附加控件检查通过；{e['contrast_cases']}项最终对比度达4.5。生成{e['screenshots_generated']}张PNG，实际查看{e['screenshots_actually_viewed']}张，其中13张用于最终视觉通过、4张为发现问题的旧交互截图，范围见visual-review.json。未改变的非交互页与功能检查沿用v1，CSS影响的三页布局和视觉用v2证据。

当前批浏览器没有页面异常或控制台错误/告警；附件点击产生的下载导航终止仅按精确URL与ERR_ABORTED分类，不忽略其他失败。专属浏览器/预览已关闭，端口4228不再监听。这不关闭历史一次hydration告警、整站性能门或本批新发现的全站表格字号审计门。全局规则已定位但只有新三交互作局部修复，没有把旧表格一概声称已响应字号。

来源230份、primary核查锁46文件和旧视频33正式文件重哈希；四Lab的9764旧Git索引记录检查，120根文件精确、4README只追加；5旧正文入口只追加、注册器只加3组件、旧目录条目原样。未重哈希忽略的模型权重，也未修改它们。无新代理、权重下载、模型、训练、GPU、云费、动态媒体或试听。

下一步按adoption-next.md先处理全站表格字号继承，再进入Seed3D/DepthAnything3必要原文，继续全部家族、17方向完整审校、Datawhale含Notebook/练习对账、许可/性能与公开终验。此局部验收不是家族完成或完整首版验收，不能标Goal complete。
'''
with (R/'research/reading/seed-audio-formal-v1.md').open('x',encoding='utf8',newline='\n') as f:f.write(text)
print('Wrote measured formal acceptance narrative.')
