"""Diagnose pixel differences from the two local Playwright runs, without rewriting screenshots."""
from pathlib import Path
import json
from PIL import Image, ImageChops
from part17_reader_zip import ROOT, HERE, read, write, digest

if not __debug__:
    raise RuntimeError("Enable assertions")
modes = ["ordinary", "staged"]
reports = [HERE / f"rank-shares-{m}-browser.json" for m in modes]
a, b = [read(p)["screenshots"] for p in reports]
assert set(a) == set(b) and len(a) == 12
changed = {}
for key in a:
    files = [ROOT / "tmp" / f"rank-shares-{m}-reader" / (key+".png") for m in modes]
    assert [digest(p) for p in files] == [a[key], b[key]]
    if a[key] == b[key]:
        continue
    with Image.open(files[0]) as x, Image.open(files[1]) as y:
        assert x.size == y.size
        diff = ImageChops.difference(x.convert("RGBA"), y.convert("RGBA"))
        box = diff.getbbox(alpha_only=False)
        points = []
        if box:
            for row in range(box[1], box[3]):
                for col in range(box[0], box[2]):
                    values = diff.getpixel((col, row))
                    if any(values):
                        points.append([col, row, *values])
        changed[key] = dict(size=x.size, bounds=box, pixels=len(points),
                            max_rgba=[b for a,b in diff.getextrema()], first_ten_xy_rgba=points[:10])
result = dict(reports=[digest(p) for p in reports], equal_hashes=len(a)-len(changed), changed=changed)
write(Path(__file__).with_suffix(".json"), result)
print(json.dumps(result))
