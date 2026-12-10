"""Compare cell 190, its PDF export and the plotted endpoints in the pinned course files."""
from decimal import Decimal
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
import re
from statistics import median

from PIL import Image
import pymupdf

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / ".references/datawhalechina/diy-llm/coursework/assignment5-alignment"


def scores(raw):
    values = re.findall(r'`(masked_mean|masked_normalize)`+\s*:\s*([\d.]+)%', raw)
    assert len(values) == 2
    return dict(values)


def plot(file):
    with Image.open(file) as image:
        assert image.size == (5055,2655)
        im = image.convert("RGB")
    # At x=2630 these six horizontal gridlines are visible. The labels decrease by 0.02.
    grey = [y for y in range(550,2140) if im.getpixel((2630,y)) == (230,230,233)]
    centers = [median(y for _,y in group) for _,group in groupby(enumerate(grey), lambda p:p[1]-p[0])]
    assert len(centers) == 6 and all(abs(b-a-274.5)<1 for a,b in zip(centers,centers[1:]))
    # A vertical slice through both rightmost markers; colors are matched to the visible legend.
    colors = {"masked_normalize":lambda r,g,b:g-r>48 and b>g, "masked_mean":lambda r,g,b:r-g>35 and g-b>50}
    rows = {}
    for label, matches in colors.items():
        ys = [y for y in range(420,1900) if matches(*im.getpixel((4798,y)))]
        assert len(ys) == max(ys)-min(ys)+1
        y = median(ys)
        estimate = 0.68-(y-centers[0])*0.10/(centers[-1]-centers[0])
        rows[label] = dict(y=y, estimated_accuracy=round(estimate,6))
    return dict(grid_centers_y=centers, sample_x=4798, rightmost_markers=rows)


def check():
    notebook, pdf, figure, driver, helper = [SOURCE / name for name in (
        "README.ipynb","README.pdf","images/grpo_length_norm_eval_acc.png",
        "cs336_alignment/grpo_experiments.py","cs336_alignment/gpro_helper.py")]
    cell = json.loads(notebook.read_bytes())["cells"][189]
    with pymupdf.open(pdf) as document:
        page = document[71].get_text()
    original, exported = scores("".join(cell["source"])), scores(page)
    assert original == {"masked_mean":"63.38","masked_normalize":"69.37"}
    assert original["masked_mean"] == exported["masked_normalize"] and original["masked_normalize"] == exported["masked_mean"]
    observed = plot(figure)
    for key, marker in observed["rightmost_markers"].items():
        assert abs(100*marker["estimated_accuracy"]-float(original[key]))<.05
    code = driver.read_text("utf8")
    sweep = code.split("def run_normalization_experiment():",1)[1].split("\ndef ",1)[0]
    assert 'length_norm=norm_type' in sweep and 'use_std_normalization=' not in sweep
    assert 'use_std_normalization: bool = False' in code and 'normalize_by_std=cfg.use_std_normalization' in code
    assert 'masked_normalize(per_token_loss, mask, dim=1, constant_normalizer=1024)' in helper.read_text("utf8")
    return dict(commit="3afe8d3883167c1417d796f50c24e1f039f34a01",cell=190,physical_page=72,
                input_sha256={p.relative_to(SOURCE).as_posix():sha256(p.read_bytes()).hexdigest() for p in (notebook,pdf,figure,driver,helper)},
                notebook_pct=original,pdf_pct=exported,plot=observed,
                notebook_difference_pp=str(Decimal(original["masked_normalize"])-Decimal(original["masked_mean"])),
                scope="Fixed input labels, rendered figure and experiment configuration. No raw evaluation records or new training run.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    result = check()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(result["plot"], result["notebook_difference_pp"])
