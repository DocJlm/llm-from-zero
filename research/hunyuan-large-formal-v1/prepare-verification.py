from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;old=R/'research/maxproof-formal-v1'
for name in ['pw.py','start-preview.py']:
 text=(old/name).read_text(encoding='utf8').replace('maxproofformal','hunyuanlargeformal').replace("'4205'","'4206'").replace("'port':4205","'port':4206")
 assert not (D/name).exists();(D/name).write_text(text,encoding='utf8')
folder=R/'output/playwright/hunyuan-large-formal';folder.mkdir(parents=True,exist_ok=False)
print('Existing local CLI wrapper and preview ownership script prepared; no dependencies installed')
