"""Extract cached documentation text with the standard library; no network."""
from html.parser import HTMLParser
from pathlib import Path


class Article(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.pieces = []

    def handle_starttag(self, tag, attrs):
        if tag == "article":
            self.active = True
        if self.active and tag in {"p", "li", "pre", "h1", "h2", "h3", "dt", "dd"}:
            self.pieces.append("\n")

    def handle_endtag(self, tag):
        if tag == "article":
            self.active = False
        if self.active and tag in {"p", "li", "pre", "dt", "dd"}:
            self.pieces.append("\n")

    def handle_data(self, data):
        if self.active:
            self.pieces.append(data)


for name in ["pytorch-rnn-2.8", "pytorch-sdpa-2.8"]:
    directory = Path(".references/attention-primary") / name
    parser = Article()
    parser.feed((directory / "source.html").read_text(encoding="utf-8"))
    (directory / "article.txt").write_text("".join(parser.pieces), encoding="utf-8")
