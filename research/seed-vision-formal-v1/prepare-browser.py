from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
for name in ['pw.py','pw-run.py']:
    text=(R/'research/seed-prover-formal-v1'/name).read_text('utf-8').replace('-s=proofformal','-s=seedvision')
    with (D/name).open('x',encoding='utf-8',newline='\n') as f:f.write(text)
(R/'output/playwright/seed-vision-formal-v1').mkdir(parents=True,exist_ok=True)
print('Prepared isolated seedvision browser helpers; no browser or preview started.')
