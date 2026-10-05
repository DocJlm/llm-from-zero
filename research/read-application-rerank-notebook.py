"""Print explicitly selected original cells, retaining text/table output and MIME limits."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path


class TableText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "svg"):
            self.skip += 1
        if not self.skip and tag in ("tr", "p", "div", "br"):
            self.parts.append("\n")
        if not self.skip and tag in ("td", "th"):
            self.parts.append(" | ")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "svg"):
            self.skip -= 1

    def handle_data(self, text):
        if not self.skip:
            self.parts.append(text)


parser = argparse.ArgumentParser()
parser.add_argument("start", type=int)
parser.add_argument("end", type=int)
args = parser.parse_args()
path = Path(".references/datawhalechina/llm-cookbook/content/选修-Large Language Models with Semantic Search/5.重排 Rerank.ipynb")
notebook = json.loads(path.read_text(encoding="utf-8"))
for index in range(args.start, args.end + 1):
    cell = notebook["cells"][index]
    print(f"\nCELL {index} ({cell['cell_type']})")
    print("".join(cell.get("source", [])))
    for output in cell.get("outputs", []):
        if "text" in output:
            print("SAVED OUTPUT:", "".join(output["text"]))
        data = output.get("data", {})
        if "text/html" in data:
            parsed = TableText()
            parsed.feed("".join(data["text/html"]))
            print("SAVED TABLE TEXT:", "".join(parsed.parts))
        elif "text/plain" in data:
            print("SAVED PLAIN:", "".join(data["text/plain"]))
        for key in data:
            if key not in ("text/html", "text/plain"):
                print("NON-TEXT MIME, not read:", key)
