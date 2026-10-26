from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
s=(R/'research/seed-video-primary-v1/prepare.py').read_text('utf8')
s=s.replace("BASE = 'e7c09e5ab952fc151e576fbaa81792a483067097'","BASE = '5100f28ae6e33f050f14f6bfcebf6523abc759b2'")
s=s.replace("'formal_content': 394","'formal_content': 398")
s=s.replace("[('seedance1-v2','2506.09113v2'),\n                     ('seedance15-v3','2512.13507v3'), ('seedance2-v1','2604.14148v1')]","[('seed-tts-v1','2406.02430v1'),('seed-asr-v2','2407.04675v2'),('clasi-v2','2407.21646v2'),('liveinterpret2-v3','2507.17527v3')]")
assert 'seedance1-v2' not in s
with (D/'prepare.py').open('x',encoding='utf8',newline='\n') as f:f.write(s)
print('Prepared four fixed report versions; acquisition alone earns no reading credit.')
