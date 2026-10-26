from pathlib import Path
import json,shutil
D=Path(__file__).resolve().parent;p=D/'browser-visual.js';shutil.copyfile(p,D/'browser-visual-source-v1.js')
text=p.read_text('utf-8')
text=text.replace("for(const slug of ['papers/cola','models/seed-continuous']){","for(const slug of ['papers/cola','models/seed-continuous']){\n  await page.setViewportSize({width:320,height:900});")
text=text.replace('${name}-${width}','${name}-v2-${width}').replace('-evidence-${width}','-evidence-v2-${width}')
p.write_text(text,encoding='utf-8',newline='\n')
with (D/'visual-check-repair.json').open('x',encoding='utf-8',newline='\n') as f:json.dump({
 'failure':'v1 checked the second page table at1365 after the prior evidence screenshot changed viewport, but asserted320',
 'diagnostic':'browser-table-diagnostic-v1.json confirms document320 and two actual scroll ranges129/29',
 'repair':'reset320 within each page loop; preserve v1 source/log and use v2 screenshot names',
 'product_change':False},f,ensure_ascii=False,indent=2);f.write('\n')
print('Reset viewport for each table page; v1 artifacts retained.')
