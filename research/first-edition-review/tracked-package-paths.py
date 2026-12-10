"""Check current Git paths and ZIP member names before moving a private book to a public repository."""
import subprocess
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, write

EXCLUDED = {".references","node_modules",".pytest_cache","__pycache__",".ipynb_checkpoints",".playwright-cli",".git"}
PRIVATE_NAMES = {".env",".netrc",".npmrc","id_rsa","id_ed25519","id_ecdsa","id_dsa"}


def flags(name):
    parts = name.replace("\\","/").lower().rstrip("/").split("/")
    leaf = parts[-1]
    reasons = []
    if any(p in EXCLUDED or p==".venv" or p.startswith(".venv-") for p in parts):
        reasons.append("excluded directory")
    if leaf in PRIVATE_NAMES or (leaf.startswith(".env.") and leaf!=".env.example"):
        reasons.append("local configuration or key filename")
    if ".." in parts or name.startswith(("/","\\")):
        reasons.append("nonlocal path")
    return reasons


def run():
    head = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    command = ["git","ls-tree","-r","-z","--name-only",head]
    paths = [p.decode("utf8") for p in subprocess.check_output(command,cwd=ROOT).split(b"\0") if p]
    hits = {p:found for p in paths if (found:=flags(p))}
    archives = [p for p in paths if p.lower().endswith(".zip")]
    assert not subprocess.check_output(["git","status","--porcelain","--","*.zip"],cwd=ROOT)
    nested = {}
    zip_hits = {}

    def inspect(archive, label):
        members = archive.infolist()
        count = len(members)
        for member in members:
            reasons = flags(member.filename)
            if reasons:
                zip_hits.setdefault(label,{})[member.filename] = reasons
            if member.filename.lower().endswith(".zip"):
                child = label+"!"+member.filename
                with archive.open(member) as raw, ZipFile(raw) as embedded:
                    nested[child] = len(embedded.infolist())
                    count += inspect(embedded,child)
        return count

    count = 0
    for path in archives:
        with ZipFile(ROOT/path) as archive:
            count += inspect(archive,path)
    return dict(commit=head,tracked_paths=len(paths),checked_zips=len(archives),members=count,
                path_matches=hits,zip_matches=zip_hits,nested_zip_entries=nested,
                scope="Committed paths and ZIP member names, including nested ZIPs. No scan of file bodies, other archive formats or Git history.")


if __name__=="__main__":
    record=run()
    write(HERE/"tracked-package-paths.json",record)
    print(record["tracked_paths"],record["checked_zips"],record["members"],len(record["path_matches"]),
          len(record["zip_matches"]),len(record["nested_zip_entries"]))
