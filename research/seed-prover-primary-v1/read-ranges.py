from pathlib import Path
import sys
C=Path(__file__).resolve().parents[2]/'.references/seed-prover-primary-v1'
for arg in sys.argv[1:]:
    name,start,end=arg.rsplit(':',2);start=int(start);end=int(end)
    lines=(C/name).read_text('utf-8').splitlines();assert 1<=start<=end<=len(lines)
    print(f'FILE {name} L{start}-L{end} / {len(lines)}',flush=True)
    for i in range(start,end+1):print(f'{i:04}: {lines[i-1]}')
