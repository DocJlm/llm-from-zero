"""Fetch bounded primary sources into ignored snapshots; no source code execution."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / ".references/application-rag-eval-sources"
DEST.mkdir(parents=True, exist_ok=True)


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "llm-from-zero/research-reading"})
    with urllib.request.urlopen(request, timeout=50) as response:
        raw = response.read(16 * 1024 * 1024 + 1)
        if len(raw) > 16 * 1024 * 1024:
            raise ValueError("bounded source too large")
        return raw, response.geturl()


def save(name, url):
    path = DEST / name
    if path.exists():
        raise FileExistsError(path)
    raw, final_url = fetch(url)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)
    return {"path": path.relative_to(ROOT).as_posix(), "url": url, "final_url": final_url,
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


pin = save("trec_eval-main-commit.json", "https://api.github.com/repos/usnistgov/trec_eval/commits/main")
revision = json.loads((ROOT / pin["path"]).read_bytes())["sha"]
assert len(revision) == 40
jobs = [
    ("ragas-2024.eacl-demo.16.pdf", "https://aclanthology.org/2024.eacl-demo.16.pdf"),
    ("ragas-2024.eacl-demo.16.html", "https://aclanthology.org/2024.eacl-demo.16/"),
]
for page in ("evaluation-of-ranked-retrieval-results-1", "evaluation-of-unranked-retrieval-sets-1",
             "assessing-relevance-1", "information-retrieval-system-evaluation-1"):
    jobs.append(("irbook-" + page + ".html", "https://nlp.stanford.edu/IR-book/html/htmledition/" + page + ".html"))
for name in ("README", "m_recall.c", "m_recip_rank.c", "m_ndcg_cut.c", "form_res_rels.c", "get_trec_results.c"):
    jobs.append(("trec_eval/" + name, f"https://raw.githubusercontent.com/usnistgov/trec_eval/{revision}/{name}"))
records, errors = [pin], []
with ThreadPoolExecutor(max_workers=4) as pool:
    tasks = [(name, url, pool.submit(save, name, url)) for name, url in jobs]
    for name, url, task in tasks:
        try:
            records.append(task.result())
        except Exception as error:
            errors.append({"name": name, "url": url, "error": type(error).__name__ + ": " + str(error)})
result = {"date": datetime.now(timezone.utc).isoformat(), "trec_eval_revision": revision,
          "files": records, "errors": errors,
          "reading_status": "downloaded_only; each body/figure/code file needs actual reading"}
with (DEST / "acquisition-v1.json").open("xb") as stream:
    stream.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps(result, ensure_ascii=False, indent=2))
