"""Follow every adjacency in the Chinese course catalog on the locally staged website."""
from hashlib import sha256
from html.parser import HTMLParser
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urljoin
from urllib.request import urlopen

from part17_reader_zip import HERE, ROOT, digest, read, write

URL = "http://127.0.0.1:4268/llm-from-zero/zh-cn/"
CATALOG = "docs/.vitepress/theme/data/catalog.json"
STEM = "course-pagers"


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.main = False
        self.headings = []
        self.pagers = {}

    def handle_starttag(self, name, attributes):
        attrs = dict(attributes)
        if name == "main":
            self.main = True
        elif name == "h1" and self.main:
            self.headings.append(attrs.get("id"))
        elif name == "a" and "pager-link" in attrs.get("class", "").split():
            [direction] = set(attrs["class"].split()) & {"prev", "next"}
            assert direction not in self.pagers
            self.pagers[direction] = attrs["href"]

    def handle_endtag(self, name):
        if name == "main":
            self.main = False


def verify(cli, folder, stage_name="reader-inputs"):
    assert stage_name in ("reader-inputs","batch-curvature","shelf-chart","tulu-reader","smol-views","site-notices","pythia-release","m4-cache","teacher-guard","probe-storage","nemotron-width","history-state","dsa-reader","claude-repairs","scoring-evidence","token-fields","study-controls","answer-units","view-controls","gradient-steps","rank-shares","glm-windows","glm-outputs","room-study","project-walk","adapter-reload","factuality-units","record-weights","study-routes","heading-return","span-marks","han-titles")
    stage = import_module("joint-evidence-stage")
    stage.STEM = stage_name
    stage.RECEIPT = HERE / (stage_name + "-stage.json")
    receipt = stage.verify(folder)
    frozen = subprocess.check_output(["git", "show", receipt["commit"] + ":" + CATALOG], cwd=ROOT)
    courses = sorted((r for r in json.loads(frozen) if r["kind"] == "course"), key=lambda r:r["order"])
    assert len(courses) == len({r["id"] for r in courses}) == len({r["order"] for r in courses}) == 180
    assert {r["order"] // 100 for r in courses} == set(range(1,18))
    data = []
    sections = []
    for i, row in enumerate(courses):
        url = URL + row["slug"]
        raw = (folder / "pages/zh-cn" / (row["slug"]+".html")).read_bytes()
        with urlopen(url, timeout=30) as response:
            assert response.status == 200 and response.read() == raw, url
        page = Page()
        page.feed(raw.decode("utf8"))
        assert len(page.headings) == 1 and page.headings[0], url
        for way, offset in [("prev",-1),("next",1)]:
            if 0 <= i+offset < len(courses):
                assert urljoin(url,page.pagers[way]) == URL+courses[i+offset]["slug"], (row["id"], way)
        data.append(dict(order=row["order"], slug=row["slug"], heading=page.headings[0], html=sha256(raw).hexdigest()))
        if i and courses[i-1]["order"]//100 != row["order"]//100:
            sections.append([courses[i-1]["order"],row["order"]])
    assert len(sections) == 16
    script = HERE / (STEM + ".js")
    template = script.read_text("utf8")
    assert template.count("__ROUTE_BATCH__") == 1
    runs = []
    cache = ROOT / ".references" / stage_name / "pager-batches" / receipt["manifest_sha256"]
    cache.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as tmp:
        probe = Path(tmp) / script.name
        for first in range(0,len(data)-1,24):
            batch = data[first:first+25]
            config = dict(courses=batch,root=URL)
            probe.write_text(template.replace("__ROUTE_BATCH__",json.dumps(config,ensure_ascii=False)), encoding="utf8")
            cached = cache / f"{first}-{digest(probe)}-{digest(Path(__file__))}.json"
            if cached.is_file():
                result = read(cached)
            else:
                result = import_module("kimi-sparse").exercise(cli, probe)
            forward, backward = result["runs"]
            sequence = [r["order"] for r in batch]
            assert forward["visited"] == sequence and backward["visited"] == list(reversed(sequence))
            assert not result["errors"]
            if not cached.is_file():
                write(cached, result)
            runs.extend([forward,backward])
            print(sequence[0], sequence[-1], flush=True)
    forward_edges = sum(len(r["visited"])-1 for r in runs if r["way"]=="next")
    backward_edges = sum(len(r["visited"])-1 for r in runs if r["way"]=="prev")
    assert forward_edges == backward_edges == len(data)-1
    return dict(commit=receipt["commit"], manifest=receipt["manifest_sha256"], catalog=sha256(frozen).hexdigest(),
                pages=data, part_boundaries=sections, forward=forward_edges, backward=backward_edges, runs=runs,
                evidence={p.name:digest(p) for p in (Path(__file__),script,HERE/"kimi-sparse.py")},
                scope="本地分包 HTTP 实取 180 个入口。320 像素键盘向后翻页，1280 像素翻回上一节；以 24 条相邻边为一组重开浏览器。仅核课程导航与落点标题。")


if __name__ == "__main__":
    assert __debug__
    name=sys.argv[3] if len(sys.argv)>3 else "reader-inputs"
    result = verify(sys.argv[1], Path(sys.argv[2]).resolve(strict=True), name)
    destination=STEM if name=="reader-inputs" else name+"-pagers"
    write(HERE/(destination+".json"), result)
    print(result["forward"], result["backward"], len(result["part_boundaries"]))
