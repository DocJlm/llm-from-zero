"""Prepare bounded UI checks from the already reviewed 1504 harness.

No browser interaction occurs here. Target-specific selectors are checked against
the new page's live inventory before they are used.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research"
for name in ["driver.py", "inventory.js", "open-solutions.py", "scroll-check.py", "paste-probe.js"]:
    source = RESEARCH / ("browser-tools-" + name)
    text = source.read_text(encoding="utf-8")
    text = text.replace("tools1504", "index1505").replace("1504", "1505")
    text = text.replace("application-tools", "application-index").replace("browser-tools", "browser-index")
    text = text.replace("/15-applications/limited-tools", "/15-applications/traceable-index")
    text = text.replace('inventory["mathCount"] == 29 and inventory["displayMath"] == 7',
                        'inventory["mathCount"] == 18 and inventory["displayMath"] == 5')
    with (RESEARCH / ("browser-index-" + name)).open("xb") as stream:
        stream.write(text.encode("utf-8"))
print("Prepared new-session driver, inventory, disclosure and keyboard-scroll checks.")
