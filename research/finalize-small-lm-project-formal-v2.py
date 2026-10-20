from pathlib import Path
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BASE = "research/small-lm-project-formal-v1/"
OLD = "research/small-lm-project-formal-acceptance-v1.json"
DEST = "research/small-lm-project-formal-acceptance-v2.json"
NOTE = "research/reading/small-lm-project-formal-v1.md"


def raw(p):
    return (ROOT / p).read_bytes()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def obj(p):
    return json.loads(raw(p).decode("utf-8-sig"))


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


assert not (ROOT / DEST).exists()
prior = obj(OLD)
fix = obj(BASE + "eof-correction-v1.json")
assert git("rev-parse", "HEAD").decode().strip() == prior["parent"]
assert fix["rendered_html_identical"] and fix["metadata_equal"]
assert raw(BASE + "course-before-eof.md")[:-1] == raw(fix["path"])
assert sha(raw(fix["path"])) == fix["after"]["sha256"]
for row in prior["files"]:
    if row["path"] == fix["path"]:
        assert sha(raw(BASE + "course-before-eof.md")) == row["sha256"]
    else:
        assert sha(raw(row["path"])) == row["sha256"], row["path"]
for row in obj("research/small-lm-project-build-v1/inputs.json"):
    expected = fix["after"]["sha256"] if row["path"] == fix["path"] else row["sha256"]
    assert sha(raw(row["path"])) == expected
paragraph = f"""**末尾空行修正（最终v2）**：817082暂存检查发现课程第487行末尾空行；a34548仅删除最后一个LF，保留course-before-eof.md及失败说明。正式课程最终{fix['after']['bytes']}B/SHA `{fix['after']['sha256']}`，metadata与Markdown/KaTeX HTML完全相同。生产构建/浏览器检查绑定的是35418B版本，之后只有这一字节格式变化；没有重跑全站或浏览器。最终清单使用formal-acceptance-v2.json，v1与static-v1保留为修正前记录；static-v2记录最终身份，其余产品/实验/下载不变。
"""
with (ROOT / NOTE).open("ab") as f:
    f.write(("\n## 暂存格式检查后补记\n\n" + paragraph).encode())


def prepend(path, text):
    b = raw(path)
    i = b.index(b"\n") + 1
    (ROOT / path).write_bytes(b[:i] + b"\n" + text.encode() + b[i:])


prepend("HANDOFF.md", "> " + paragraph + "\n")
prepend("research/curriculum-independent-research.md", "> " + paragraph + "\n")
with (ROOT / "research/implementation-log.md").open("ab") as f:
    f.write(("\n" + paragraph).encode())
tail = raw("HANDOFF.md").split("下方保留历史迁移记录。".encode(), 1)[1]
assert len(tail) == prior["history_suffix_bytes"]
assert sha(tail) == prior["history_suffix_sha256"]
for p in ["HANDOFF.md", "research/curriculum-independent-research.md"]:
    old = git("show", prior["parent"] + ":" + p)
    assert raw(p).endswith(old[old.index(b"\n") + 1:])
assert raw("research/implementation-log.md").startswith(
    git("show", prior["parent"] + ":research/implementation-log.md"))
assert git("diff", prior["parent"], "--name-only", "--", "labs/121-small-lm-project") == b""
paths = set()
for args in [("diff", prior["parent"], "--name-only", "-z"),
             ("ls-files", "--others", "--exclude-standard", "-z")]:
    paths.update(p for p in git(*args).decode().split("\0") if p)
expected = {r["path"] for r in prior["files"]} | {
    OLD, "research/check-small-lm-project-eof-v1.mjs",
    "research/finalize-small-lm-project-formal-v2.py",
    BASE + "course-before-eof.md", BASE + "eof-correction-v1.json",
    "research/small-lm-project-formal-static-v2.json",
}
assert paths == expected, (paths - expected, expected - paths)
final = {k: v for k, v in prior.items() if k not in ["files", "static"]}
final.update({
    "supersedes": OLD,
    "eof_correction": fix,
    "static": obj("research/small-lm-project-formal-static-v2.json"),
    "files": [{"path": p, "bytes": len(raw(p)), "sha256": sha(raw(p))} for p in sorted(paths)],
})
with (ROOT / DEST).open("xb") as f:
    f.write((json.dumps(final, ensure_ascii=False, indent=2) + "\n").encode())
print(json.dumps({"files_before_receipt": len(paths), "course_bytes": fix["after"]["bytes"],
                  "rendered_html_unchanged": True, "goal": "active"}))
