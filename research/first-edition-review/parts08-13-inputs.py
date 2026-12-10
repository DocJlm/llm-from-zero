"""Reconcile historical chapter-run receipts with the committed pages and primary reader ZIPs."""
from hashlib import sha256
import re
import subprocess

from part17_reader_zip import HERE, ROOT, digest, read, write


LATER_BUILDS = {
    901: "output-head-count", 902: "budget-replay", 1006: "kimi-sparse", 1109: "mimo-evidence",
    1202: "part12-recompute", 1204: "part12-profiling", 1206: "part12-recompute", 1215: "resume-cursor",
    1306: "integer-accumulator", 1310: "client-queue", 1311: "client-queue",
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def fences(raw):
    return re.findall(rb"^(\x60{3,}|~{3,})([^\r\n]*)\r?\n(.*?)^\1[ \t]*\r?$", raw, re.M | re.S)


def original(page, known, receipt_commit):
    candidate = subprocess.run(["git", "show", receipt_commit + ":" + page], cwd=ROOT, capture_output=True)
    if candidate.returncode == 0 and sha256(candidate.stdout).hexdigest() == known:
        return receipt_commit, candidate.stdout
    for rev in git("log", "--format=%H", "--", page).decode().splitlines():
        proc = subprocess.run(["git", "show", rev + ":" + page], cwd=ROOT, capture_output=True)
        if proc.returncode == 0 and sha256(proc.stdout).hexdigest() == known:
            return rev, proc.stdout
    raise ValueError("No historical chapter matched the recorded SHA-256: " + page)


def compare():
    output = []
    for part in range(8, 14):
        stem = f"part{part:02}"
        notes = HERE / (stem + ("-replay.json" if part == 8 else "-listings.json"))
        stored = read(notes)
        records = stored["pages"] if isinstance(stored, dict) else stored
        previous = {row["number"]: row for row in records}
        receipt_commit = git("log", "-1", "--format=%H", "--", notes.relative_to(ROOT).as_posix()).decode().strip()
        folder, = (ROOT / "docs/zh-cn/course").glob(f"{part:02}-*")
        chapters, links = [], set()
        for path in sorted(folder.glob("*.md")):
            raw = path.read_bytes()
            number = int(re.search(rb"^order: (\d+)\r?$", raw, re.M)[1])
            row = previous[number]
            known, = [row[k] for k in ("sha256", "page_sha256", "source_sha256") if k in row]
            current = sha256(raw).hexdigest()
            name = path.relative_to(ROOT).as_posix()
            chapter = dict(number=number, file=name, recorded_sha256=known, current_sha256=current,
                           recorded_runs=len(row["runs"]), same_page=current == known)
            if current != known:
                revision, old = original(name, known, receipt_commit)
                a, b = fences(old), fences(raw)
                chapter.update(matched_revision=revision, old_fences=len(a), current_fences=len(b), same_fences=a == b)
                if number in LATER_BUILDS:
                    later = HERE / (LATER_BUILDS[number] + "-build.json")
                    built = read(later)["commit"]
                    at_build = git("show", built + ":" + name)
                    chapter.update(later_build=later.name, later_commit=built,
                                   same_page_as_later_build=sha256(at_build).hexdigest() == current)
            chapters.append(chapter)
            links.update(re.findall(r"\]\((/labs/[^)#\s]+\.zip)\)", raw.decode()))
        assert {c["number"] for c in chapters} == set(previous)
        bundle = read(HERE / (stem + "-bundle.json"))
        name = bundle.get("archive") or bundle["path"]
        archive = ROOT / name
        actual = digest(archive)
        assert any(name.endswith(link) for link in links)
        downloads = {s: digest(ROOT / "docs/public" / s.lstrip("/")) for s in sorted(links)}
        output.append(dict(part=part, receipt=notes.name, receipt_sha256=digest(notes), receipt_commit=receipt_commit,
                           primary_archive=name, archived_sha256=bundle["sha256"], current_archive_sha256=actual,
                           same_archive=actual == bundle["sha256"], direct_downloads=downloads,
                           chapters=sorted(chapters, key=lambda c: c["number"])))
    return output


if __name__ == "__main__":
    rows = compare()
    write(HERE / "parts08-13-inputs.json", dict(tree=git("rev-parse", "HEAD:docs").decode().strip(), parts=rows))
    for row in rows:
        print(row["part"], len(row["chapters"]), row["same_archive"],
              [(c["number"], c["same_fences"]) for c in row["chapters"] if not c["same_page"]])
