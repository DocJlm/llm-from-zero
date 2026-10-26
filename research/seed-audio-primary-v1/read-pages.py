from pathlib import Path
import sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
name=sys.argv[1];first,last=map(int,sys.argv[2:4])
for page in range(first,last+1):
    p=R/'.references'/D.name/'text'/name/f'page-{page:03d}.txt'
    print(f'\n[PAGE {name} {page}]\n'+p.read_text('utf8'))
