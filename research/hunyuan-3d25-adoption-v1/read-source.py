from pathlib import Path
import sys
C=Path(__file__).resolve().parents[2]/'.references/hunyuan-3d25-adoption-v1'
for spec in sys.argv[1:]:
    parts=spec.split(':');p=C/parts[0];lines=p.read_text('utf8').splitlines();a=int(parts[1]) if len(parts)>1 else 1;b=int(parts[2]) if len(parts)>2 else len(lines)
    assert 1<=a<=b<=len(lines),(p,a,b,len(lines));print('\nSOURCE',parts[0],f'LINES {a}-{b}/{len(lines)}')
    for i in range(a-1,b):print(f'{i+1:04d} {lines[i]}')
