"""Derive chapter-specific evidence harnesses; this preparation is not a UI test."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
names = [
    "build-application-sparse.py", "start-application-sparse-browser.py",
    "browser-sparse-driver.py", "browser-sparse-inventory.js",
    "browser-sparse-open-solutions.py", "browser-sparse-scroll-check.py",
    "browser-sparse-paste-probe.js",
]
for name in names:
    raw = (root / "research" / name).read_text(encoding="utf-8")
    for old, new in [("sparse1506", "dense1507"), ("application-sparse", "application-dense"),
                     ("browser-sparse", "browser-dense"), ("lexical-retrieval", "retrieval-vectors"),
                     ("1506", "1507"), ('["mathCount"] == 26', '["mathCount"] == 35'),
                     ('["displayMath"] == 26', '["displayMath"] == 35')]:
        raw = raw.replace(old, new)
    target = root / "research" / name.replace("sparse", "dense")
    with target.open("xb") as stream:
        stream.write(raw.encode("utf-8"))
    print(target.relative_to(root).as_posix())
