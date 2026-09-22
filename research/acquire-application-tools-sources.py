"""Download fixed public source snapshots; acquisition does not mark them read."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.error
import urllib.request

SOURCES = [
    ("openai-function-calling", "https://developers.openai.com/api/docs/guides/function-calling",
     ".references/application-tools-protocol/openai-function-calling.raw"),
    ("claude-handle-tool-calls", "https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls",
     ".references/application-tools-protocol/claude-handle-tool-calls.raw"),
    ("toolformer-neurips2023", "https://proceedings.neurips.cc/paper_files/paper/2023/file/d842425e4bf79ba039352da0f658a906-Paper-Conference.pdf",
     ".references/application-tools-toolformer/paper.pdf"),
]


def acquire(item):
    key, url, name = item
    path = Path(name)
    if path.exists():
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    result = {"id": key, "url": url, "path": name,
              "retrieved_utc": datetime.now(timezone.utc).isoformat(),
              "reading_status": "not_read_by_acquisition"}
    request = urllib.request.Request(url, headers={
        "User-Agent": "llm-from-zero-source-research/1.0",
        "Accept": "application/pdf" if name.endswith(".pdf") else "text/markdown,text/html;q=0.8",
    })
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read()
            result.update({"final_url": response.url, "status": response.status,
                           "content_type": response.headers.get("Content-Type")})
        with path.open("xb") as stream:
            stream.write(raw)
        result.update({"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
    except (urllib.error.URLError, OSError) as exc:
        result["error"] = str(exc)
    return result


def main():
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(acquire, SOURCES))
    path = Path(".references/application-tools-protocol/acquisition.json")
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(results, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
