from pathlib import Path
import json
D=Path(__file__).resolve().parent;p=D/'tool-events.json';obj=json.loads(p.read_text(encoding='utf8'))
obj['events'].append({'kind':'final inventory guard correction','result':'first final-check exited1 at untracked path allowlist',
 'detail':'The checker incorrectly assumed output/playwright screenshots were ignored. Existing repository practice tracks visual evidence. All48 captured PNGs and4 hash-verified browser downloads are now explicitly allowed and will be preserved, not hidden or deleted.',
 'original_checker':'before/final-check-v1.py'})
p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print('Recorded inventory-only checker correction')
