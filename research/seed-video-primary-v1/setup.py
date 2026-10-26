"""Prepare a bounded Seedance source-reading batch; never assign reading credit."""
from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
source=(R/'research/seed-image-support-v1/prepare.py').read_text('utf8')
source=source.replace("BASE = '2d4b7e505627e2b7c78f6a6c8e69277c5ec871fd'","BASE = 'e7c09e5ab952fc151e576fbaa81792a483067097'")
source=source.replace("'formal_content': 389","'formal_content': 394")
source=source.replace("[('seedream2-v1','2503.07703v1'),\n                     ('rewarddance-v1','2509.08826v1'), ('hyper-bagel-v1','2509.18824v1')]",
 "[('seedance1-v2','2506.09113v2'),\n                     ('seedance15-v3','2512.13507v3'), ('seedance2-v1','2604.14148v1')]")
assert 'seedream2-v1' not in source and 'seedance15-v3' in source
with (D/'prepare.py').open('x',encoding='utf8',newline='\n') as f:f.write(source)
with (D/'run-command.py').open('xb') as f:f.write((R/'research/seed-image-support-v1/run-command.py').read_bytes())
print('Prepared version-pinned acquisition script and bounded command logger.')
