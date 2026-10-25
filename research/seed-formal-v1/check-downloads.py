from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;sys.path.insert(0,str(R/'labs/157-warehouse-route'))
from route_io import write_json
rows=[]
for saved,asset in [('source','source'),('scorer','score'),('neural','neural'),('queue','prefix-queue')]:
    a=R/'output/playwright/seed-formal'/f'downloaded-{saved}.zip';b=R/'docs/public/labs/157-warehouse-route'/f'warehouse-{asset}-v1.zip'
    assert a.read_bytes()==b.read_bytes();rows.append({'download':a.relative_to(R).as_posix(),'asset':b.relative_to(R).as_posix(),'bytes':a.stat().st_size,'sha256':hashlib.sha256(a.read_bytes()).hexdigest()})
write_json(D/'download-check.json',{'downloads':rows,'all_identical':True});print({'downloads':len(rows),'all_identical':True})
