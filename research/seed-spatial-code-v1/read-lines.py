from pathlib import Path
import sys
R = Path(__file__).resolve().parents[2]
p = R / '.references/seed-spatial-code-v1/da3' / sys.argv[1]
lines = p.read_text('utf8').splitlines()
first = int(sys.argv[2]) if len(sys.argv) > 2 else 1
last = int(sys.argv[3]) if len(sys.argv) > 3 else len(lines)
assert 1 <= first <= last <= len(lines)
print(f'{sys.argv[1]} [{first}-{last}/{len(lines)}]')
for n in range(first, last + 1):
    print(f'{n}: {lines[n - 1]}')
