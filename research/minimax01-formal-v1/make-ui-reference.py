from pathlib import Path
from fractions import Fraction as F
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
examples={'hand':([1,1,2],[1,2,1],[2,1,3]),'signs':([1,1,1],[1,-1,1],[1,1,2]),'longer':([1,1,2,1,2,1],[1,2,1,-1,2,1],[2,1,3,2,-1,1])}
rows=[]
for name,(q,k,v) in examples.items():
 for r in [F(0),F(1,4),F(1,2),F(3,4),F(1)]:
  for b in [1,2,3,4]:
   def prefix(end):return sum((r**(end-1-j)*k[j]*v[j] for j in range(end)),F(0))
   result=[]
   for i in range(len(q)):
    start=i//b*b;end=min(start+b,len(q));within=sum((r**(i-j)*q[i]*k[j]*v[j] for j in range(start,i+1)),F(0))
    result.append({'position':i+1,'q':q[i],'k':k[i],'v':v[i],'state':float(prefix(i+1)),'output':float(q[i]*prefix(i+1)),'blockStart':start+1,'blockEnd':end,'carry':float(prefix(start)),'previous':float(q[i]*r**(i-start+1)*prefix(start)),'within':float(within),'premature':float(q[i]*r**(i-start+1)*prefix(end)+within)})
   rows.append({'preset':name,'decay':float(r),'block':b,'rows':result})
source=R/'research/minimax01-vision-v1/geometry-check.json';g=json.loads(source.read_bytes())
images=[]
for x in g['geometry_cases']:
 if min(x['width'],x['height'])<14:continue
 h,w=x['kept_feature_grid_hw'];gw,gh=x['selected_width'],x['selected_height']
 images.append({'width':x['width'],'height':x['height'],'gridWidth':gw,'gridHeight':gh,'tileCols':gw//336,'tileRows':gh//336,'tiles':x['tiles_with_thumbnail'],'cols':gw//14,'rows':gh//14,'keptCols':w,'keptRows':h,'thumbnail':576,'local':w*h,'newlines':h,'tokens':x['packed_tokens']})
assert len(rows)==60 and len(images)==40
report={'scalar_reference':'Independent Fraction sums over prefixes,not imported JS helper; includes r0 UI boundary outside Lab136 core range','geometry_source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'geometry_scope':'40 of41 independent upstream packing cases;1x1 excluded by UI14pixel minimum','scalar':rows,'images':images}
p=R/'tests/fixtures/minimax01-ui.json';assert not p.exists();p.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'scalar_configurations':len(rows),'scalar_positions':sum(len(x['rows']) for x in rows),'image_sizes':len(images)}))
