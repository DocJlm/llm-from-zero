from pathlib import Path
import hashlib,json,socket
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/research-records-formal-v1'
component=ROOT/'docs/.vitepress/theme/components/ResearchRecordsLab.vue'
before=component.read_bytes();text=before.decode('utf-8')
old='<desc :id="uid+\'-chart-desc\'">横轴为同一作者时间轴的秒。条长表示区间历时，不表示设备数量或利用率。C的空心末端表示最后确认位置，之后仍未知；尚未开始的计划另列。</desc>'
new='<desc :id="uid+\'-chart-desc\'">横轴为同一作者时间轴的秒。条长表示区间历时，不表示设备数量或利用率。{{resource===\'unknown_end\'?\'C的空心末端表示最后确认到150秒，之后仍未知。\':\'作者另设C在170秒释放，末端为已知结束标记；这不是新测量。\'}}尚未开始的计划另列。</desc>'
assert text.count(old)==1
with (OUT/'component-before-aria-fix.vue').open('xb') as f:f.write(before)
after=text.replace(old,new).encode('utf-8');component.write_bytes(after)
record={'finding':'The known-end resource state retained the unknown-end SVG description; numerical/chart/visible states passed but accessible description was inaccurate.',
        'evidence':'output/playwright/records1706-formal/widgets.json',
        'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':hashlib.sha256(after).hexdigest(),
        'only_changed_string':{'before':old,'after':new},'visual_markup_style_data_logic_unchanged':True,
        'first_browser_close_chunk':'293839','first_preview_close_chunks':['105152','06a56d'],
        'first_build_terminal_chunk':'fd672b'}
with socket.socket() as s:s.settimeout(2);assert s.connect_ex(('127.0.0.1',4195))!=0
with (OUT/'aria-repair.json').open('x',encoding='utf-8') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.write('\n')
runner=(ROOT/'research/run-research-records-build-v1.py').read_text(encoding='utf-8').replace('research-records-build-v1','research-records-build-v2')
with (ROOT/'research/run-research-records-build-v2.py').open('x',encoding='utf-8') as f:f.write(runner)
browser=ROOT/'output/playwright/records1706-formal'
for name in ['init','finish']:
    s=(browser/(name+'.js')).read_text(encoding='utf-8')
    if name=='init':s=s.replace('course-desktop.png','course-desktop-v2.png')
    with (browser/(name+'-v2.js')).open('x',encoding='utf-8') as f:f.write(s)
print(json.dumps({'only_svg_desc_changed':True,'original_source_retained':True,'port_4195_closed':True,'new_build_output':'research/research-records-build-v2'}))
