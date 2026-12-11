"""Check direct study links in the previous and current rendered editions."""
from collections import Counter, defaultdict
from hashlib import sha256
from html import unescape
from importlib import import_module
from pathlib import Path
import json
import re
import subprocess
import sys
from urllib.parse import unquote, urljoin, urlsplit

from part17_reader_zip import ROOT, HERE, digest, read, write

prod = import_module("production-links-20261209")
BASE = "1a6ba44af32e2357384c14aaa93739ebf1e7e7cc"
EDIT = "90093b59087b49fda3b60eb51504581d37823f6d"
BEFORE = HERE / "study-routes-before.json"
AFTER = HERE / "study-routes-passages.json"
SPECIAL = ("model", "paper", "lab")
HEADING = re.compile(r'<h2\b[^>]*\bid="([^"]+)"')
LINK = re.compile(r'\[([^\]]+)\]\(/zh-cn/([a-z0-9/-]+)#([^)]+)\)')


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode("utf8").strip()


def articles(dist):
    """Match context-routes independently. Keep the actual main section for anchor checks."""
    rows = [r for r in read(prod.CATALOG) if r["kind"] != "navigation"]
    urls = {prod.BASE + p["link"]: p["slug"] for p in rows}
    kinds = {p["slug"]: p["kind"] for p in rows}
    edges, bodies, headings = set(), {}, {}
    for url, slug in urls.items():
        raw = (dist / "zh-cn" / (slug + ".html")).read_text("utf8")
        main = re.search(r"<main\b[^>]*>(.*?)</main>", raw, re.S)[1]
        bodies[slug] = main
        headings[slug] = list(map(unescape, HEADING.findall(main)))
        hrefs = [unescape(x) for x in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"', main)]
        hrefs += prod.targets(raw, "prior") + prod.targets(raw, "related")
        for link in hrefs:
            dest = urlsplit(urljoin(url, link))
            peer = urls.get(unquote(dest.path).removesuffix(".html"))
            if not dest.scheme and not dest.netloc and peer and peer != slug:
                edges.add((slug, peer))
    assert len(kinds) == len(urls) == 539
    return kinds, edges, bodies, headings


def snapshot(kinds, edges, headings):
    outbound, inbound = defaultdict(set), defaultdict(set)
    for a, b in edges:
        outbound[a].add(kinds[b])
        inbound[b].add(kinds[a])
    groups = ("course", *SPECIAL)
    def gaps(links):
        return {s: sorted(set(groups) - {k} - links[s]) for s, k in sorted(kinds.items())
                if k in SPECIAL and set(groups) - {k} - links[s]}
    def sha(value):
        return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return dict(catalog=digest(prod.CATALOG), kinds=Counter(kinds.values()), edges=len(edges),
                edges_sha256=sha(sorted(edges)), headings_sha256=sha(headings),
                from_course={k: sum("course" in inbound[s] for s in kinds if kinds[s] == k) for k in SPECIAL},
                outgoing=gaps(outbound), incoming=gaps(inbound))


def baseline(folder):
    old = read(HERE / "record-weights-build.json")
    assert git("rev-parse", BASE + ":docs") == old["docs"]
    assert import_module("context-routes").check(folder) == read(HERE / "record-weights-routes.json")
    kinds, edges, _, headings = articles(folder)
    result = snapshot(kinds, edges, headings)
    assert len(edges) == 3810 and len(result["outgoing"]) == 46
    write(BEFORE, dict(commit=BASE, build=old["commit"], docs=old["docs"], **result))
    print(result["from_course"], len(result["incoming"]))


def passages():
    """Rebuild the reading manifest from the committed insertion-only change."""
    raw = git("diff", "--no-color", "--no-ext-diff", "-U0", BASE, EDIT, "--", "docs/zh-cn")
    rows = []
    for file in raw.split("diff --git ")[1:]:
        slug = re.search(r"^\+\+\+ b/docs/zh-cn/(.*)\.md$", file, re.M)[1]
        assert not re.search(r"^-(?!-- )", file, re.M)
        source = (ROOT / "docs/zh-cn" / (slug + ".md")).read_text("utf8").splitlines()
        added = [line[1:] for line in file.splitlines() if line.startswith("+") and not line.startswith("+++ ")]
        lines = [s for s in added if s]
        assert len(added) == 2 * len(lines)
        for s in lines:
            assert source.count(s) == 1
            index = source.index(s)
            section = sum(l.startswith("## ") for l in source[:index])
            links = LINK.findall(s)
            assert section and links and s.count("](") == len(links)
            rows.append(dict(slug=slug, line=index + 1, section=section,
                             text_sha256=sha256(s.encode()).hexdigest(), links=[list(t) for t in links]))
    assert len(rows) == 140 and len({r["slug"] for r in rows}) == 120
    return rows


def inspect(folder, mode):
    before = read(BEFORE)
    kinds, edges, bodies, headings = articles(folder)
    rows = passages()
    pairs = set()
    for row in rows:
        slug = row["slug"]
        main = bodies[slug]
        section = row["section"]
        starts = list(HEADING.finditer(main))
        row["anchor"] = headings[slug][section-1]
        content = main[starts[section-1].end():starts[section].start() if section < len(starts) else None]
        rendered = re.findall(r'<a\b[^>]*?\bhref="([^"]+)"[^>]*>([^<]+)</a>', content)
        anchors = [(unquote(unescape(url)), unescape(label)) for url, label in rendered]
        for label, target, fragment in row["links"]:
            key = (prod.BASE + "/zh-cn/" + target + "#" + fragment, label)
            assert anchors.count(key) == 1, (slug, row["line"], key)
            assert headings[target].count(fragment) == 1, key
            pair = (slug, target)
            assert pair in edges and pair not in pairs, pair
            pairs.add(pair)
    assert len(pairs) == 208
    # Removing exactly these pairs must recover the old graph including its isolated nodes.
    original = snapshot(kinds, edges - pairs, headings)
    assert all(original[k] == before[k] for k in original)
    current = snapshot(kinds, edges, headings)
    assert current["outgoing"] == current["incoming"] == {}
    result = dict(commit=EDIT, previous_sha256=digest(BEFORE), checker=digest(Path(__file__)),
                  added=len(pairs), revised_pages=Counter(kinds[s] for s in {r["slug"] for r in rows}),
                  directions=Counter(kinds[a] + "->" + kinds[b] for a, b in pairs),
                  **current, passages=rows)
    if mode == "ordinary":
        write(AFTER, result)
    else:
        assert mode == "staged" and result == read(AFTER)
    print(mode, current["edges"], current["from_course"], result["revised_pages"], flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    operation, directory = sys.argv[1:]
    if operation == "baseline":
        baseline(Path(directory))
    elif operation in ("ordinary", "staged"):
        inspect(Path(directory), operation)
    else:
        raise ValueError(operation)
