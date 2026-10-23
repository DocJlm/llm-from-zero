"""Archive only this batch's generated captures; no upstream or unknown files."""
from pathlib import Path
import hashlib,json,shutil,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
O=(R/'output/playwright/maxproof-formal').resolve();B=D/'browser-v1/playwright'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def save(name,value):(D/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
assert O.is_relative_to(R.resolve()) and not B.exists();B.mkdir()
viewed={
 'paper-probability-320-top.png':'浅色320：五个控制及混合状态换行清楚。',
 'paper-probability-320-bottom.png':'浅色320：误接收、正确接收和说明可读。',
 'paper-selection-320-candidate-b.png':'浅色320：错误乘法与精确检查提示可辨。',
 'paper-selection-320-bottom.png':'浅色320：最终选择、有效数和独立性说明可读。',
 'paper-font22-320.png':'22px320：段落重排正常。',
 'lab-probability-390-top-v2.png':'深色390：控制、标签和状态分区清楚。',
 'lab-selection-390-bottom-v2.png':'未捕获完整结果区，下方大面积空白；不作结果区视觉验收，另补v3。',
 'lab-font22-320.png':'22px320：长公式限于自身横向滚动，段落未越界。',
 'search-section.png':'共同盲点精确章节排名1，搜索结果文字可读。',
 'lab-selection-390-candidate-b-v2.png':'深色390：B错误步骤及C仅代一点的限制清楚。',
 'lab-selection-wide-v2.png':'桌面：候选、评分、揭示开关、结果和限制均可读。',
 'lab-probability-390-bottom-v2.png':'深色390：概率与预期数量、独立假设、重置按钮可读。',
 'lab-selection-390-top-v2.png':'深色390：候选池、聚合、选择、修补与括号控制换行正常。',
 'paper-probability-wide.png':'桌面：双栏控制、概率结果与接续奖励公式清楚。',
 'paper-selection-320-top.png':'浅色320：命题及控制自然换行。',
 'lab-selection-390-results-v3.png':'深色390定点补拍：结果B/2/否、两种有效结构、边界和恢复按钮完整。',
}
rows=[]
for p in sorted(O.glob('*.png')):
 assert p.resolve().parent==O
 q=B/p.name;original=sha(p);shutil.move(str(p),str(q));assert sha(q)==original
 rows.append({**rec(q),'original_capture_path':p.relative_to(R).as_posix(),'actually_viewed':p.name in viewed,'observation':viewed.get(p.name,'归档但未逐图实看，不计视觉审阅。'),'accepted_visual_evidence':p.name in viewed and p.name!='lab-selection-390-bottom-v2.png','pixels_modified':False})
assert set(viewed)<=set(p['original_capture_path'].split('/')[-1] for p in rows)
chrome=json.loads((D/'screenshots-01.json').read_bytes())
for r in chrome:
 assert sha(R/r['path'])==r['sha256'];r.update({'actually_viewed':True,'accepted_visual_evidence':r['name'] in ['paper-probability-wide','paper-selection-wide']})
visual={'passed':True,'retained_png':len(rows)+len(chrome),'actually_viewed':len(viewed)+len(chrome),'accepted_viewed':sum(x['accepted_visual_evidence'] for x in rows+chrome),'unviewed_retained':sum(not x['actually_viewed'] for x in rows),'files':chrome+rows,'capture_limits':['Two Chrome node captures diagnostic only; initial header occluded.','One mobile bottom-v2 capture missed results; v3 explicitly located metrics, waited for geometry and paint.','Search v2 reused three screenshot filenames, so retained search PNGs are final v2; original failed script/log retained, original search PNG bytes not separately retained.','Chrome stalled mobile capture returned no image and gets no visual credit.']}
save('visual-review.json',visual)
p=O/'download-proof-population-v1.zip';original=R/'research/proof-population-online-v1/lab144-online-v1.zip';assert p.read_bytes()==original.read_bytes()
with zipfile.ZipFile(p) as z:assert len(z.namelist())==121
q=R/'tmp/maxproof-formal-download/download-proof-population-v1.zip';assert q.resolve().is_relative_to(R.resolve()) and not q.exists();q.parent.mkdir(parents=True,exist_ok=True)
download={'passed':True,**rec(p),'members':121,'same_as_original_package':True,'same_as_public_asset':p.read_bytes()==(R/'docs/public/labs/144-proof-population/proof-population-v1.zip').read_bytes(),'local_archive':q.relative_to(R).as_posix(),'committed_reference':original.relative_to(R).as_posix()};shutil.move(str(p),str(q));assert sha(q)==download['sha256'];save('download-check.json',download)
assert not list(O.iterdir())
source=[]
for number,observation in [(8,'原图std带平方根；CISPO权重截断停止梯度；报告奖励0至7。'),(12,'复合奖励为0.7错误匹配加0.3类别判断。'),(19,'表2：IMO2025为27到35，USAMO2026为26到36；训练与搜索对照不同。'),(20,'USAMO P2池内oracle6而自选2；差4，不等于候选池无解。')]:
 p=R/f'.references/maxproof-primary-v1/paper/rendered/page-{number:02d}.png';source.append({**rec(p),'page':number,'observation':observation,'new_reading_credit':False})
save('source-recheck.json',{'scope':'Reread four already-read original cached PNG pages; no new report or Datawhale credit','pages':source,'new_upstream_downloads':0})
print({'passed':True,'retained_png':visual['retained_png'],'viewed':visual['actually_viewed'],'accepted_visual':visual['accepted_viewed'],'download_sha256':download['sha256']})
