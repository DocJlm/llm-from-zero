"""Prepare the prior bounded UI harness; live DOM evidence is checked before interaction."""
from pathlib import Path

root=Path(__file__).resolve().parents[1]
research=root/"research"
for suffix in ["driver.py","inventory.js","open-solutions.py","scroll-check.py","paste-probe.js"]:
    text=(research/("browser-index-"+suffix)).read_text(encoding="utf-8")
    for a,b in [("browser-index","browser-sparse"),("application-index","application-sparse"),
                ("index1505","sparse1506"),("1505","1506"),
                ("/15-applications/traceable-index","/15-applications/lexical-retrieval"),
                ('inventory["mathCount"] == 18 and inventory["displayMath"] == 5',
                 'inventory["mathCount"] == 26 and inventory["displayMath"] == 26')]:
        text=text.replace(a,b)
    with (research/("browser-sparse-"+suffix)).open("xb") as stream:
        stream.write(text.encode("utf-8"))
text=(research/"start-application-index-browser.py").read_text(encoding="utf-8")
text=text.replace("index1505","sparse1506").replace("application-index","application-sparse")
text=text.replace("/15-applications/traceable-index","/15-applications/lexical-retrieval")
with (research/"start-application-sparse-browser.py").open("xb") as stream:
    stream.write(text.encode("utf-8"))
print("Prepared new sparse1506 session helpers; no browser actions performed.")
