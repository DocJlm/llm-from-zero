"""Plot the first newly correct VQ slot at scale one, sampling seed 22, from both raw outputs."""
import argparse
from importlib import import_module
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

lesson = import_module("part16-lab109-sample-lesson")


def capture():
    rows = []
    folders = [lesson.REC / "samples" / f"S-VQ-101-n{steps}-s1-r22" for steps in (16, 64)]
    for folder in folders:
        rows.append([json.loads(line) for file in sorted(folder.glob("c*/slots.jsonl")) for line in file.read_bytes().splitlines()])
    changes = [(a, b) for a, b in zip(*rows, strict=True) if not a["matched"] and b["matched"]]
    a, b = min(changes, key=lambda pair: pair[0]["slot"])
    assert a["slot"] == b["slot"] == 2210 and a["nearest"] == b["nearest"] == "B/c2s0p1/v04"
    refs = [json.loads(line) for line in (lesson.MATERIAL / "evaluation-library.jsonl").read_bytes().splitlines()]
    ref = next(r for r in refs if r["id"] == b["nearest"])
    target = np.load(lesson.MATERIAL / "evaluation-library.npy")[ref["library_row"]]
    samples = []
    for row, folder in zip((a, b), folders, strict=True):
        with np.load(folder / row["requested"] / "outputs.npz") as raw:
            samples.append(raw["image"][row["slot"] % 128].copy())
    np.savez_compressed(lesson.REC / "step-example.npz", reference_uint8=target, images_chw=np.stack(samples))
    cutoff = lesson.read(lesson.MATERIAL / "scorer-contract.json")["acceptance_radius"]
    assert a["distance"] > cutoff >= b["distance"]
    proof = dict(slot=b["slot"], reference=b["nearest"], steps=[16, 64], radius=cutoff, scored_rows=[a, b])
    (lesson.REC / "step-example.json").write_bytes((json.dumps(proof, indent=2) + "\n").encode())


def render(font):
    proof = lesson.read(lesson.REC / "step-example.json")
    with np.load(lesson.REC / "step-example.npz") as data:
        target = data["reference_uint8"]
        pictures = data["images_chw"].astype(np.float64).transpose(0, 2, 3, 1) / 2 + .5
    diff = pictures - target.astype(np.float64) / 255
    rmse = np.sqrt(np.square(diff).mean(axis=(1, 2, 3)))
    np.testing.assert_allclose(rmse, [r["distance"] for r in proof["scored_rows"]], atol=1e-12, rtol=0)
    distances = np.sqrt(np.square(diff).mean(axis=3))
    edges = [.01, .025, .05, .1]
    colors = np.array([[245,245,244], [207,219,232], [125,170,198], [56,112,157], [15,56,98]], dtype=np.uint8)
    error_images = colors[np.digitize(distances, edges)]
    canvas = Image.new("RGB", (628, 456), "#fafaf8")
    pen = ImageDraw.Draw(canvas)
    heading = ImageFont.truetype(str(font), 19)
    small = ImageFont.truetype(str(font), 15)
    def tile(x, y, pixels, title):
        pen.text((x + 80, y - 16), title, anchor="mm", font=heading, fill="#20383e")
        canvas.paste(Image.fromarray(pixels).resize((160, 160), Image.Resampling.NEAREST), (x, y))
    display = np.rint(pictures * 255).astype(np.uint8)
    tile(19, 36, target, "同一个最近模板")
    for i, steps in enumerate(proof["steps"]):
        x = 228 + 207 * i
        tile(x, 36, display[i], f"{steps} 步输出")
        tile(x, 252, error_images[i], f"逐像素误差 · {steps} 步")
        pen.text((x + 80, 434), f"整图 RMSE  {rmse[i]:.5f}", anchor="mm", font=small, fill="#20383e")
    pen.text((19, 235), "逐像素 RGB 均方根误差", font=small, fill="#20383e")
    for i, text in enumerate(("小于 0.010", "0.010 至 <0.025", "0.025 至 <0.050", "0.050 至 <0.100", "至少 0.100")):
        y = 275 + i * 30
        pen.rectangle((21, y, 40, y+16), fill=tuple(colors[i]), outline="#8998a4")
        pen.text((48, y-4), text, font=small, fill="#20383e")
    canvas.save(lesson.PUBLIC / "slot-2210.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, required=True)
    args = parser.parse_args()
    capture()
    render(args.font)
