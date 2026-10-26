from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;old=R/'research/seed-oss-formal-v1'
replacements=[('4218','4219'),('models/seed-oss','models/seed-adaptive'),('papers/seed-oss','papers/seed-adaptive'),('labs/two-counter','labs/belief-query'),
              ('seed-oss-formal/','seed-adaptive-formal/'),('page.__ossAudit','page.__adaptiveAudit'),
              ('[data-oss-shape],[data-oss-budget],[data-oss-recovery]','[data-adaptive-choice],[data-belief-evidence],[data-belief-budget]')]
for name in ['browser-layout.js']:
    text=(old/name).read_text(encoding='utf8')
    for a,b in replacements:text=text.replace(a,b)
    (D/name).write_text(text,encoding='utf8',newline='\n')
conditions=json.loads((R/'docs/.vitepress/theme/data/seed-adaptive-observations.json').read_bytes())['conditions']
text=(D/'browser-interactions-template.js').read_text(encoding='utf8').replace('CONDITION_DATA',json.dumps(conditions,ensure_ascii=False))
(D/'browser-interactions.js').write_text(text,encoding='utf8',newline='\n')
print('24 layouts and exact recorded condition expectations prepared; browser not yet run')
