from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;S=R/'output/playwright/seed-oss-formal'
viewed=['widget-shape-390-light.png','widget-shape-1365-light.png','widget-budget-390-light.png','widget-budget-1365-dark.png',
 'widget-recovery-390-light.png','widget-recovery-1365-dark.png','intro-models-seed-oss-390-light.png','intro-papers-seed-oss-1365-light.png',
 'labs-two-counter-320-dark.png','papers-seed-oss-320-light.png','intro-labs-two-counter-390-dark.png','search.png',
 'clean-budget-1365-dark.png','clean-budget-390-dark.png','clean-recovery-1365-light.png','clean-shape-390-dark.png',
 'formula-models-0-320-dark.png','formula-papers-0-320-dark.png','formula-papers-1-320-dark.png']
allshots=sorted(S.glob('*.png'));assert len(allshots)==64 and len(viewed)==19
rows=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'actually_viewed':p.name in viewed} for p in allshots]
assert sum(x['actually_viewed'] for x in rows)==19
out={'captured':64,'actually_viewed':19,'viewed_filenames':viewed,'screenshots':rows,
 'observations':['320px/22px正文与320–1365自动布局无整页横溢；中文标题、字段及来源标签可读，18答案通过展开检查。',
 '原1365px预算控件整块截图拼接夹入固定导航；额外12份clean裁图仅在截图期间隐藏VPNav，保留全部原截图与真实视口图，没有修改站点CSS或图片像素。',
 '三个320px/22px深色长公式均滚至最右，末段128GiB、2h、36151104512可见；长公式有界横向滚动，不宣称一屏完整显示。',
 '现有浮动阅读进度仍在截图右边；原移动阅读界面和导航按现状保留。',
 '脚本事件的生成/预填/强制文字与不同边框并用，不只依赖颜色；真实0/16与恢复529/790/146清楚分开。'],
 'not_claimed':'64 screenshots are captured evidence, only the listed19 were actually visually inspected.'}
(D/'visual-review.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print({'captured':64,'actually_viewed':19})
