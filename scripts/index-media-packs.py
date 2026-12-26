"""Identify byte-for-byte copies of standalone teaching materials in current ZIPs.
Only first-level ZIP entries of the seven listed formats participate. Never run a member.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'docs/public'
DEST = ROOT / 'docs/.vitepress/media-packs.json'
FORMATS = {'.png', '.svg', '.wav', '.flac', '.mp4', '.rgb', '.f32'}
SUMS = PUBLIC / 'labs/archive-checksums.txt'


def digest(data):
    return sha256(data).hexdigest()


def index():
    sources = defaultdict(list)
    formats = Counter()
    inventory = []
    for file in sorted((f for f in PUBLIC.rglob('*') if f.suffix.lower() in FORMATS),
                       key=lambda f: f.relative_to(PUBLIC).as_posix()):
        assert file.is_file() and not file.is_symlink() and file.resolve().is_relative_to(PUBLIC)
        name = file.relative_to(PUBLIC).as_posix()
        raw = file.read_bytes()
        key = digest(raw)
        if sources[key]:
            assert (PUBLIC / sources[key][0]).read_bytes() == raw
        sources[key].append(name)
        formats[file.suffix] += 1
        inventory.append(f'{name}\t{len(raw)}\t{key}\n')

    owners = defaultdict(set)
    seen = set()
    entries = hits = 0
    lines = SUMS.read_text('utf8').splitlines()
    for line in lines:
        check, path = line.split('  ', 1)
        file = PUBLIC / path
        assert check not in seen and file.resolve().is_relative_to(PUBLIC / 'labs')
        assert file.suffix == '.zip' and digest(file.read_bytes()) == check, path
        seen.add(check)
        with ZipFile(file) as archive:
            assert len(archive.namelist()) == len(set(archive.namelist()))
            for item in archive.infolist():
                if item.is_dir() or Path(item.filename).suffix.lower() not in FORMATS:
                    continue
                assert item.file_size < 256 * 1024**2
                entries += 1
                raw = archive.read(item)
                key = digest(raw)
                if key in sources:
                    assert (PUBLIC / sources[key][0]).read_bytes() == raw
                    owners[check].add(key)
                    hits += 1
    output = dict(files=len(inventory), distinct=len(sources), formats=dict(formats),
                  inventory=digest(''.join(inventory).encode()), checksums=digest(SUMS.read_bytes()),
                  archives={k:sorted(v) for k,v in sorted(owners.items())})
    counts = dict(files=len(inventory), distinct=len(sources),
                  repeated=sum(len(v)>1 for v in sources.values()),
                  copies=sum(len(v)-1 for v in sources.values()),
                  archives=len(lines), matchingArchives=len(owners), examined=entries,
                  matchingMembers=hits, matchingDigests=len(set().union(*owners.values())))
    return output, counts


def main():
    parser = ArgumentParser()
    parser.add_argument('--write', action='store_true', help='Regenerate the media-to-ZIP map.')
    opt = parser.parse_args()
    mapping, counts = index()
    rendered = (json.dumps(mapping, ensure_ascii=False, indent=2) + '\n').encode()
    if opt.write:
        DEST.write_bytes(rendered)
    assert DEST.read_bytes() == rendered, 'Review the material changes, then use --write.'
    print(json.dumps(dict(**counts, index=digest(rendered))))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    main()
