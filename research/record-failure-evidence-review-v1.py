from pathlib import Path
import hashlib,json,socket
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/failure-evidence-formal-v1'
notes={
    'course-desktop.png':'标题、先修、正文及左右导航完整，正文表格边界正常。',
    'desktop-archive-saved_check_path.png':'PPO四类证据分开，退出层级与有限结论明确，折叠与复位可见。',
    'desktop-archive-fixture_identity_blind.png':'DPO静态观察、内存身份解释、辨别检查与未支持结论对应；四原件入口。',
    'desktop-archive-control.png':'LoRA四旧行保留两个失败和两个通过，完整小数误差可见。',
    'desktop-intervals-wide_near_zero.png':'两区间跨零并超出等效阴影，两个未支持判断与原情形一致。',
    'desktop-intervals-small_positive_precise.png':'正侧两条窄区间均在阴影内，非零与等效两判断同时显示。',
    'desktop-intervals-negative_precise.png':'两区间在负侧且在等效范围外，方向说明和完整显示区间一致。',
    'mobile-reading-settings.png':'390px的22px正文与设置面板清楚，无整页横溢。',
    'search-body.png':'正文搜索唯一命中1705的2.3节，标题、路径与锚点对应。',
    'lab-desktop-top.png':'实验标题、先修、说明与下载链接可读，七节目录完整。',
    'lab-mobile-top.png':'390px实验标题和首节正常换行，下载说明完整。',
    'lab-mobile-command.png':'单行命令在局部滚动区，下面代码字段换行，正文未被推出视口。',
    'mobile390-archive.png':'历史案例纵向卡片，选择框及观察/解释可读；长内容继续纵滚。',
    'mobile390-intervals.png':'选择与数值分列正常；固定刻度图保留局部横滚，非整页缩小或隐藏溢出。',
    'mobile320-dark-identities.png':'暗色下路径与64位摘要按窄列换行，可沿纵向阅读全部来源。',
    'mobile320-dark-decisions.png':'负差情形两个判断、四位小数端点、方向说明和复位均在列内。',
    'mobile320-dark-chart-end.png':'图横滚至右端能查看+0.6刻度，有焦点框；负差原图位于左侧，下面文字数值仍可读。',
    'mobile320-table-end.png':'表横滚到末列，四个完整误差值可见，焦点框清晰。',
    'mobile320-formula-scroll.png':'显示公式局部横滚且有键盘焦点；周围推导正文正常换行。'
}
paths=sorted((ROOT/'output/playwright/failure1705-formal').glob('*.png'))
assert set(p.name for p in paths)==set(notes)
images=[{'path':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'observation':notes[p.name]} for p in paths]
with (OUT/'visual-review.json').open('x',encoding='utf-8') as f:
    json.dump({'all_images_actually_viewed':True,'method':'view_image pixels in seven small batches; automated geometry supplements visual review',
               'scope':'19 local-production screenshots, 1440/390/320px; not all-device or public-site acceptance','images':images},f,ensure_ascii=False,indent=2);f.write('\n')
with socket.socket() as s:
    s.settimeout(2);result=s.connect_ex(('127.0.0.1',4194));assert result!=0
runtime={'browser_closed':True,'browser_name':'failure1705formal','browser_close_tool_chunk':'4ecf0c',
         'preview_4194_closed':True,'port_connect_ex_after_close':result,'preview_session':71541,
         'preview_close_chunks':['4269a1','038dac'],'preview_exit_code_after_intentional_ctrl_c':1,
         'build_terminal_chunk':'6e020b','search_terminal_chunk':'1e983a','navigation_download_terminal_chunk':'2b6856',
         'pending_handles':[],'scope':'only this batch dedicated browser and preview; other user sessions not touched'}
with (OUT/'runtime-closed.json').open('x',encoding='utf-8') as f:json.dump(runtime,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'screenshots_viewed':len(images),'port_4194_closed':True,'pending_handles':0}))
