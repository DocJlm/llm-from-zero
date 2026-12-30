"""Check the experiment records and the actual ZIP members destined for readers."""
from collections import Counter, defaultdict
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from zipfile import ZipFile

from site_release import ROOT, need


def load_checker(name):
    path = ROOT / "scripts" / (name + ".py")
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


records = load_checker("verify-records")
profiles = load_checker("verify-profile-copies")
TABLES = [records.TABLE, profiles.TABLE]


def edition(first, second, rehearsal):
    need(first == second and first in ("author", "reader"), "Inconsistent experiment record versions")
    need(rehearsal or first == "reader", "A release tag requires the reader copies")
    return first


def by_archive(index):
    groups = defaultdict(dict)
    for path, row in index.items():
        item = row.get("copies", {}).get(path)
        if item is None:
            continue
        archive, member = item["archive"], item["member"]
        need(archive.startswith("docs/public/labs/") and archive.endswith(".zip"), "Unexpected archive")
        key = archive.removeprefix("docs/public/")
        need(member.partition("/")[2] == path and member not in groups[key],
             "Ambiguous record in " + key)
        groups[key][member] = row["reader"]
    return groups


def members(stage, release, groups):
    moved = {r["path"]: name for name, r in release.items()}
    results = []
    for path, expected in sorted(groups.items()):
        separate = path in moved
        file = stage / "release" / moved[path] if separate else stage / "pages" / path
        with ZipFile(file) as archive:
            counts = Counter(archive.namelist())
            for name, checksum in expected.items():
                need(counts[name] == 1, "Missing or repeated ZIP member in " + path + ": " + name)
                info = archive.getinfo(name)
                need(not info.is_dir() and info.file_size < 128*1024*1024, "Unexpected record size")
                need(sha256(archive.read(info)).hexdigest() == checksum,
                     "Reader copy differs in " + path + ": " + name)
        results.append(dict(path=path, location="release" if separate else "pages", members=len(expected)))
    return results


def inspect_records(commit, stage, release, rehearsal):
    # Inspect both lists at the same commit even when the checkout omits large reports.
    index = records.table(records.git(ROOT, "show", commit + ":" + records.TABLE))
    contents = records.load(ROOT, commit, index)
    stored = records.verify(index, contents)
    other = profiles.table(profiles.git("show", commit + ":" + profiles.TABLE))
    need(not contents.keys() & other.keys(), "Overlapping record inventories")
    groups = profiles.locate(commit, other)
    copy = profiles.verify(other, profiles.source_bytes(groups))
    version = edition(stored["version"], copy, rehearsal)
    files = members(stage, release, by_archive(other))
    need(len(files) == 3 and sum(row["members"] for row in files) == 34, "Incomplete reader copy inventory")
    return dict(version=version, experimentPaths=stored["paths"], profilePaths=len(other),
                recordTable=records.PIN, profileTable=profiles.PIN, archives=files)
