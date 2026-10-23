from pathlib import Path
import json,hashlib,shutil,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;O=(R/'output/playwright/hunyuan-large-formal').resolve();B=D/'browser-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def record(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def write(name,x):
 with (D/name).open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
assert O.is_relative_to(R.resolve()) and not B.exists();B.mkdir()
viewed={
'model-route-wide-v1.png':'桌面：控制、八位置分配、负载与前缀说明完整；下接KV公式。',
'model-cache-wide-v1.png':'桌面：来源映射、三个缓存口径、单位与学习率公式可读。',
'model-route-top-320-v1.png':'320浅色：标题/原创建模说明/五控制自然换行，选项可辨。',
'model-route-results-320-v1.png':'320浅色：四专家负载、0前缀差异与轮选限制可读。',
'model-cache-top-320-v1.png':'320浅色：缓存控制和分组标签可读。',
'model-cache-results-320-v1.png':'320浅色：128/256/512KiB及不同基线/长度外推限制可读。',
'paper-route-results-390-v1.png':'390深色：接受/重派与前缀因果说明、按钮可读。',
'paper-cache-results-390-v1.png':'390深色：三种字节口径与只算缓存的限制可读。',
'lab-route-top-320-v1.png':'320深色：路由控制未裁切，无横向越界。',
'lab-cache-results-320-v1.png':'320深色：估算值、基线和小模型长度限制可读。',
'unsafe-alias-320-v1.png':'320深色：逐层归一化下明确不能保证合并，三层比例正确显示。',
'batch-future-320-v1.png':'320深色：整批预留导致前缀2处变化，算例限定和按钮完整。',
'lab-font22-320-v1.png':'22px/320：实验问题与段落重排，无横向越界。',
'model-font22-320-v1.png':'22px/320：专家引入与参数说明可读。',
'paper-font22-390-v1.png':'22px/390：原始来源/最终数值/物理存储三个命题可读。',
'search-section-v1.png':'搜索0.31命题定位到带读明确章节，首位结果可辨。',
'reading-library-v1.png':'阅读入口与收藏列表可见；三项收藏还由DOM独立核对。'}
rows=[]
for p in sorted(O.glob('*.png')):
 q=B/p.name;shutil.copyfile(p,q);assert sha(p)==sha(q);rows.append({**record(q),'original_capture_path':p.relative_to(R).as_posix(),'actually_viewed':p.name in viewed,'observation':viewed.get(p.name,'已保留，未逐图人工查看；不计视觉审阅。'),'pixels_modified':False})
assert len(rows)==31 and set(viewed)<=set(p.name for p in O.glob('*.png'))
write('visual-review.json',{'passed':True,'retained_png':len(rows),'actually_viewed':len(viewed),'unviewed_retained':len(rows)-len(viewed),'files':rows,'source_pages_rechecked_separately':'source-recheck.json'})
p=O/'expert-cache-download-v1.zip';original=R/'research/expert-cache-lab-v1/lab145-expert-cache-v1.zip';assert p.read_bytes()==original.read_bytes()==(R/'docs/public/labs/145-expert-cache/expert-cache-v1.zip').read_bytes()
with zipfile.ZipFile(p) as z:assert len(z.namelist())==62
write('download-check.json',{'passed':True,**record(p),'members':62,'same_as_original_and_public_asset':True,'browser_report':'pw-download-v1.json'})
audit=json.loads((D/'pw-final-v1.json').read_bytes())['audit'];assert not audit['errors'] and not audit['console'] and len(audit['failedRequests'])==1
req=audit['failedRequests'][0];assert req['url'].endswith('/expert-cache-v1.zip') and req['failure']['errorText']=='net::ERR_ABORTED'
write('browser-harness-notes.json',{'passed':True,'inline_run_code_parse_failures':2,'inline_failure_evidence':['pw-start.log','pw-controls-v1.log'],'same_source_filename_invocation_succeeded':True,'getByLabel_exact_timeout':'Wrapped label matching did not locate control; role combobox with observed accessible name succeeded; original script/log retained','final_full_DOM_reference_check':'pw-controls-v3.json','application_code_changed_due_to_harness':False,'request_abort_classification':'One navigation request became a successful download; download.failure null and exact ZIP SHA verified','app_page_errors':0,'console_warnings_errors':0,'missing_image_view_request':'One mistyped view path returned file-not-found; corrected path was viewed; no image credit for failed request'})
print({'passed':True,'screenshots':31,'viewed':17,'download_bytes':p.stat().st_size,'members':62})
