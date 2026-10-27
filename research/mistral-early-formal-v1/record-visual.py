from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;O=R/'output/playwright/mistral-early-formal-v1'
# Only images actually opened with view_image in this turn are listed.
viewed={
 'visual/window-320-light.png':('light','320px、22px正文：滑块与题头换行清楚，控件没有出页。'),
 'visual/router-1365-dark.png':('dark','桌面双列logit控件和结果块对比清晰，阅读侧栏与正文保持分区。'),
 'details/cache-table-390-light.png':('light','缓存绝对位置12至15可读；右列在有边界的横滚容器内，正文没有横向溢出。'),
 'details/expert-table-390-light.png':('light','门权0.7311/0.2689与二维输出可读；第四列位于横滚区域。'),
 'visual/window-error-390.png':('dark','历史多一格的错误对照为棕色说明块，与正确状态分开，复位按钮可见。'),
 'layout-final/labs-label-window-320-dark.png':('dark','窄屏实验标题、先修链接、正文与阅读工具可读，长标题自然换行。'),
 'details/timeline-320-light.png':('light','四列16位置完整可见，直接/间接/范围外文字和依据标记可辨，无被遮住的格子。'),
 'details/timeline-1365-dark.png':('dark','桌面时间位置与状态块完整显示，绿色直接区、棕色间接区和灰色范围外有文字说明。'),
 'details/repetition-390-dark.png':('light','实际是浅色：导航后主题恢复，文件名dark不代表截图实际主题；表格的否/是/是可读，不能将此额外截图计为暗色检查。'),
 'visual/router-error-390.png':('dark','错误质量0.865和错误输出与归一说明可读；下方重复口径选择控件清晰。')}
files=[]
for name,(theme,note) in viewed.items():
 p=O/name;b=p.read_bytes();files.append({'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'actual_theme':theme,'observation':note})
assert len({x['sha256'] for x in files})==10
with (D/'visual-review.json').open('x',encoding='utf8') as f:json.dump({'passed':True,'actual_original_images_viewed':10,'files':files,'note':'Programmatic 48 layout combinations and 120 contrast cases are recorded separately; image creation is not counted as viewing.'},f,ensure_ascii=False,indent=2);f.write('\n')
# Preserve the four snapshots actually read for DOM/locator grounding.
snapshots={
 'model':'.playwright-cli/page-2026-10-27T05-02-35-165Z.yml',
 'window':'.playwright-cli/page-2026-10-27T05-03-01-514Z.yml',
 'router':'.playwright-cli/page-2026-10-27T05-03-21-523Z.yml',
 'lab':'.playwright-cli/page-2026-10-27T05-03-43-661Z.yml'}
(D/'snapshots').mkdir()
for name,rel in snapshots.items():
 with (D/'snapshots'/(name+'.yml')).open('xb') as f:f.write((R/rel).read_bytes())
print(json.dumps({'passed':True,'viewed':10,'snapshots_preserved':4}))
