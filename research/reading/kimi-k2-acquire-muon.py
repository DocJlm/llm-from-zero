"""Cache only the bounded Muon sources named in the prior source plan."""

import hashlib
import json
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from pypdf import PdfReader
import pypdfium2 as pdfium


ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".references/moonshot-primary/Kimi-K2/muon-sources"
FILES = []


class ArticleParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.images = []
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag == "article":
            self.active = True
        if self.active and tag == "img":
            self.images.append(dict(attrs).get("src"))

    def handle_endtag(self, tag):
        if tag == "article":
            self.active = False

    def handle_data(self, data):
        if self.active and data.strip():
            self.text.append(data.strip())


def acquire(url, path):
    path = CACHE / path
    if not path.exists():
        with urlopen(Request(url, headers={"User-Agent": "llm-from-zero original method reading"}), timeout=75) as response:
            body = response.read()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    data = path.read_bytes()
    FILES.append({"url": url, "path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
                  "sha256": hashlib.sha256(data).hexdigest(), "status": "acquired_not_read"})
    return data


def main():
    url = "https://kellerjordan.github.io/posts/muon/"
    html = acquire(url, Path("author-blog/source.html"))
    article = ArticleParser()
    article.feed(html.decode("utf-8"))
    assert article.text, "No article body found; no reading claim made"
    (CACHE / "author-blog/article.txt").write_text("\n".join(article.text), encoding="utf-8")
    images = []
    for src in article.images:
        if not src:
            continue
        image_url = urljoin(url, src)
        image_path = Path("author-blog/images") / image_url.rsplit("/", 1)[-1]
        acquire(image_url, image_path)
        images.append({"url": image_url, "cache": (CACHE / image_path).relative_to(ROOT).as_posix()})
    pdf_path = Path("moonlight-2502.16982v1/source.pdf")
    blob = acquire("https://arxiv.org/pdf/2502.16982v1", pdf_path)
    assert blob.startswith(b"%PDF-")
    acquire("https://arxiv.org/abs/2502.16982v1", Path("moonlight-2502.16982v1/arxiv-abs.html"))
    reader = PdfReader(CACHE / pdf_path)
    rendered = pdfium.PdfDocument(CACHE / pdf_path)
    for page_number, page in enumerate(reader.pages, 1):
        dest = CACHE / pdf_path.parent
        text = dest / f"page-{page_number:03}.txt"
        if not text.exists():
            text.write_text(page.extract_text() or "", encoding="utf-8")
        image = dest / f"page-{page_number:03}.png"
        if not image.exists():
            view = rendered[page_number - 1]
            bitmap = view.render(scale=1.55)
            bitmap.to_pil().save(image)
            bitmap.close()
            view.close()
    rendered.close()
    # GitHub API history request hit its unauthenticated rate limit. A read-only
    # filtered bare clone supplies the same public commit history without API use.
    metadata = CACHE / "author-code/git-metadata"
    if not metadata.exists():
        subprocess.run(["git", "clone", "--bare", "--filter=blob:none", "--no-tags",
                        "https://github.com/KellerJordan/Muon", str(metadata)], check=True)
    history_text = subprocess.check_output(["git", f"--git-dir={metadata}", "log", "-1",
                                            "--until=2025-07-29T00:00:00Z", "--format=%H%n%cI", "--", "muon.py"], text=True).strip()
    commit, commit_date = history_text.splitlines()
    (CACHE / "author-code/history.txt").write_text(history_text + "\n", encoding="utf-8")
    acquire(f"https://raw.githubusercontent.com/KellerJordan/Muon/{commit}/muon.py", Path("author-code") / commit / "muon.py")
    record = {"date": "2026-09-20", "files": FILES, "blog_images": images,
              "moonlight_version": "2502.16982v1 (2025-02-24); only version listed by official history",
              "moonlight_pages_acquired": len(reader.pages),
              "author_code_commit": commit, "author_code_commit_date": commit_date,
              "author_code_selection": "Latest commit touching muon.py before K2 report v1 release; not asserted to be K2 training implementation.",
              "scope": "Blog snapshot, linked core author code and one supporting report; acquisition/rendering is not reading."}
    (ROOT / "research/manifests/kimi-k2-muon-acquisition.json").write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"moonlight_pages": len(reader.pages), "code_commit": commit, "blog_images": len(images)}))


if __name__ == "__main__":
    main()
