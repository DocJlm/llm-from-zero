"""对照实验报告核验原件与路径修订版。仅用 Python 标准库，不运行实验。"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile, BadZipFile


ROOT = Path(__file__).resolve().parents[2]
INDEX = Path(__file__).with_name("versions.json")
INDEX_SHA256 = "bef22c79493864035d0bed5f6ceb09e8a8ff8e459183d1b807d2b5dd0b44a7dd"
LABS = {
    "144": ("144-proof-population", "proof-population-v1.zip", "PACKAGE-MANIFEST.json",
            "research/proof-population-online-v1/outside-check.json",
            "a120ec6db0bc3ae09d8919bb49f2b5524f22421fd088d823d120d585c24adc9d"),
    "145": ("145-expert-cache", "expert-cache-v1.zip", "MANIFEST.json",
            "research/expert-cache-lab-v1/portability-check.json",
            "d79a7fe18ba3be056b61ad9a2d1467c0d97a86abf86b2a040f542ef5461f7747"),
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def load_index():
    data = INDEX.read_bytes()
    need(sha(data) == INDEX_SHA256, "核验索引与程序指定的版本不同。")
    return set(json.loads(data)["entries"])


def local(root, name):
    name = name.replace("\\", "/")
    need(":" not in name and all(p not in ("", ".", "..") for p in name.split("/")),
         "请使用从仓库根目录开始的相对路径。")
    path = root / name
    need(path.resolve() == path, "请直接使用实际文件的路径。")
    return path


def identify(index, name, original, actual):
    if actual == original:
        return "original"
    key = sha("\0".join([name, original, actual or "omitted"]).encode("utf-8"))
    if key not in index:
        return "missing" if actual is None else "mismatch"
    return "omitted" if actual is None else "revised"


def check_file(index, root, name, original):
    need(re.fullmatch("[0-9a-fA-F]{64}", original), "需要完整的 64 位十六进制 SHA-256。")
    path = local(root, name)
    name = path.relative_to(root).as_posix()
    try:
        actual = digest(path)
    except FileNotFoundError:
        actual = None
    original = original.lower()
    return {"path": name, "original": original, "actual": actual,
            "status": identify(index, name, original, actual)}


def verify_archive(folder, lab, zip_name, manifest, items):
    """在 ZIP 内逐个核清单，再核站点提供的单文件。"""
    raw = (folder / manifest).read_bytes()
    rows = json.loads(raw)["files"]
    prefix = "" if lab == "144" else folder.name + "/"
    names = {r["path"] for r in rows}
    count = 121 if lab == "144" else 62
    need(len(names) == len(rows) == count - 1 and manifest not in names, "包内清单有缺项或重名。")
    with ZipFile(folder / zip_name) as z:
        expected = {prefix + n for n in names | {manifest}}
        need(len(z.infolist()) == count and set(z.namelist()) == expected, "压缩包成员不符。")
        need(z.read(prefix + manifest) == raw, "包内和包外清单不一致。")
        for row in rows:
            name = row["path"]
            public = name if name in items else name + ".txt"
            data = z.read(prefix + name)
            need(public in items and len(data) == row["bytes"] and sha(data) == row["sha256"]
                 and data == local(folder, public).read_bytes(), "包内文件与清单或单文件不同。")
    return count


def check_lab(index, root, lab):
    folder_name, archive, manifest, record, pin = LABS[lab]
    folder = local(root, "docs/public/labs/" + folder_name)
    sums = local(folder, "SHA256SUMS.txt").read_bytes()
    need(sha(sums) == pin, "下载清单与核验程序指定的版本不同。")
    files = {}
    for line in sums.decode("utf-8").splitlines():
        expected, name = line.split("  ", 1)
        need(name not in files and digest(local(folder, name)) == expected, "下载文件不符或重名 " + name)
        files[name] = expected
    summary = "execution-summary-v1.json"
    need({archive, manifest, summary} <= files.keys(), "缺少压缩包、包内清单或执行摘要。")
    members = verify_archive(folder, lab, archive, manifest, files)
    report = json.loads((folder / summary).read_bytes())
    result = check_file(index, root, record, report["source_record_sha256"])
    if result["status"] not in ("original", "revised"):
        return result
    source = json.loads(local(root, record).read_bytes())
    rows = report["commands" if lab == "144" else "portable_commands"]
    need(source["passed"] is True and len(rows) == len(source["commands"]) == 10, "执行记录不全。")
    for compact, full in zip(rows, source["commands"]):
        need(all(full[k] == v for k, v in compact.items()), "执行摘要与原记录不同。")
    if lab == "144":
        need(report["source_record"] == record and report["archive_sha256"] == files[archive]
             and report["members_verified"] == members, "实验 144 的来源或包记录不符。")
        for key in ("members_verified", "archive_sha256", "commands_succeeded", "byte_identical_outputs",
                    "byte_identical_count", "recreated_training_states"):
            need(report[key] == source[key], "实验 144 的记录不同 " + key)
    else:
        need(source["package_members_verified"] == members
             and report["same_byte_outputs"] == len(source["same_byte_outputs"])
             and report["portable_training_payload_exact"] == source["training_payload_exact"],
             "实验 145 的包或执行记录不符。")
    result.update(lab=lab, members=members, downloads=len(files), commands=len(rows))
    return result


MESSAGES = {
    "original": "原件与给定摘要一致。",
    "revised": "文件与已核对的路径修订版一致，字节与原件不同。",
    "mismatch": "文件与给定摘要不同，也未命中该路径的修订记录。",
    "omitted": "这份原件在核对过的副本中已省略，本地也没有该文件。",
    "missing": "没有找到文件，索引也没有对应的省略记录。",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_subparsers(dest="mode", required=True)
    lab = mode.add_parser("lab", help="一起检查执行摘要、下载包和维护记录")
    lab.add_argument("number", choices=LABS)
    single = mode.add_parser("file", help="按仓库相对路径和原件摘要检查一个文件")
    single.add_argument("path")
    single.add_argument("sha256")
    for group in (lab, single):
        group.add_argument("--accept-revision", action="store_true", help="允许已核对的路径修订版返回成功")
        group.add_argument("--json", action="store_true", help="输出 JSON")
    options = parser.parse_args()
    try:
        index = load_index()
        if options.mode == "lab":
            info = check_lab(index, ROOT, options.number)
        else:
            info = check_file(index, ROOT, options.path, options.sha256)
    except (OSError, ValueError, KeyError, TypeError, BadZipFile) as error:
        parser.error(str(error))
    status = info["status"]
    if options.json:
        print(json.dumps(info, sort_keys=True))
    else:
        print(MESSAGES[status], info["path"])
        print("记录值", info["original"])
        if info["actual"]:
            print("实测值", info["actual"])
        if "members" in info:
            print("核对了 {downloads} 个下载文件、{members} 个包内成员和 {commands} 条命令记录。".format(**info))
        if status == "revised" and not options.accept_revision:
            print("本次要求原件。若只需核对修订版，可在命令末尾加 --accept-revision。")
    if status == "revised":
        return 0 if options.accept_revision else 3
    return {"original": 0, "mismatch": 1, "missing": 2, "omitted": 4}[status]


if __name__ == "__main__":
    sys.exit(main())
