from pathlib import Path
import argparse,hashlib,json,socket
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/research-records-formal-v1'
p=argparse.ArgumentParser()
p.add_argument('--preview-session',type=int,required=True)
p.add_argument('--browser-close-chunk',required=True)
p.add_argument('--preview-close-chunk',required=True)
p.add_argument('--build-terminal-chunk',required=True)
args=p.parse_args()
notes={
 'course-desktop.png':'首版正文标题、先修、段落和两侧导航清楚；首节依赖关系可顺着阅读。',
 'desktop-integrity-unchanged-internal_only.png':'原包内检查通过，独立摘要标为未采用；完整64位值可读。',
 'desktop-integrity-changed_file-prior_anchor.png':'只改文件显示原字节拒绝，两个清单摘要仍相同，解释没有误写为清单改变。',
 'desktop-integrity-changed_file_and_manifest-internal_only.png':'文件和清单同时改变后内部通过，未采用独立摘要，限制解释清楚。',
 'desktop-integrity-changed_file_and_manifest-prior_anchor.png':'同改情形采用原锚点后拒绝，原错误与两份不同摘要并列。',
 'desktop-resources-unknown_end.png':'六行统一时间轴，C在150处空心及未知文字，GPU-A至少480；此版已知情形的无障碍描述问题另存并修。',
 'desktop-resources-authored_confirmed_end_170.png':'C可见终点170、GPU-A520、并集250，对比前图刻度不变；旧desc不准确的发现保留。',
 'desktop-resource-values.png':'三个设备类别和四种时间量分开；六行表保留失败，未开始计划另列。',
 'mobile-reading-settings.png':'390px22px正文与设置面板清楚，没有整页横溢。',
 'search-body.png':'正文查询命中1706的7.2，结果路径和标题对应。',
 'lab-desktop-top.png':'Lab标题、七节目录与下载说明清楚；原件与资源假设分开介绍。',
 'lab-mobile-top.png':'390px标题和首节自然换行，下载与环境说明可读。',
 'lab-mobile-command.png':'两段长命令局部横滚，摘要占位替换说明明确；正文没有挤出视口。',
 'mobile390-integrity.png':'两选择框纵向排列，结果与摘要卡片换行，长正文可继续纵滚。',
 'mobile390-resources.png':'资源选择和横滚提示可见，时间线局部横滚，类型累计在下方。',
 'mobile390-file-identities.png':'展开后实际文件和清单的字节数/摘要都完整换行。',
 'mobile320-dark-refusal.png':'暗色拒绝文字及原错误可读，解释与摘要都在窄列内。',
 'mobile320-dark-manifest-identities.png':'两份64位摘要完整换行；未采用/采用说明、复位与完整记录入口清楚。',
 'mobile320-dark-resource-totals.png':'CPU/GPU-A/GPU-B纵向显示，520与其他量不混算，四时间量分开。',
 'mobile320-dark-timeline-end.png':'键盘滚到时间线右端，150后未知、160及240标记可见，焦点框清楚。',
 'mobile320-table-end.png':'末列完整显示六行结束依据，包括结束未知确认到150；未开始计划单列。',
 'mobile320-formula-scroll.png':'设备秒推导在局部公式区横滚，有焦点框；上下文正常换行。',
 'course-desktop-v2.png':'最终生产版本正文与导航保持，结构复核35公式/六答案；仅SVG描述修正。',
 'aria-v2-known-desktop.png':'最终已知情形图的170终点和520数值保持；相应可访问描述已由实际快照核对。',
 'aria-v2-unknown-mobile.png':'最终320px未知情形仍保留横滚提示、区间和未知语义；窄列边界正常。'
}
paths=sorted((ROOT/'output/playwright/records1706-formal').glob('*.png'))
assert set(p.name for p in paths)==set(notes)
images=[
    {'path':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'observation':notes[p.name]} for p in paths]
visual={'all_images_actually_viewed':True,'method':'view_image pixels; first 22 in eight small batches, final three after targeted production repair verification',
        'scope':'25 local-production screenshots, 1440/390/320px; two builds differ only in SVG desc; not all-device or public-site acceptance','images':images}
with (OUT/'visual-review.json').open('x',encoding='utf-8') as f:json.dump(visual,f,ensure_ascii=False,indent=2);f.write('\n')
with socket.socket() as s:s.settimeout(2);code=s.connect_ex(('127.0.0.1',4195));assert code!=0
runtime={'browser_closed':True,'browser_name':'records1706formal','browser_close_tool_chunk':args.browser_close_chunk,
         'preview_4195_closed':True,'port_connect_ex_after_close':code,'preview_session':args.preview_session,
         'preview_close_chunk':args.preview_close_chunk,'preview_exit_code_after_intentional_ctrl_c':1,
         'first_browser_close_chunk':'293839','first_preview_close_chunks':['105152','06a56d'],
         'first_build_terminal_chunk':'fd672b','final_build_terminal_chunk':args.build_terminal_chunk,
         'first_search_navigation_terminal_chunk':'26644e','first_download_surface_finish_terminal_chunk':'829730',
         'pending_handles':[],'scope':'only this batch dedicated browser and preview; other sessions untouched'}
with (OUT/'runtime-closed.json').open('x',encoding='utf-8') as f:json.dump(runtime,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'screenshots_viewed':len(images),'port_4195_closed':True,'pending_handles':0}))
