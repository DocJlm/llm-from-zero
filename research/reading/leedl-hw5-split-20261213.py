"""Reproduce the translation split, using only the pinned local copies and CPU."""
import ast
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import random
import re
import sys
import tarfile
from tempfile import TemporaryDirectory
import unicodedata

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXT = ROOT / ".references/leedl-translation-20261213"
LEDGER = ROOT / "research/manifests/leedl-hw5-split-20261213.json"
COURSE = ROOT / ".references/leedl-spm-fit-20261210/course-notebook.response"
LOCAL = ROOT / ".references/datawhalechina/leedl-tutorial/Homework/HW5_seq2seq/HW05_seq2seq.ipynb"
RAW = "d1db6bd5a3637c2b184d640299f3bcfac111bd48bf245327470270f05830b7f0"
PINS = {
    "Vento1997-ted2020.tgz": RAW,
    "brantjao-ted2020.tgz": RAW,
    "Vento1997-test.tgz": "824a98271592b1a119bacfa73d773d5c93f6f2b6f21982414d121ef6cd0d2633",
    "brantjao-test.tgz": "680d728cb3519480d564210c09922b7105c41faf45789073aa070d192d9e2a62",
}
SEED = 73


def text(cell):
    return "".join(cell["source"])


def saved(cells, i):
    return "".join(cells[i]["outputs"][0]["text"]).splitlines()


def versions():
    pinned = json.loads((HERE / "leedl-hw5-tokenizer-20261210.json").read_bytes())
    cells = []
    for name, file in (("local", LOCAL), ("official", COURSE)):
        data = file.read_bytes()
        assert sha256(data).hexdigest() == pinned[name]["sha256"]
        cells.append(json.loads(data)["cells"])
    local, course = cells
    assert len(local) == 96 and len(course) == 111
    assert not any(c.get("outputs") for c in course)
    assert "all_seed(73)" in text(local[6]) and "seed = 73" in text(course[7])
    for i, j in [(15, 16), (18, 19), (19, 20)]:
        assert ast.dump(ast.parse(text(local[i]))) == ast.dump(ast.parse(text(course[j])))
    return local, course


def load_version(p):
    assert sha256(p.read_bytes()).hexdigest() == PINS[p.name]
    files = {}
    with tarfile.open(p) as archive:
        for m in archive:
            if m.isdir():
                continue
            assert m.isreg() and m.size < 40_000_000 and m.name not in files
            with archive.extractfile(m) as reader:
                files[m.name] = reader.read()
    return files


def info(b):
    return dict(bytes=len(b), sha256=sha256(b).hexdigest(), lf=b.count(b"\n"))


def lines(b):
    assert b.endswith(b"\n")
    return b.decode("utf8")[:-1].split("\n")


def sources(local, course):
    archives = {}
    for f in PINS:
        raw = load_version(EXT/f)
        archives[f] = {key:info(data) for key, data in raw.items()}
    assert archives["brantjao-ted2020.tgz"] == archives["Vento1997-ted2020.tgz"]
    old = load_version(EXT / "Vento1997-test.tgz")
    other = load_version(EXT / "brantjao-test.tgz")
    assert set(old) == {"test/test.en", "test/test.zh"} and set(other) == {"test.en", "test.zh"}
    assert old["test/test.zh"] == other["test.zh"] == ("。\n"*4000).encode()
    a, b = lines(old["test/test.en"]), lines(other["test.en"])
    assert len(a) == 4000 and Counter(a) == Counter(b)
    output = saved(local, 8)
    assert any("399360/399360" in row for row in output) and "test/test.en" in output
    assert any("28601955/28601955" in row for row in output)
    assert saved(local, 15)[0].startswith("394066it")
    assert "398,066" in text(course[8])
    assert any("787960 sentences" in s for s in saved(local, 21))
    hints = [s.replace(" ", "").replace("▁", " ").strip() for s in saved(local, 80)[:2]]
    env = {"Path":Path, "re":re}
    exec(text(local[13]), env)
    def prepared(s):
        return unicodedata.normalize("NFKC", env["clean_s"](s, "en")).casefold()
    def matches(rows):
        normalized = [prepared(s) for s in rows]
        return [[i+1 for i, line in enumerate(normalized) if line == hint] for hint in hints]
    same = sum(x == y for x, y in zip(a, b, strict=True))
    ac, bc = [env["clean_s"](s, "en") for s in a], [env["clean_s"](s, "en") for s in b]
    assert Counter(ac) == Counter(bc)
    stats = dict(equal_multiset=True, same_position=same, distinct=len(set(a)), rows=len(a),
                 multiplicities=dict(sorted(Counter(Counter(a).values()).items())),
                 unique_row_matches=sum(1 for v in Counter(a).values() if v == 1),
                 matches_in_Vento1997=matches(a), matches_in_brantjao=matches(b),
                 after_cleaning=dict(distinct=len(set(ac)), same_position=sum(x==y for x,y in zip(ac,bc,strict=True))),
                 placeholder_targets=4000)
    assert stats["matches_in_Vento1997"] == [[1], [2]]
    return archives, stats, old


@contextmanager
def opened(p, langs):
    a, b = (Path(f"{p}.{suffix}") for suffix in langs)
    with a.open(encoding="utf8") as x, b.open(encoding="utf8") as y:
        yield ((u.removesuffix("\n"), v.removesuffix("\n")) for u,v in zip(x,y,strict=True))


def output_info(p):
    # Compare text content across LF and CRLF hosts.
    return info(p.read_bytes().replace(b"\r\n",b"\n"))


