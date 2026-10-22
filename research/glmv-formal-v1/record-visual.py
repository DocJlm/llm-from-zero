"""Record the specific PNGs actually opened with view_image and visually inspected."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent
names=["model-heading","model-evidence","model-390-evidence","model-320-dark","model-answers","model-320-table-right","paper-heading","paper-formula","paper-answers","paper-evidence","paper-390-evidence","paper-320-dark","pool-default","pool-invalid","pool-390-k8","pool-320-dark","pool-zero-320","curriculum-domains","curriculum-ema-order","curriculum-390-cap","curriculum-320-empty","lab-download-desktop","lab-download-390","pool-v2-desktop","pool-v2-390-histogram","pool-v2-320-metrics","pool-v2-320-zero","paper-font-large-390","search-glmv","search-curriculum","search-landing","search-lab-v2","search-model-v2","curriculum-v3-320-ema","model-v3-320-table-right","reading-library","font-final-model","font-final-paper","font-final-lab","font-final-library","font-final-home","font-final-previous"]
assert len(names)==len(set(names))==42
assert set(names)=={p.stem for p in (R/'output/playwright/glmv-formal').glob('*.png')}
rows=[]
for name in names:
 p=R/'output/playwright/glmv-formal'/f'{name}.png';raw=p.read_bytes()
 observation='原PNG实际查看：该视口字形、层级、公式/数字/控件可读；非整页所有位置或所有设备结论。'
 if name=='pool-390-k8':observation='发现初版概率标签换行使柱底错位；保留修复前图，v2统一高度和最小宽后复查。'
 elif name=='model-320-table-right':observation='首次右滚图抓到视口切换中的侧栏残影，不能当最终外观；保留原图，以model-v3-320-table-right稳定图替代。'
 elif name.startswith('pool-v2'):observation='修复后实际查看；直方图柱底对齐，窄屏数值单列且没有数字拆行；横滚容器边缘部分列裁切是预期。'
 elif name=='model-v3-320-table-right':observation='稳定深色320px右滚图；右侧内容可读，左侧列暂离视口为表内横滚预期，无原侧栏残影。'
 elif name.startswith('font-final'):observation='取消强制字体预加载后实际查看；字体、正文层级、公式/控件外观保持可读，与相同CSS资产证据相符。'
 rows.append({'path':p.relative_to(R).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'actually_viewed':True,'observation':observation})
(O/'visual-review.json').write_bytes((json.dumps(rows,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'actually_viewed':len(rows)}))
