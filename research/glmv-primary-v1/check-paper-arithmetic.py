"""Manual transcription of Table 2 two columns and Figure 6, checked against PDF."""
from decimal import Decimal as D
import json
from pathlib import Path

raw='''MMBenchEN,85.8,88.0
MMBenchCN,84.7,86.7
MMStar,72.9,70.8
BLINK,65.1,58.0
MUIRBench,74.7,62.9
HallusionBench,63.2,56.8
ZeroBench,19.2,19.5
GeoBench,76,74.3
MMMU,68,70.2
MMMUPro,57.1,51.1
MathVista,80.7,74.8
MathVision,54.4,38.1
MathVerse,68.4,47.8
DynaMath,42.5,36.1
LogicVista,60.4,56.2
AI2D,87.9,87.6
WeMath,63.8,46.0
MMLongBench,42.4,35.2
OCRBench,84.2,85.1
ChartQAPro,59.5,46.7
ChartMuseum,48.8,39.6
RefCOCO,85.3,90.3
TreeBench,37.5,42.3
RefL4,86.8,80.8
OmniSpatial,47.7,47.9
CVBench,85,82
ERQA,45.8,44.8
AllAngles,52.7,54.4
OSWorld,14.9,8.8
AndroidWorld,41.7,35
WebVoyager,69,40.4
WebQuestSingle,72.1,60.5
WebQuestMulti,54.7,52.1
Design2Code,64.7,41.9
Flame,72.5,46.3
VideoMMENoSub,68.2,73.3
VideoMMESub,73.6,79.1
MMVU,59.4,62.9
VideoMMMU,61,60.2
LVBench,44,47.3
MotionBench,59,56.1
MVBench,68.4,70.4'''
rows=[]
for line in raw.splitlines():
 name,a,b=line.split(',')
 rows.append({'benchmark':name,'GLM41V':a,'Qwen25VL72B':b,'strict_win':D(a)>D(b),'tie':D(a)==D(b)})
assert len(rows)==42 and sum(r['strict_win'] for r in rows)==28
cells={'MixAll':['6.6','5.2','30.1','6','3.4'],'GUI':['2.4','1.5','9','9.2','1.6'],
 'Grounding':['-0.5','-4.6','30.4','8.1','-0.4'],'OCRChart':['3','1.2','-14.5','5.8','1.3'],
 'STEM':['3','-0.2','10.5','3.5','1.1']}
comparisons=[]
for i,name in enumerate(['STEM','OCRChart','Grounding','GUI','GeneralVQA']):
 best=max(D(v[i]) for key,v in cells.items() if key!='MixAll')
 comparisons.append({'domain':name,'MixAll':cells['MixAll'][i],'best_standalone':str(best),
                     'mix_exceeds_all_standalone':D(cells['MixAll'][i])>best})
assert sum(r['mix_exceeds_all_standalone'] for r in comparisons)==3
result={'source':'https://arxiv.org/abs/2507.01006v6','source_pdf_sha256':'afc06e894942ccbaba446c4f72e7f1d12794149d343c79dc67e2b78281a80732',
 'kind':'manual_transcription_then_exact_arithmetic_not_new_benchmark',
 'table2':rows,'strict_wins':28,'ties':0,'paper_prose_claim':29,'discrepancy_unresolved':True,
 'figure6':cells,'figure6_comparisons':comparisons,
 'warnings':['Rows are not 42 independent domains.','Standalone domain volume matches its share in MixAll, not total training compute.',
             'Table2 and Table3 differ for GLM41V RefCOCO85.3/87.4 and LVBench44.0/45.1; no silent reconciliation.',
             'Table2 OCR Kimi86.9 exceeds bold GLM4.5V/4.6V86.5; bold font is not a recomputed best-value rule.']}
Path(__file__).with_name('paper-arithmetic-v1.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'rows':len(rows),'wins':28,'figure6_cells':25,'mixed_best_domains':3}))
