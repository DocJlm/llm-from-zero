from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;rows=[]
for saved,name in [('source','two-counter-source-v1.zip'),('scorer','two-counter-score-v2.zip'),('neural','two-counter-neural-v1.zip'),('queue','two-counter-queue-v1.zip')]:
 a=R/'output/playwright/seed-oss-formal'/f'downloaded-{saved}.zip';b=R/'docs/public/labs/158-two-counter'/name;assert a.read_bytes()==b.read_bytes()
 rows.append({'download':a.relative_to(R).as_posix(),'asset':b.relative_to(R).as_posix(),'bytes':a.stat().st_size,'sha256':hashlib.sha256(a.read_bytes()).hexdigest()})
(D/'download-check.json').write_text(json.dumps({'passed':True,'downloads':rows},indent=2)+'\n',encoding='utf8',newline='\n');print('four browser downloads byte-identical')
