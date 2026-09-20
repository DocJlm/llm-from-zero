"""Acquire only explicitly allowed small Qwen3 initial-family files, never weights."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT/".references/huggingface/Qwen/qwen3-initial"
MANIFEST = ROOT/"research/manifests/qwen3-initial-files.json"
MODELS = ["Qwen3-0.6B","Qwen3-1.7B","Qwen3-4B","Qwen3-8B","Qwen3-14B",
          "Qwen3-32B","Qwen3-30B-A3B","Qwen3-235B-A22B"]
SMALL = ["README.md","config.json","generation_config.json","tokenizer_config.json"]
LIMIT = 30*1024*1024


def fetch(url):
    response = requests.get(url, timeout=90)
    response.raise_for_status()
    if len(response.content) > LIMIT:
        raise ValueError("file exceeds explicit small-file limit")
    return response


def main():
    previous = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else None
    locked = {item["model"]: item for item in previous["models"]} if previous else {}
    output = {"acquired_utc":datetime.now(timezone.utc).isoformat(),
              "scope":"initial 2025 named family, latest observed repository commit locked at acquisition; not necessarily launch-day files",
              "no_weights":True,"models":[]}
    for name in MODELS:
        repo = "Qwen/"+name
        if name in locked:
            sha = locked[name]["commit"]
            history = locked[name]["history"]
            siblings = locked[name]["upstream_file_names"]
        else:
            info = fetch("https://huggingface.co/api/models/"+repo).json()
            sha = info["sha"]
            siblings = [row["rfilename"] for row in info["siblings"]]
            history = [{"commit":row["id"],"date":row["date"],"title":row["title"]}
                       for row in fetch("https://huggingface.co/api/models/"+repo+"/commits/main").json()]
        directory = DEST/name/sha
        directory.mkdir(parents=True,exist_ok=True)
        row = {"model":name,"repository":repo,"commit":sha,"history":history,
               "upstream_file_names":siblings,"files":[]}
        for filename in SMALL+(["tokenizer.json"] if name == "Qwen3-0.6B" else []):
            url = f"https://huggingface.co/{repo}/resolve/{sha}/{filename}"
            target = directory/filename
            raw = target.read_bytes() if target.exists() else fetch(url).content
            if not target.exists():
                target.write_bytes(raw)
            row["files"].append({"path":target.relative_to(ROOT).as_posix(),"url":url,
                                 "bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
                                 "reading_status":"acquired_not_read"})
        config = json.loads((directory/"tokenizer_config.json").read_text(encoding="utf-8"))
        template = config["chat_template"]
        (directory/"chat_template.extracted.jinja").write_text(template,encoding="utf-8")
        row["extracted_template"] = {"source":"tokenizer_config.json:chat_template",
                                    "sha256":hashlib.sha256(template.encode()).hexdigest(),
                                    "path":(directory/"chat_template.extracted.jinja").relative_to(ROOT).as_posix()}
        output["models"].append(row)
        MANIFEST.write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(name,sha,flush=True)


if __name__ == "__main__":
    main()
