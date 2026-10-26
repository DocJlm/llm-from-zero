from pathlib import Path
import sys
R=Path(__file__).resolve().parents[2];C=R/'.references/seed-vision-code-v1'
rel=sys.argv[1];p=(C/rel).resolve();assert p.is_relative_to(C.resolve())
lines=p.read_text('utf-8').splitlines();start=int(sys.argv[2]) if len(sys.argv)>2 else 1
stop=int(sys.argv[3]) if len(sys.argv)>3 else len(lines)
assert 1<=start<=stop<=len(lines)
print(f'{rel}: {start}-{stop}/{len(lines)}')
for i in range(start-1,stop):print(f'{i+1:04d}: {lines[i]}')
