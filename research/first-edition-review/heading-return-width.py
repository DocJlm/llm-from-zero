"""Re-measure the existing disclosures and inline formula paragraphs in each new preview."""
from importlib import import_module
import json
from pathlib import Path
import sys
from urllib.request import urlopen

from part17_reader_zip import HERE, ROOT, read, write, digest


def verify(cli, mode):
    assert mode in ("ordinary","staged")
    stage = import_module("heading-return").stage
    commit = read(HERE/"heading-return-build.json")["commit"]
    regular = mode == "ordinary"
    port = 4273 if regular else 4268
    dist = stage.rehearsal_root() / "normal"
    if not regular:
        stamp = read(HERE/"heading-return-stage.json")
        directory, = [d for d in stage.rehearsal_root().glob("pages-*")
                      if digest(d / "manifest.json") == stamp["manifest_sha256"]]
        assert stamp["commit"] == commit and not stamp["uploaded"]
        dist = directory / "pages"
    base = f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/"
    for slug in ["labs/practice-audit","papers/hunyuan-hy3","labs/sao-credit"]:
        with urlopen(base+slug, timeout=15) as page:
            assert page.read() == (dist/"zh-cn"/(slug+".html")).read_bytes()

    prior = HERE/"record-weights-ordinary-width.json"
    reference = read(prior)
    catalog = ROOT/"docs/.vitepress/theme/data/catalog.json"
    assert reference["catalog"] == digest(catalog)
    slugs = [p["slug"] for p in read(catalog) if p["kind"] in ("course","lab","model","paper")]
    assert len(slugs) == 538
    result = dict(commit=commit, catalog=digest(catalog), checker=digest(Path(__file__)), reference=digest(prior))
    config = json.dumps(dict(base=base, ids=slugs, css=""))
    for name, key in [("layout","layout"), ("math","inline")]:
        template = HERE / ("record-weights-" + name + ".js")
        script = ROOT / "tmp" / f"heading-return-{mode}-{name}.js"
        script.write_text(template.read_text("utf8").replace("__CONFIG__", config), encoding="utf8")
        data = import_module("kimi-sparse").exercise(cli, script)
        data["checker"] = digest(template)
        assert data == reference[key], key
        assert data["view"] == 320 and data["content"] == 272 and not data["totals"][0]["bad"]
        result[key] = dict(checker=data["checker"], pages=len(data["rows"]), matches_by_page=True,
                           totals=data["totals"], view=data["view"], content=data["content"])
        print(mode,key,data["totals"],flush=True)
    if not regular:
        assert result == read(HERE/"heading-return-ordinary-width.json")
    write(HERE / f"heading-return-{mode}-width.json",result)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    verify(*sys.argv[1:])
