"""Render the fixed shelf-count experiment to a new directory."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent


def render(counts, order, palette):
    image = Image.new("RGB", (356, 204), "white")
    draw = ImageDraw.Draw(image)
    ink = "#172D3C"
    text = ImageFont.load_default(size=14)
    small = ImageFont.load_default(size=12)
    draw.text((10, 9), "SHELF", fill=ink, font=text)
    for label, x in (("AM", 122), ("PM", 213)):
        draw.rectangle((x, 12, x+14, 26), fill=palette[label])
        draw.text((x+20, 10), label, fill=ink, font=text)
    for tick in range(0, 26, 5):
        x = 60 + tick*10
        draw.line((x, 47, x, 177), fill="#E4E9ED")
        draw.text((x, 190), str(tick), fill=ink, font=small, anchor="mm")
    for shelf, y in (("A", 61), ("B", 126)):
        draw.text((23, y+12), shelf, fill=ink, font=text, anchor="mm")
        for slot, shift in enumerate(order):
            value = counts[shelf][shift]
            cy = y+slot*24
            end = 60+value*10
            draw.rectangle((60, cy-7, end-1, cy+7), fill=palette[shift])
            draw.text((end+6, cy), str(value), fill=ink, font=small, anchor="lm")
    return image


def create(destination):
    if destination.exists():
        raise FileExistsError("Choose a new output directory")
    design = json.loads((HERE/"design.json").read_bytes())
    destination.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as staging:
        folder = Path(staging)/"charts"
        folder.mkdir()
        for edit,(am,pm) in design["edits"].items():
            base = design["base"]
            counts = {"A":base["A"], "B":{"AM":base["B"]["AM"]+am, "PM":base["B"]["PM"]+pm}}
            for order_name,order in design["orders"].items():
                for color_name,palette in design["palettes"].items():
                    name=f"{edit}_{order_name}_{color_name}.png"
                    render(counts,order,palette).save(folder/name)
        folder.rename(destination)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    create(parser.parse_args().output.resolve())
