from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;old=R/'research/seed-prover-formal-v1'
text=(old/'browser-layout-final.js').read_text('utf-8')
for a,b in [('4224','4225'),('models/seed-formal-math','models/seed-vision'),('papers/seed-prover-15','papers/bagel'),('papers/seed-prover','papers/seed-vl'),
 ('[data-proof-budget]','[data-vision-budget]'),('[data-proof-dependency]','[data-bagel-mechanism]'),('.proof-lab','.seed-vision-lab'),
 ('seed-prover-formal-v1/final-layout','seed-vision-formal-v1/layout'),('__proofAudit','__seedVisionAudit')]:text=text.replace(a,b)
with (D/'browser-layout.js').open('x',encoding='utf-8',newline='\n') as f:f.write(text)
text=(old/'browser-runtime-start.js').read_text('utf-8').replace('__proofAudit','__seedVisionAudit')
with (D/'browser-runtime-start.js').open('x',encoding='utf-8',newline='\n') as f:f.write(text)
print('Prepared layout/favorites/progress and runtime checks for three new pages.')
