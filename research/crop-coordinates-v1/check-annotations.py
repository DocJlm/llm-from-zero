"""Audit the pinned benchmark's row grain, target area, image names and sampled IHDRs."""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import struct
import zlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
m = json.loads((ROOT/'research/manifests/screenspot-pro-data-20261114.json').read_bytes())
folder = ROOT/m['snapshot']


def read(entry):
    data = (folder/entry['path']).read_bytes()
    assert sha256(data).hexdigest() == entry['sha256']
    return data


files = {r['path']:read(r) for r in m['files']}
rows = []
for path, raw in files.items():
    if path.startswith('annotations/'):
        rows.extend(json.loads(raw))
assert len({r['id'] for r in rows}) == len(rows)
images = set(json.loads(read(m['image_list'])))
used = {'images/'+r['img_filename'] for r in rows}
assert used <= images
types = Counter(r['ui_type'] for r in rows)
card_types = Counter()
card_rows = 0
for line in files['README.md'].decode().splitlines():
    cells = [s.strip() for s in line.strip('|').split('|')]
    if len(cells)==7 and cells[-1].isdigit() and cells[-2].isdigit():
        card_types.update(icon=int(cells[-2]),text=int(cells[-1]))
        card_rows += 1
assert card_types == types
areas = []
outside = []
for r in rows:
    w,h = r['img_size']
    l,t,right,b = r['bbox']
    assert w>0 and h>0 and right>l and b>t
    areas.append(F((right-l)*(b-t), w*h))
    if not (0 <= l < right <= w and 0 <= t < b <= h):
        outside.append({k:r[k] for k in ('id','img_size','bbox')})
for entry in m['png_header_checks']:
    raw = read(entry)
    assert raw[:16]==b'\x89PNG\r\n\x1a\n\0\0\0\rIHDR'
    assert zlib.crc32(raw[12:29])==struct.unpack('>I',raw[29:])[0]
    assert list(struct.unpack('>II',raw[16:24]))==entry['header_size']==entry['annotation_size']
report = dict(revision=m['revision'], annotation_files=len(files)-1, rows=len(rows), unique_ids=len(rows),
              referenced_image_paths=len(used), listed_image_paths=len(images), unreferenced=sorted(images-used),
              data_card_application_rows=card_rows, types=dict(types), platforms=dict(Counter(r['platform'] for r in rows)),
              groups=dict(Counter(r['group'] for r in rows)), outside_image=outside,
              box_area_as_percent_of_image=dict(mean=float(sum(areas)/len(areas)*100),median=float(median(areas)*100)),
              checked_png_header_ids=[e['id'] for e in m['png_header_checks']])
(HERE/'annotations.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(report)
