"""Rebuild the five card previews from the patches that actually enter each request."""
from pathlib import Path
import hashlib
import json

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs/101-image-resolution"
INPUTS = LAB / "results/model-inputs-v1"
OUT = ROOT / "docs/public/labs/vision-budget-previews"
# Values from the pinned Qwen2-VL-2B-Instruct preprocessor_config.json.
MEAN = np.array([0.48145466, 0.4578275, 0.40821073], dtype=np.float32)
STD = np.array([0.26862954, 0.26130258, 0.27577711], dtype=np.float32)


def restore(rows, grid):
    t, h, w = map(int, grid)
    assert t == 1 and h % 2 == w % 2 == 0
    tiles = rows.reshape(1, h//2, w//2, 2, 2, 3, 2, 14, 14)
    frames = tiles.transpose(0, 6, 5, 1, 3, 7, 2, 4, 8).reshape(2, 3, 14*h, 14*w)
    np.testing.assert_array_equal(frames[0], frames[1])
    floating = (frames[0].transpose(1, 2, 0) * STD + MEAN) * 255
    rgb = np.rint(floating)
    assert rgb.min() >= 0 and rgb.max() <= 255
    np.testing.assert_allclose(floating, rgb, atol=0.0001, rtol=0)
    return np.asarray(rgb, dtype=np.uint8)


def main():
    source = LAB / "model-inputs-v1"
    requests = json.loads((source/"requests.json").read_bytes())
    originals = {r["id"]: r for r in json.loads((source/"assets.json").read_bytes())}
    spec = json.loads((source/"spec.json").read_bytes())
    hashes = {r["path"]:r["sha256"] for r in json.loads((INPUTS/"manifest.json").read_bytes())["files"]}
    assets = {}
    for budget in spec["max_pixels"]:
        for req in requests:
            rel = f"p{budget}/{req['id']}/prompt.npz"
            assert hashlib.sha256((INPUTS/rel).read_bytes()).hexdigest() == hashes[rel]
            with np.load(INPUTS/rel, allow_pickle=False) as prompt:
                grids = prompt["image_grid_thw"] if "image_grid_thw" in prompt else []
                offset = 0
                for asset, grid in zip(req["image_order"], grids, strict=True):
                    size = int(np.prod(grid))
                    rgb = restore(prompt["pixel_values"][offset:offset+size], grid)
                    offset += size
                    name = f"{budget}/{asset}.png"
                    dest = OUT/name
                    if name in assets:
                        with Image.open(dest) as previous:
                            np.testing.assert_array_equal(rgb, np.asarray(previous))
                    else:
                        original = ROOT/originals[asset]["path"]
                        assert hashlib.sha256(original.read_bytes()).hexdigest() == originals[asset]["identity"]["sha256"]
                        with Image.open(original) as image:
                            resized = image.resize((rgb.shape[1], rgb.shape[0]), Image.Resampling.BICUBIC)
                            np.testing.assert_array_equal(np.asarray(resized), rgb)
                        dest.parent.mkdir(exist_ok=True, parents=True)
                        Image.fromarray(rgb).save(dest)
                        assets[name] = dict(width=rgb.shape[1], height=rgb.shape[0], tokens=size//4,
                                            rgb_sha256=hashlib.sha256(rgb.tobytes()).hexdigest())
                assert offset == (len(prompt["pixel_values"]) if len(grids) else 0)
    print(len(assets), "verified budget/asset previews")
    assert len(assets) == 15
    (OUT/"index.json").write_bytes((json.dumps(assets, indent=2, sort_keys=True)+"\n").encode())


if __name__ == "__main__":
    main()
