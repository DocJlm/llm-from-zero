"""Check the classroom lookup pages and run the reader's commands from a real download."""
import argparse
from importlib import import_module
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, read, write, digest

NAME = "room-budgets"
COMMIT = "68b58f0b08bac5556fc2c3c023be8d7fb6dbfc7b"
LAB = Path("labs/119-failure-evidence/output-budget")
PUBLIC = ROOT/"docs/public/labs/room-budgets/room-budgets.zip"
WEB = ROOT/"docs/.vitepress/theme/data/room-budgets.json"
sys.path.insert(0, str(ROOT/LAB))
from inspect_pairs import inspect


def need(ok, message):
    if not ok:
        raise ValueError(message)


def execute(cwd, args, status=0):
    result = subprocess.run([sys.executable, "-B", "-X", "utf8", *map(str,args)], cwd=cwd,
                            capture_output=True, encoding="utf8", timeout=80)
    need(result.returncode == status, (result.returncode, result.stderr[-360:]))
    return result


def offline(archive):
    manifest = read(HERE/"room-budgets-bundle.json")
    rows, summary = inspect()
    need(digest(archive) == digest(PUBLIC) == manifest["sha256"], "download hash")
    with TemporaryDirectory() as temp, ZipFile(archive) as z:
        directory = Path(temp).resolve()
        need(z.testzip() is None and len(z.namelist()) == len(set(z.namelist())) == 75, "members")
        need(all(directory in (directory/name).resolve().parents for name in z.namelist()), "paths")
        z.extractall(directory)
        base = directory/"room-budgets"
        for relative, expected in manifest["members"].items():
            need(digest(base/relative) == expected, relative)
        command = LAB/"inspect_pairs.py"
        need(json.loads(execute(base,[command]).stdout) == summary, "reader summary")
        model = json.loads(execute(base,[LAB/"study.py","replay"]).stdout)
        need(model["short_limits"] == model["limits_to_delivered"] == 17 and model["limits_to_joint_success"] == 0,
             "collector replay")
        for row in rows:
            text = execute(base,[command,"--question",row["id"]]).stdout
            need(row["question"] in text and f"依据第 {row['cite']} 段" in text, row["id"])
            for answer in row["outputs"]:
                need(answer["text"] in text and f"上限 {answer['cap']}，实际 {answer['count']}" in text, row["id"])
        attempts = base/"research/reading/room-budget-20261212/attempts"
        item = attempts/"06-N02-128.json"
        original = item.read_bytes()
        data = json.loads(original)
        data["body"] = data["body"].replace("346", "347", 1)
        item.write_bytes(json.dumps(data).encode())
        negative = execute(base,[command],1)
        need("Evidence differs" in negative.stderr and not negative.stdout, "changed response")
        item.write_bytes(original)
        recovered = json.loads(execute(base,[command]).stdout)
        need(recovered == summary, "restored")
    return dict(sha256=manifest["sha256"], members=len(manifest["members"]), printed=len(rows),
                failed_after_change=True, restored=True, summary=summary)


def static(mode, work):
    folder = work/"normal"
    if mode == "staged":
        staged, = work.glob("pages-*")
        stage = import_module("joint-evidence-stage")
        stage.RECEIPT = HERE/"room-budgets-stage.json"
        record = stage.verify(staged)
        need(record["commit"] == COMMIT and not record["uploaded"], "stage")
        folder = staged/"pages"
    links = import_module("production-links-20261209")
    links.DIST = folder
    current = links.check()
    current["build"] = COMMIT
    need(current["page_count"] == 546 and not current["mismatches"] and not current["unresolved_body_targets"], current["mismatches"])
    assets = import_module("shelf-edition-assets").audit(folder, read(links.CATALOG))
    pages = assets.pop("pages")
    need(len(pages)==546, "assets")
    output_zip = folder/PUBLIC.relative_to(ROOT/"docs/public")
    need(digest(output_zip)==digest(PUBLIC), "compiled ZIP")
    page = (folder/"zh-cn/labs/failure-evidence.html").read_text("utf8")
    need('id="paired-output-budgets"' in page and "第 8 个词元" in page and "room-budgets.zip" in page, "lesson")
    need(read(WEB)==inspect()[0],"selector dataset")
    from hashlib import sha256
    report=dict(links=current, assets=assets, bundle=digest(output_zip), web=digest(WEB),
                ordered_tex_images=sha256(json.dumps(pages, sort_keys=True).encode()).hexdigest())
    if mode == "staged":
        need(report==read(HERE/"room-budgets-ordinary-static.json"),"ordinary vs staged")
    write(HERE/f"room-budgets-{mode}-static.json", report)
    print(current["body_local_links"], assets["counts"], flush=True)


def browser(mode, work, port, cli):
    output = work/("reader-"+mode)
    output.mkdir(exist_ok=True)
    source = HERE/"room-budgets-reader.js"
    config = dict(root=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/",folder=output.as_posix(),rows=inspect()[0])
    temp = ROOT/"tmp"/f"room-budgets-{mode}-reader.js"
    temp.write_bytes(source.read_text("utf8").replace("__CONFIG__",json.dumps(config)).encode())
    result = import_module("kimi-sparse").exercise(cli,temp)
    need(not result["errors"] and len(result["checks"])==3, result)
    need(all(r["inspected"]==48 and r["layouts"]==72 for r in result["checks"]), "rows and font sizes")
    result.update(build=COMMIT, checker=digest(Path(__file__)), script=digest(source),
                  offline=offline(output/"room-budgets.zip"),
                  screenshots={str(w):digest(output/f"responses-{w}.png") for w in (320,390,1280)})
    if mode=="staged":
        regular=read(HERE/"room-budgets-ordinary-reader.json")
        need(result["checks"]==regular["checks"] and result["offline"]==regular["offline"], "browser mismatch")
    write(HERE/f"room-budgets-{mode}-reader.json", result)
    print(mode, result["checks"], result["offline"]["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["ordinary","staged","archive"])
    parser.add_argument("--port", type=int)
    parser.add_argument("--cli")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Enable assertions for imported checks")
    if args.mode == "archive":
        print(offline(PUBLIC))
    else:
        work = Path(os.environ["LLM_BOOK_REVIEW_DIR"]).resolve(strict=True)
        need(read(HERE/"room-budgets-build.json")["commit"] == COMMIT, "build")
        if args.cli:
            need(args.port, "preview port")
            browser(args.mode,work,args.port,args.cli)
        else:
            static(args.mode,work)
