from pathlib import Path
import hashlib, json

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
N = D.name
s = json.loads((D/'final-evidence.json').read_bytes())
assert s['local_functional_acceptance']

def rec(p):
    b = p.read_bytes()
    return {'path': p.relative_to(R).as_posix(), 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}

text = '''# Seed空间：四正式页、两个交互及完整增量实验设计

2026-10-27。父提交b360a956。Goal继续active；本记录是本批局部验收，不是家族或全书完成声明。

## 实际采用和教学处理

本批复用seed-spatial-primary-v1的三个固定报告74页、博客/项目资料，以及seed-spatial-code-v1固定DA3提交3d835ec1a5802d64a8b8b15f817a1ab54809bfe4的实际采用源码。后者34文件中29全文、5部分，别名去重后33份内容9255行。未重新领取原文通读、Datawhale、音频试听或动态媒体观看信用。

| 正式页 | 原创教学处理 | 保留的证据边界 |
| --- | --- | --- |
| models/seed-spatial | 从椅子照片解释物体生成、场景重建、相机、遮挡和未知背面，连接Seed空间分支与Hunyuan既有Lab | 单张图不能决定不可见结构；外形、材质、部件和可动性分别评价 |
| papers/seed3d-1 | 从“先找到外壳”到TSDF/VecSet、rectified flow、多视图、PBR与UV，说明生成分工 | 带星号GT多视图行不是端到端成绩；0.2536 ULIP-I不是成功率 |
| papers/seed3d-2 | 从粗形重编码到细节先验、统一PBR、部件与关节；用柜门说明运动约束 | training-free局部流程仍调用已训练模型；运动合理性不等于物理安全 |
| papers/depth-anything-3 | 从同一把椅子的两张照片建立内参、深度、射线、坐标变换；再讲尺度、共享对齐、点云与相机评价 | Z深度不等于射线距离；论文与固定源码的注意力阶段、QL和输出尺寸差异不直接推出训练模型错误 |

四页共46节、24个可展开自检答案、10个严格公式。七个既有正文入口和两个Lab README只追加链接与说明；旧412条目录记录保持，新总量409篇正文加7导航。

## 两个原创交互

SpatialCameraLab用可编辑内参、像素和深度建立相机点；默认Z=2、射线距离=3。可切换camera-to-world/world-to-camera矩阵约定、平移和偏航，并显式比较错误地把单位射线乘Z的结果。像素图与剖面图配合可横滚矩阵，中文说明先解释量的意义。

SpatialEvaluationLab使用固定9点玩具真值，分别展示缺面、额外点、非有限点与空输入；同一次相似变换联合对齐，阈值严格小于，失败不会被静默移出分母。AUC交互把旋转/平移角的最大值、整度直方图、右端点落箱和连续面积分开。几何来自原创数值示例，不是任何模型实测。

跨页跳第二组件的偏移已在生产检查中发现并修复：两SFC在DA3页面内直接导入，theme/index.js恢复父提交字节。没有修改共享书签、强制滚动或添加等待计时器。完整失败过程见failures-and-amendments.md，最终两个生产锚点见browser-reader-v3.json。

## 独立CPU附件与实验设计

labs/155-doorway-world/seed-spatial-v1为原创标准库包。18组有限机制检查采用498个既有选定数值，并增加相机、重建、AUC和无效输入契约。90个相机约定、45个重建、12个AUC算例由独立Python与前端JS相互核对，共147个。它们不是完整基准复现。

13种篡改控制检查缺失、多余、损坏、错误数值/计数/类型、NaN、溢出、重复键与来源身份；禁止覆盖既有输出并拒绝Python -O。控制检查v2之后只修订设计，相关校验器和数值产物不变。最终v4仍重新运行并更新来源清单，ZIP隔离解压后从源文件再跑。

DESIGN.md把Lab154/155既有契约接成B1透视深度/射线、B2同预算表面细化、B3两止点状态部件运动三条路径，列明数据分割、模型/损失、训练更新、失败分母、独立指标、检查点恢复和CPU/1/2/4/8卡安排。B3明确提供两张真实机械止点状态图，比单图或生成视频先验更强；A-only对照保留范围不可辨识。多卡标量梯度算例仅核预算与归一化，没有执行DDP训练。新B/C/D入口未实现，没有模型、权重、GPU、训练曲线、硬件成本或云费用。

## 本地验证与保全

483个Node测试通过，其中8个为新几何测试；最终build-v2通过。全新最终浏览器会话检查32种正文布局（四宽度×明暗×四页）、16种组件布局，阅读字号22px、组件表格19.8px；24答案、4收藏/进度恢复、4搜索、9跨链、2跨页锚点、原生键盘范围输入和横向表格、代码复制及真实附件下载通过。82项文字对比度全部达到4.5，最终控制台无错误/告警，无未解释请求失败。

最终附件17成员，浏览器下载、HTTP200响应、项目附件和构建静态文件字节一致；成员清单16条逐项hash核验。完整SHA与截图实际查看范围在final-evidence.json、visual-review.json。自动生成截图不等于实际看图；早期重叠截图轮明确排除。

重验199个原文来源/派生记录和39个源码/连接器记录，旧表格字号41、声音37、空间原文58、空间源码30个未改锁定文件。旧Lab6381条索引记录保全；45根文件中43精确一致、两README仅追加。忽略的权重未重hash，不宣称检查它们。维护只修改Seed对象，其他家族字节和全部旧checkpoint保留。

## 尚未关闭

三报告/固定源码中的原始差异继续按台账保留未知。旧一次未复现hydration告警原因、整书大chunk性能门、其他家族/17方向/Datawhale和最终发布验收继续。这里的页面、有限算术及设计验收不能证明真实模型质量或全站所有分支。仓库继续私有备份，Pages未上线。
'''
with (R/f'research/reading/{N}.md').open('x', encoding='utf8', newline='\n') as f:
    f.write(text)
sources = []
for name in ['seed-spatial-primary-v1', 'seed-spatial-code-v1']:
    sources.append(rec(R/f'research/manifests/{name}.json'))
manifest = {'date': s['date'], 'parent_commit': s['parent_commit'],
    'scope': 'Formal adoption of previous fixed reading, original interactions and independent companion; no new upstream full reading.',
    'adopted_manifests': sources, 'source_identity_file': rec(R/'labs/155-doorway-world/seed-spatial-v1/source-identities.json'),
    'formal_pages': [rec(R/x['file']) for x in json.loads((D/'content-check-v2.json').read_bytes())['pages']],
    'companion_package': rec(R/'docs/public/labs/seed-spatial/seed-spatial-v1.zip'),
    'framework_reference': {'url': 'https://vitepress.dev/guide/using-vue#importing-components',
        'read_scope': 'Markdown script setup and page-specific component import section only',
        'documentation_version_observed': '2.0.0-alpha.21', 'project_version': '2.0.0-alpha.16',
        'new_full_document_reading_credit': 0, 'project_compatibility': 'build-v2 and final production browser checks'},
    'new_paper_reading_credit': 0, 'new_Datawhale_reading_credit': 0, 'source_snapshots_committed': False}
with (R/f'research/manifests/{N}.json').open('x', encoding='utf8', newline='\n') as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)
    f.write('\n')
print('Wrote scoped formal adoption record and identity manifest.')
