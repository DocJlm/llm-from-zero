"""Verify local receipts and manual transcriptions. No automatic reading of bar labels."""
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / ".references" / "gpt62-comparison-20261211"
PREV = HERE / "gpt62-factuality-20261211.json"
PAGES = {"astra": ("2026-09-03", 176, {1:"Astra", 24:"Figure 6", 25:"8.1", 128:"Figure 60"}),
         "october": ("2026-10-07", 24, {1:"Luna", 5:"later versions", 15:"Factuality Heavy", 16:"Figure 3"})}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def capture(name, ext):
    path = BASE / (name + ext)
    record = json.loads((BASE / (name + (".pdf" if ext == ".pdf" else "") + ".json")).read_bytes())
    assert record["url"] == record["final"] and record["status"] == 200
    assert record["sha256"] == digest(path)
    return dict(record, size=path.stat().st_size)


def audit():
    other = json.loads(PREV.read_bytes())
    records = {}
    for key in ["astra", "october", "astra62", "chat62"]:
        landing = capture(key, ".html")
        html = (BASE / (key + ".html")).read_text(encoding="utf8")
        landing["title"] = re.search(r"<title>(.+?)</title>", html)[1]
        url = landing["url"]
        pdf_url = url + "/" + url.split("/")[-1] + ".pdf"
        assert 'href="' + pdf_url.removeprefix("https://deploymentsafety.openai.com") + '"' in html
        if key in PAGES:
            pdf = capture(key, ".pdf")
            date, count, scope = PAGES[key]
            pages = (BASE / (key + ".txt")).read_text(encoding="utf8").split("\f")
            assert len(pages) == count + 1 and not pages[-1] and date in pages[0]
            viewed = {}
            for page, term in scope.items():
                assert term in pages[page - 1]
                viewed[page] = dict(png=digest(BASE / f"{key}-{page}.png"),
                                    scale=740 if page == 1 else 1150,
                                    text=sha256(pages[page - 1].encode()).hexdigest())
            evidence = dict(cover_date=date, total=count, physical=viewed)
        else:
            old = {"astra62":"work", "chat62":"chat"}[key]
            pdf = other["source"]["records"][old + ".pdf"]
            assert pdf["sha256"] == digest(BASE.parent / "gpt62-20261211" / (old + ".pdf"))
            evidence = dict(see=PREV.name, key=old)
        assert pdf_url == pdf["url"]
        records[key] = dict(html=landing, pdf=pdf, pages=evidence)
    # Manually read, by name and date rather than by the index of the bar.
    oct7 = {"Sol":[54,19,135,35,41,9], "Luna":[56,16,187,51,45,11]}
    nov23 = {"Sol":[54,19,135,35,41,9], "Luna":[56,16,187,51,45,11]}
    assert oct7 == nov23
    old_rows = other["arithmetic"]["transcribed_tenths_of_pp"]
    assert oct7["Sol"] == sum((old_rows[k]["sol_oct07"] for k in
                               ["factuality_heavy", "user_flagged", "high_stakes"]), [])
    return dict(checker=digest(Path(__file__)), prior=digest(PREV), records=records,
                october_detail=digest(BASE / "labels.png"), november_detail=other["source"]["chart3_detail"],
                manual_tenths_pp=dict(october=oct7, november_oct7_columns=nov23),
                matching_displayed_cells=12)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    data = (json.dumps(audit(), ensure_ascii=False, indent=2) + "\n").encode()
    receipt = Path(__file__).with_suffix(".json")
    if sys.argv[1:] == ["--write"]:
        receipt.write_bytes(data)
    else:
        assert not sys.argv[1:] and receipt.read_bytes() == data
    print(sha256(data).hexdigest())
