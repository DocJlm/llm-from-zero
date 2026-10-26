from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
changes=[]
for slug in ['models/seed-video','papers/seedance','papers/seedance-audio-video','papers/seedance-evaluation']:
    p=R/'docs/zh-cn'/f'{slug}.md';old=p.read_bytes();new=old.rstrip()+b'\n';assert old.rstrip()==new.rstrip()
    p.write_bytes(new);changes.append({'path':p.relative_to(R).as_posix(),'removed_EOF_bytes':len(old)-len(new),'substantive_content_unchanged':True})
script=D/'check-content.mjs';(D/'check-content-v1.mjs').write_bytes(script.read_bytes())
script.write_text(script.read_text('utf8').replace('content-check-v1.json','content-check-v2.json'),encoding='utf8',newline='\n')
viewed=[
 ('layout/models-seed-video-390-light.png','390px大字号标题和正文自然换行，阅读设置及收藏可见，无水平裁切。'),
 ('layout/papers-seedance-320-dark.png','320px深色控件纵向排列，帧数/尺寸/字节选择完整，文字和边界清楚。'),
 ('visual/seedance-390-light.png','实际画面展示比例推导后的解释和交互入口；未据此声称看到了下方账本。'),
 ('visual/seedance-audio-video-390-dark.png','大字号复选项换行正常，偏移滑块清楚，时间轴位于可横向滚动区域。'),
 ('visual/seedance-evaluation-1365-light.png','桌面均分3.40和100/20/20三条门槛条清楚；长原生选项受控件宽度截断，展开后可选且正文解释完整。'),
 ('visual/unknown-population-dark.png','深色未知分母警告与报告边际比例可读，没有把条件界冒充实测。'),
 ('visual/event-table-mobile-verified-dark.png','深色表格横向滚动后角色与判定可读，3/3时间与1/3身份/联合形成清楚对照。'),
 ('sidebar-390.png','移动侧栏和遮罩正常，长章节文字换行，页面没有水平撑开。')]
def rec(p):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
out={'passed':True,'generated_screenshots':48,'actually_viewed_count':len(viewed),'all_screenshots_manually_viewed':False,
 'actually_viewed':[{'file':rec(R/'output/playwright/seed-video-formal-v1'/p),'observation':o} for p,o in viewed],
 'misnamed_original_screenshot':{'path':'output/playwright/seed-video-formal-v1/visual/event-table-mobile-dark.png','actual_theme':'light','kept_unmodified':True,'replacement_dark':'visual/event-table-mobile-verified-dark.png'},
 'automated_contrast_cases':53,'EOF_only_edits_after_build':changes}
with (D/'visual-review.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print('Recorded eight actual visual inspections and EOF-only cleanup.')
