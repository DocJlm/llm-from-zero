"""Find review candidates in the approved catalog without inferring technical acceptance."""
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
import re
from part17_reader_zip import digest, read, write, ROOT


def arxiv(url):
    parsed = urlsplit(url)
    if parsed.hostname == "arxiv.org":
        m = re.fullmatch(r"/(?:abs|html|pdf)/([0-9]{4}\.[0-9]{4,5}v[0-9]+)(?:\.pdf)?",parsed.path)
        if m:
            return m[1]


def classify(page):
    original = page["originalUrl"]
    for s in page["sources"]:
        if original == s["url"]:
            return "exact", s["url"]
    for s in page["sources"]:
        if arxiv(original) and arxiv(original) == arxiv(s["url"]):
            return "same_arxiv_version",s["url"]
        if original.startswith("https://aclanthology.org/") and original.removesuffix("/") + ".pdf" == s["url"]:
            return "acl_landing_pdf",s["url"]
        if original.startswith("https://huggingface.co/blog/") and re.fullmatch(
            r"https://github.com/huggingface/blog/blob/[a-f0-9]{40}/"+re.escape(original.split("/")[-1])+r"\.md",s["url"]):
            return "blog_slug_and_pinned_file",s["url"]
    return "unmatched", None


if __name__ == "__main__":
    catalog = ROOT/"docs/.vitepress/theme/data/catalog.json"
    idx = {p["id"]:p for p in read(catalog)}
    records, kinds, grouped = [], Counter(), Counter()
    for page in idx.values():
        kind = page["kind"]
        if kind not in ("model","paper"):
            continue
        kinds[kind] += 1
        targets = page["related"]
        row = dict(id=page["id"],slug=page["slug"],kind=kind,
                   checked_field=(page.get("sourceChecked") or "")[:10],
                   sources=len(page["sources"]),direct_lab=[k for k in targets if idx[k]["kind"]=="lab"],
                   has_code=bool(page.get("code")),
                   related_counterparts=[k for k in targets if idx[k]["kind"] in ({"paper","model"}-{kind})])
        if kind=="paper":
            key, url = classify(page)
            row.update(original=page["originalUrl"],relation=key,source_url=url)
            grouped[key] += 1
        else:
            row.update(family=page["family"],versions=len(page["versions"]))
        records.append(row)
    def missing(field):
        return [r["id"] for r in records if not r[field]]
    report = dict(scope="只核对目录字段和 related 出口。未计正文、先修、反向链接或间接路径。地址形式相符不能证明内容相同、已读或仍有效。日期字段缺失也不能推断没有研究记录。",
                  catalog_sha256=digest(catalog),kinds=kinds,original_forms=grouped,
                  missing_date_field=missing("checked_field"),no_direct_lab=missing("direct_lab"),
                  no_related_counterpart=missing("related_counterparts"),rows=records)
    write(Path(__file__).with_suffix(".json"),report)
    print(kinds,grouped)
    for key in ("missing_date_field","no_direct_lab","no_related_counterpart"):
        print(key,len(report[key]),Counter(idx[n]["kind"] for n in report[key]))
