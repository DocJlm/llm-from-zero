"""Compare utterance and speaker splits. No network access unless --fetch is requested."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import random
import re
import struct
from urllib.error import URLError
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile
import zlib

# Ten invented IDs and frame counts. They are not examples taken from the corpus.
EXAMPLE = [
    ("1-10-0001", 3), ("2-20-0001", 6), ("3-30-0001", 2), ("4-40-0001", 1),
    ("5-50-0001", 4), ("1-10-0002", 2), ("4-40-0002", 3), ("5-50-0002", 2),
    ("2-21-0001", 5), ("5-50-0003", 8),
]
SOURCE = "https://github.com/xraychen/shiny-robot/releases/download/v1.0/libriphone.zip"
SIZE = 478737370
# Half-open byte ranges. The two text members and central directory are sufficient.
RANGES = {
    "text": (6724, 597215, "7668c2182443f0eeb350dae73c11410c0dcd62cee70813655832e4121b004c3c"),
    "directory": (478103140, SIZE, "a6b7adeab27a4e072c7d383669fe496c584eb349ccde3d27118437b299337dc3"),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def speaker(name):
    return int(name.split("-")[0])


def chapter(name):
    return tuple(name.split("-")[:2])


def compare(rows, seed=1337, show_ids=False):
    """Use the input order for utterances and sorted numeric IDs for speaker groups."""
    names = [name for name, _ in rows]
    frames = dict(rows)
    require(len(frames) == len(names), "duplicate utterance")
    require(all(re.fullmatch(r"[1-9]\d*-\d+-\d+", name) for name in names), "bad utterance ID")
    require(all(type(count) is int and count > 0 for count in frames.values()), "invalid frame count")
    people = sorted({speaker(name) for name in names})
    require(len(people) >= 2, "at least two speakers are needed")
    order = names.copy()
    random.Random(seed).shuffle(order)
    cut = int(0.8 * len(order))
    random.Random(seed).shuffle(people)
    known = set(people[:int(0.8 * len(people))])

    def describe(train, valid):
        require(set(train).isdisjoint(valid) and len(train) + len(valid) == len(names)
                and set(train).union(valid) == set(names), "not a partition")
        seen = {speaker(name) for name in train}
        text_ids = {chapter(name) for name in train}
        shared = [name for name in valid if speaker(name) in seen]
        def count(items):
            result = dict(utterances=len(items), speakers=len({speaker(n) for n in items}),
                          frames=sum(frames[n] for n in items))
            if show_ids:
                result["ids"] = items
            return result
        return dict(train=count(train), validation=count(valid),
                    shared_speakers=len(seen & {speaker(n) for n in valid}),
                    known_speaker_utterances=len(shared),
                    known_chapter_utterances=sum(chapter(n) in text_ids for n in valid),
                    known_speaker_frames=sum(frames[n] for n in shared))
    by_row = describe(order[:cut], order[cut:])
    by_person = describe([n for n in names if speaker(n) in known],
                         [n for n in names if speaker(n) not in known])
    require(by_person["shared_speakers"] == 0, "speaker overlap")
    return dict(seed=seed, by_utterance=by_row, by_speaker=by_person)


def verified_part(key, archive=None):
    start, stop, expected = RANGES[key]
    length = stop - start
    if archive is not None:
        require(archive.stat().st_size == SIZE, "wrong archive size")
        with archive.open("rb") as stream:
            stream.seek(start)
            data = stream.read(length)
    else:
        request = Request(SOURCE, headers={"Range":f"bytes={start}-{stop-1}", "Accept-Encoding":"identity"})
        with urlopen(request, timeout=60) as res:
            require(res.status == 206 and res.headers.get("Content-Range") == f"bytes {start}-{stop-1}/{SIZE}",
                    "server did not supply the requested byte range")
            data = res.read(length+1)
    require(len(data) == length and sha256(data).hexdigest() == expected, f"unexpected {key} bytes")
    return data


def from_archive(archive=None):
    directory = verified_part("directory", archive)
    text = verified_part("text", archive)
    # Only inspect two named deflate streams. Never extract paths or load tensor files.
    with ZipFile(BytesIO(directory)) as z:
        entries = z.infolist()
        def lines(key):
            member = z.getinfo(f"libriphone/{key}.txt")
            i = member.header_offset + SIZE - len(directory) - RANGES["text"][0]
            require(i >= 0 and text[i:i+4] == b"PK\x03\x04" and member.compress_type == 8, "bad ZIP header")
            name_size, extra = struct.unpack_from("<HH", text, i+26)
            require(text[i+30:i+30+name_size] == member.filename.encode(), "unexpected member")
            start = i + 30 + name_size + extra
            raw = zlib.decompress(text[start:start+member.compress_size], -15)
            require(len(raw) == member.file_size and zlib.crc32(raw) == member.CRC, "CRC or size mismatch")
            return raw.decode("utf8").splitlines()
        ids = lines("train_split")
        counts = {}
        for line in lines("train_labels"):
            name, *labels = line.split()
            require(name not in counts and labels, "missing or repeated label entry")
            counts[name] = len(labels)
        feature_ids = [Path(q.filename).stem for q in entries
                       if q.filename.startswith("libriphone/feat/train/") and q.filename.endswith(".pt")]
        require(len(ids) == len(counts) == len(feature_ids) and set(ids) == counts.keys() == set(feature_ids),
                "split, labels and feature names disagree")
        return [(n, counts[n]) for n in ids]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--fetch", action="store_true", help="read two verified ranges from the public ZIP")
    source.add_argument("--archive", type=Path, help="read those same ranges from a local copy of libriphone.zip")
    parser.add_argument("--seed", type=int, default=1337)
    args = parser.parse_args()
    sample = not args.fetch and args.archive is None
    try:
        rows = EXAMPLE if sample else from_archive(args.archive)
        output = compare(rows, args.seed, show_ids=sample)
        print(json.dumps(dict(source="example" if sample else "libriphone-v1.0", **output), indent=2))
    except (URLError, OSError, ValueError, BadZipFile, zlib.error) as error:
        parser.exit(1, f"读取失败。{error}\n")
