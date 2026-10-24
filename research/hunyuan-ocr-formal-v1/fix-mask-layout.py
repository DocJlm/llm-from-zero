from pathlib import Path
import json,hashlib,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
p=R/'docs/.vitepress/theme/components/OcrDraftRoundLab.vue';before=D/'before-mask-fix'/p.relative_to(R);before.parent.mkdir(parents=True,exist_ok=True);assert not before.exists();shutil.copyfile(p,before)
s=p.read_text(encoding='utf8');assert s.count('</style>')==1
addition='.ocr-masks table{table-layout:fixed}.ocr-masks :is(th,td){min-width:0}\n'
p.write_text(s.replace('</style>',addition+'</style>'),encoding='utf8',newline='\n')
source=R/'output/playwright/hunyuan-ocr-formal/draft-masks-mobile-dark-v1.png';dest=D/'browser-v1/mask-mobile-before-fix.png';assert not dest.exists();shutil.copyfile(source,dest)
def rec(p):return {'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
result={'finding':'Expanded draft mask tables inherited global th/td min-width100px; two right columns were outside the mobile viewport','discovery':'Actual screenshot inspection, after default collapsed-layout matrix and numeric mask check passed','scope':'CSS only in OcrDraftRoundLab; table-layout fixed and cell min-width0','before':rec(before),'after':rec(p),'observed_before_image':rec(dest),'new_check_required':'Expanded tables at320/390/768/1365, light/dark, on both containing pages; all rows and column headers fit inside component and viewport; actual screenshots','original_test_gap':'Earlier width matrix only inspected collapsed widgets; it did not establish expanded table visibility'}
with (D/'mask-layout-fix.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(result)
