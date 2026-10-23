from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;O=R/'output/playwright/minimax-m2-formal/v1'
seen=set('''fifo-full-window.png prefix-dedup.png fifo-390.png prefix-390.png fifo-320.png prefix-320.png lab-article-top.png model-article-top.png paper-article-middle.png lab-article-middle.png paper-article-top.png paper-answers-390.png model-answers-390.png lab-answers-390.png fifo-1365-final-0.png prefix-1365-final-0.png fifo-320-final-0.png prefix-320-final-0.png fifo-320-final-1.png fifo-320-final-2.png prefix-320-final-1.png prefix-320-final-2.png code-1365-final-left.png code-390-final-left.png code-320-final-left.png code-320-final-right.png search-model.png search-section.png search-section-landing.png paper-font22-390.png reading-library.png table-390-left.png table-390-right.png table-320-left.png table-320-right.png lab-formula-390.png lab-formula-320.png table-390-left-stable.png lab-formula-390-right.png lab-formula-320-right.png'''.split())
assert len(seen)==40 and all((O/n).exists() for n in seen)
def note(n):
 if n=='table-390-left.png':return '实际查看到视口切换时残留的侧栏过渡覆盖；不作为最终稳定画面。table-390-left-stable.png补拍后正常。'
 if n in ['fifo-full-window.png','prefix-dedup.png']:return '原始组件整图顶部被固定导航覆盖；主体数值/任务状态或删行反例清楚。后续正常视口final图确认标题与布局。'
 if n.startswith('table-'):return '390/320表格左右端实际查看，所有样本/目标/系数/处理列可经局部横向滚动读到；稳定图无侧栏覆盖。'
 if n.startswith('lab-formula-'):return '实际查看CE世界/请求/词元分母公式；长式仅在自己的横向区域滚动，左右端合起来保留完整条件概率，不撑宽页面。'
 if n.startswith('code-'):return '实际查看代码左端及320右端；长命令在pre局部滚动、可复制，不将横向偏移误记成截断丢字。'
 if n.startswith('search-'):return '实际查看搜索标题/节名高亮及目标节落点；三层损失分母和解析导数公式排版清楚。四查询排名另由浏览器结果逐项记录。'
 if n=='paper-font22-390.png':return '实际查看390宽22px正文，中文自然换行，无页面横向溢出；浮动阅读进度仍在。'
 if n=='reading-library.png':return '实际查看三篇阅读记录与M2系列带读收藏；4000px重载恢复单独由reading结果证明，不把此后回顶后的库中百分比当恢复证据。'
 if '-answers-' in n:return '实际查看展开的末两题和相关专题/实验链接，移动文字正常换行；全部6答案展开由article结果记录。'
 if '-article-' in n:return '实际查看三页标题/正文、窗口公式或完整实验设计末节；层级和链接清楚，完整设计仍在实验正文。'
 if n.startswith('fifo-'):return '实际查看窗口/时长/第几次取样控件、首批比例与时钟、长短任务文字状态和取样顺序；移动端单列、深色模式对比可辨。'
 return '实际查看输入四样本、三种计算模式、五项损失账本和loss/梯度差；固定前缀复用不删除样本权重，320宽保留独立表格滚动。'
rows=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'actually_viewed':p.name in seen,'observation':note(p.name) if p.name in seen else '已生成留档，未在本轮逐像素查看；不计实际视觉审阅信用。'} for p in sorted(O.glob('*.png'))]
assert len(rows)==54
report={'generated':54,'actually_viewed':40,'generated_only':14,'scope':'Purposeful desktop/mobile/light/dark/code/table/formula/search/reading views;not claim everygenerated frame inspected.','initial_capture_artifacts_preserved':['fifo-full-window.png','prefix-dedup.png','table-390-left.png'],'stable_replacements_verified':True,'files':rows}
(D/'visual-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'generated':54,'viewed':40,'not_credited_as_viewed':14}))