def execute(cells, positions, data, test):
    with TemporaryDirectory(dir=ROOT/"tmp") as temp:
        prefix = Path(temp)/"ted2020"
        prefix.mkdir()
        for dest, b in [("train_dev.raw.en",data["raw.en"]), ("train_dev.raw.zh",data["raw.zh"]),
                        ("test.raw.en",test["test/test.en"]), ("test.raw.zh",test["test/test.zh"])]:
            (prefix/dest).write_bytes(b)
        env = dict(Path=Path, os=os, re=re, random=random.Random(SEED), tqdm=lambda it:it,
                   data_dir=temp, dataset_name="ted2020", prefix=prefix, data_prefix=str(prefix/"train_dev.raw"),
                   test_prefix=str(prefix/"test.raw"), src_lang="en", tgt_lang="zh")
        for i in positions:
            exec(compile(text(cells[i]), f"cell-{i}", "exec"),env)
        assert env["train_ratio"] == .99
        outputs = {p.name:output_info(p) for p in sorted(prefix.glob("*.clean.*"))}
        assert len(outputs) == 8
        return outputs


def key(*fields):
    return sha256(json.dumps(fields,ensure_ascii=False,separators=(",",":")).encode()).digest()


def crosscheck(local, data, test, outputs):
    env = {"re":re,"Path":Path}
    exec(text(local[13]), env)
    normalize, length = env["clean_s"], env["len_s"]
    sizes = Counter()
    observations = []
    with TemporaryDirectory(dir=ROOT/"tmp") as tmp:
        for lang in ("en","zh"):
            p = Path(tmp)/("raw."+lang)
            p.write_bytes(data[p.name])
        with opened(Path(tmp)/"raw", ("en","zh")) as rows:
            for x, y in rows:
                x,y = x.strip(), y.strip()
                a,b = normalize(x,"en"), normalize(y,"zh")
                u,v = length(a,"en"), length(b,"zh")
                sizes["raw"] += 1
                if min(u,v) < 1:
                    sizes["short"] += 1
                elif max(u,v) > 1000:
                    sizes["long"] += 1
                elif max(u,v) > 9 * min(u,v):
                    sizes["ratio"] += 1
                else:
                    sizes["retained"] += 1
                    observations.append((a,b,key(x,y),key(x)))
    k = len(observations)
    order = list(range(k))
    random.Random(SEED).shuffle(order)
    tags = ["train" if i/k < .99 else "valid" for i in order]
    assert k == outputs["train_dev.raw.clean.en"]["lf"]
    assert k == outputs["train_dev.raw.clean.zh"]["lf"]
    assert k == sum(outputs[f"{s}.clean.en"]["lf"] for s in ["train","valid"])
    assert Counter(tags) == {s:outputs[f"{s}.clean.en"]["lf"] for s in ["train","valid"]}
    digest = {s:sha256() for s in outputs}
    def add(stem,a,b):
        for l,value in [("en",a), ("zh",b)]:
            digest[stem+".clean."+l].update((value+"\n").encode())
    for tag,(a,b,_,_) in zip(tags,observations,strict=True):
        add("train_dev.raw",a,b)
        add(tag,a,b)
    queries = [normalize(row.strip(),"en") for row in lines(test["test/test.en"])]
    for row in queries:
        add("test.raw",row,normalize("。","zh"))
    assert all(h.hexdigest()==outputs[name]["sha256"] for name,h in digest.items())
    summary = {}
    for label,fn in [("raw_source",lambda z:z[3]), ("raw_pair",lambda z:z[2]),
                     ("source",lambda z:z[0]), ("target",lambda z:z[1]), ("pair",lambda z:(z[0],z[1]))]:
        train = Counter(fn(z) for z,tag in zip(observations,tags,strict=True) if tag=="train")
        valid = Counter(fn(z) for z,tag in zip(observations,tags,strict=True) if tag=="valid")
        summary[label] = dict(train_keys=len(train), valid_keys=len(valid),
                              seen_valid_rows=sum(v for t,v in valid.items() if t in train),
                              common_keys=len(train.keys() & valid.keys()))
        if label=="source":
            summary[label].update(seen_test_rows=sum(t in train for t in queries),
                                  valid_seen_test_rows=sum(t in valid for t in queries))
    return dict(filtered=dict(sizes),split=dict(Counter(tags)),overlap=summary,
                split_sha256=sha256(bytes(int(t=="valid") for t in tags)).hexdigest())


def main():
    if not __debug__ or not sys.flags.utf8_mode:
        raise RuntimeError("use Python -X utf8 without -O")
    local, course = versions()
    archives, tests, test = sources(local, course)
    raw = load_version(EXT/"Vento1997-ted2020.tgz")
    assert saved(local,11) == lines(raw["raw.en"])[:5] + lines(raw["raw.zh"])[:5]
    fetch = json.loads((EXT/"fetch.json").read_bytes())
    assert {r["key"]:r["sha256"] for r in fetch if r.get("sha256")} == PINS
    runs = {"local":[13,15,18,19], "course":[15,16,19,20]}
    outputs = execute(course,runs["course"],raw,test)
    assert outputs == execute(local,runs["local"],raw,test)
    check = crosscheck(local, raw, test, outputs)
    print("test", tests)
    print("split", check)
    report = dict(inputs=fetch, archives=archives, cells=runs,
                  notebooks={p.name:sha256(p.read_bytes()).hexdigest() for p in [LOCAL,COURSE]},
                  cpu=dict(python=platform.python_version(), seed=SEED, unicode=unicodedata.unidata_version),
                  local_saved_checks=[8,11,15,21,80], test=tests, files_lf=outputs, audit=check,
                  reader=sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest())
    content = (json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode()
    if sys.argv[1:] == ["--write"]:
        LEDGER.write_bytes(content)
    elif sys.argv[1:] or LEDGER.read_bytes().replace(b"\r\n",b"\n") != content:
        raise SystemExit("snapshot differs")


if __name__=="__main__":
    main()
