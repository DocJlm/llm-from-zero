from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;P=R/'output/playwright/seed-2x-formal-v1'
viewed=[
('models-seed-2x-agents-320-dark.png','320px暗色：三列按钮与三项分母可读，没有文档横向溢出；文章22px，控件保持自己的UI字号。'),
('papers-seed-2x-evidence-320-dark.png','320px暗色：四项任务改为两列排布，70%门槛、26/40、61.25%与2/4一致。'),
('widget-repeat-1365-light.png','桌面浅色：甲两行成功，6/9与两项2/3一致，边框和文字均可区分状态。'),
('widget-rubric-1365-dark.png','桌面暗色：四列任务账本与三统计项完整，95%任务在70%门槛下达标。'),
('intro-models-seed-2x-agents-390-light.png','移动浅色：标题自然折行，先修、收藏、阅读设置与首节清晰。'),
('intro-papers-seed-2x-evidence-390-dark.png','移动暗色：标题和阅读范围完整，链接与背景可辨。'),
('formula-models-1-320-dark.png','320px长公式左端：尝试率的两重求和/分母可见；后续表达式由公式容器横滚取得。'),
('formula-models-1-right.png','同一长公式右端：全成功率表达式可见；文档本身未横向溢出。'),
('table-papers-1-left.png','390px五行证据表：三列自动换行，Err:502保留；实际无需横滚，没有不存在的右端截图。')]
all_files=sorted(P.glob('*.png'));assert len(all_files)==44
rows=[]
for file,note in viewed:
    p=P/file;assert p.is_file();rows.append({'file':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'observation':note})
out={'passed':True,'generated_screenshots':44,'viewed_count':9,'viewed_files':rows,
     'limits':'Only listed nine files manually viewed; remaining captures support mechanical checks, not claimed visual inspection.',
     'viewer_missing_optional_file':'Attempted table-papers-1-right.png does not exist because all tables wrap without scrolling; left evidence and DOM metrics used.'}
with (D/'visual-review.json').open('x',encoding='utf8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print({'generated':44,'viewed':9})
